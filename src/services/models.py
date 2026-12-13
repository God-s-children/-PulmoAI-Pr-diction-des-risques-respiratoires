"""Chargement unique des modèles, de l'explicateur SHAP et de la base (PULMO-078).

load_artifacts() ouvre une fois le modèle principal, les trois modèles de quantiles,
l'explicateur SHAP, la liste ordonnée des variables et une connexion DuckDB en lecture seule.
L'hébergement gratuit dispose d'environ 1 Go : la mémoire résidente après ce chargement
doit rester sous 700 Mo (docs/deploy/budget_memoire.md).
"""

from __future__ import annotations

import json
import pickle
import sys
from dataclasses import dataclass
from pathlib import Path

import duckdb

from src.config.load_config import ConfigError, load_config
from src.services import DonneesIndisponibles

RACINE = Path(__file__).resolve().parents[2]
MODELE = "xgboost_v1.pkl"
META = "xgboost_v1_metadata.json"
EXPLICATEUR = "shap_explainer_v1.pkl"
QUANTILES = {
    "q05": "xgboost_q05_v1.pkl",
    "q50": "xgboost_q50_v1.pkl",
    "q95": "xgboost_q95_v1.pkl",
}
PLAFOND_MO = 700


@dataclass
class Artefacts:
    """Objets conservés pour toutes les demandes de prédiction, de lecture et d'explication."""

    modele: object
    quantiles: dict
    explicateur: object
    variables: list[str]
    connexion: duckdb.DuckDBPyConnection


_CACHE: Artefacts | None = None


def reinitialiser_cache() -> None:
    """Oublie le chargement précédent. Les tests s'en servent, pas l'application."""
    global _CACHE
    _CACHE = None


def mo_depuis_ru_maxrss(valeur: int, plateforme: str) -> float:
    """ru_maxrss est en kilo-octets sous Linux et en octets sous macOS."""
    if plateforme == "darwin":
        return valeur / (1024 * 1024)
    return valeur / 1024


def _memoire_windows() -> float:
    import ctypes
    from ctypes import wintypes

    class Compteurs(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    compteurs = Compteurs()
    compteurs.cb = ctypes.sizeof(Compteurs)
    ok = psapi.GetProcessMemoryInfo(
        kernel32.GetCurrentProcess(), ctypes.byref(compteurs), compteurs.cb
    )
    if not ok:
        raise OSError("GetProcessMemoryInfo a échoué")
    return compteurs.WorkingSetSize / (1024 * 1024)


def memoire_residente_mo() -> float:
    """Mémoire résidente du processus, en mébioctets."""
    if sys.platform == "win32":
        return _memoire_windows()
    import resource

    return mo_depuis_ru_maxrss(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, sys.platform)


def _lire_pickle(chemin: Path):
    if not chemin.is_file():
        raise DonneesIndisponibles(f"fichier introuvable : {chemin.name}")
    with chemin.open("rb") as fichier:
        return pickle.load(fichier)


def _depuis_fichiers(dossier: Path, base: Path) -> Artefacts:
    # pickle retrouve XGBRegressor et TreeExplainer seulement si les paquets sont importés.
    import shap  # noqa: F401
    import xgboost  # noqa: F401

    if not base.is_file():
        raise DonneesIndisponibles(f"base introuvable : {base}")
    meta_chemin = dossier / META
    if not meta_chemin.is_file():
        raise DonneesIndisponibles(f"fichier introuvable : {META}")
    meta = json.loads(meta_chemin.read_text(encoding="utf-8"))
    variables = meta.get("features")
    if not isinstance(variables, list) or not variables:
        raise DonneesIndisponibles("la liste des variables est absente des métadonnées")
    try:
        connexion = duckdb.connect(str(base), read_only=True)
    except duckdb.Error as exc:
        raise DonneesIndisponibles(f"base illisible : {exc}") from exc
    return Artefacts(
        modele=_lire_pickle(dossier / MODELE),
        quantiles={nom: _lire_pickle(dossier / fichier) for nom, fichier in QUANTILES.items()},
        explicateur=_lire_pickle(dossier / EXPLICATEUR),
        variables=[str(v) for v in variables],
        connexion=connexion,
    )


def _charger(racine: Path) -> Artefacts:
    try:
        config = load_config(racine / "config" / "config.yaml")
    except ConfigError as exc:
        raise DonneesIndisponibles(f"configuration illisible : {exc}") from exc
    # L'application lit artifacts/ (versionné). models/ et data/ restent les dossiers
    # d'entraînement, exclus du dépôt. Le chemin est chemins.artifacts.
    dossier = racine / config["chemins"]["artifacts"]
    return _depuis_fichiers(dossier, dossier / "pulmoai.duckdb")


def load_artifacts(racine: Path | None = None) -> Artefacts:
    """Charge les artefacts une seule fois lorsque la racine du projet est celle par défaut."""
    global _CACHE
    if racine is None:
        if _CACHE is None:
            _CACHE = _charger(RACINE)
        return _CACHE
    return _charger(racine)
