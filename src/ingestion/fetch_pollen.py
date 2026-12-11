"""Téléchargement des concentrations de pollen CAMS sur l'Île-de-France (PULMO-077).

Source : jeu « cams-europe-air-quality-forecasts » de l'Atmosphere Data Store (ADS). Le pollen
n'existe ni dans les réanalyses européennes CAMS ni dans le type « analysis » (exploration du
11/12/2026, data/api_tests/pollen_structure.json) : on prend donc les 24 premières heures du
modèle d'ensemble lancé à 00 h UTC (type « forecast », échéances 0 à 23 h), soit la meilleure
estimation CAMS de chaque journée. Choix et limites : docs/decisions/source_pollen.md.

L'archive de ce jeu est glissante sur 3 ans : chaque jour, le plus ancien disparaît. Les mois
déjà reçus sont gardés dans data/raw/pollen/cams/<AAAA-MM>.csv et ne sont jamais redemandés
(sauf --forcer), ce qui conserve les jours sortis depuis de l'archive.

Sorties :
- data/raw/pollen/cams/<AAAA-MM>.csv : cache mensuel ;
- data/raw/pollen/cams_idf_journalier.csv : moyennes journalières (jour UTC) par maille,
  colonnes date, espece, lat, lon, valeur (grains/m³), source ;
- data/raw/geo/departements-1000m.geojson : contours des départements (Etalab).
Journal : logs/fetch_pollen.log (JSON Lines).

Prérequis : compte ECMWF, licence du jeu de prévisions CAMS acceptée, clé dans ~/.cdsapirc
(voir le README). Usage : python src/ingestion/fetch_pollen.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
import time
import zipfile
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/ingestion/fetch_pollen.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.ingestion.copernicus import (
    CONTOURS_RELATIFS,
    ErreurCopernicus,
    assurer_contours,
    ecrire,
    telecharger_decoupe,
)
from src.utils.journal import Journal

JEU = "cams-europe-air-quality-forecasts"
SOURCE = "forecast_j0"
# Variable ADS -> (préfixe de la variable netCDF, nom de l'espèce dans les colonnes).
# Le noisetier (hazel_pollen) est refusé par l'ADS sur l'Île-de-France.
ESPECES = {
    "alder_pollen": ("apg", "aulne"),
    "birch_pollen": ("bpg", "bouleau"),
    "grass_pollen": ("gpg", "graminees"),
    "mugwort_pollen": ("mpg", "armoise"),
    "olive_pollen": ("opg", "olivier"),
    "ragweed_pollen": ("rwpg", "ambroisie"),
}
ZONE_IDF = [49.3, 1.4, 48.1, 3.6]  # nord, ouest, sud, est
HEURES_MIN = 18  # moyenne journalière calculée si au moins 18 heures sur 24
ARCHIVE_ANNEES = 3  # archive glissante du jeu de prévisions
DECALAGES_BORD = (0, 7, 14)  # jours ajoutés au début estimé de l'archive en cas de refus
COLONNES = ["date", "espece", "lat", "lon", "valeur", "source"]
DOSSIER_CACHE = Path("pollen") / "cams"
SORTIE_RELATIVE = Path("pollen") / "cams_idf_journalier.csv"
JOURNAL_NOM = "fetch_pollen.log"


def mois_entre(debut: date, fin: date) -> list[tuple[str, date, date]]:
    """Mois (nom AAAA-MM, premier jour, dernier jour) couvrant [debut, fin], bornés."""
    blocs, courant = [], date(debut.year, debut.month, 1)
    while courant <= fin:
        suivant = date(courant.year + courant.month // 12, courant.month % 12 + 1, 1)
        blocs.append(
            (f"{courant:%Y-%m}", max(debut, courant), min(fin, suivant - timedelta(days=1)))
        )
        courant = suivant
    return blocs


def debut_archive(aujourd_hui: date) -> date:
    """Premier jour supposé de l'archive glissante (3 ans avant aujourd'hui, + 1 jour)."""
    try:
        il_y_a = aujourd_hui.replace(year=aujourd_hui.year - ARCHIVE_ANNEES)
    except ValueError:  # 29 février
        il_y_a = aujourd_hui.replace(year=aujourd_hui.year - ARCHIVE_ANNEES, day=28)
    return il_y_a + timedelta(days=1)


def requete(debut: date, fin: date) -> dict:
    return {
        "variable": sorted(ESPECES),
        "model": ["ensemble"],
        "level": ["0"],
        "type": ["forecast"],
        "time": ["00:00"],
        "leadtime_hour": [str(h) for h in range(24)],
        "date": [f"{debut.isoformat()}/{fin.isoformat()}"],
        "area": ZONE_IDF,
        "data_format": "netcdf_zip",
    }


def espece_de(nom: str) -> str | None:
    prefixe = nom.lower().split("_")[0]
    for court, espece in ESPECES.values():
        if prefixe == court:
            return espece
    return None


def date_de_base(attributs: dict, defaut: date) -> date:
    """Date du premier run d'un fichier (attribut FORECAST « Europe, 20240514+[0H_23H] »)."""
    texte = str(attributs.get("FORECAST", attributs.get("ANALYSIS", "")))
    correspondance = re.search(r"(\d{8})(?:-\d{8})?\+", texte)
    if correspondance:
        valeur = correspondance[1]
        return date(int(valeur[:4]), int(valeur[4:6]), int(valeur[6:]))
    return defaut


def horodatages(temps: np.ndarray, base: date) -> pd.DatetimeIndex:
    """Heures UTC de chaque pas de temps.

    Deux dispositions sont acceptées : heures croissantes depuis la date de base (0 à 24n-1),
    ou échéances 0 à 23 répétées pour chaque jour (le jour se déduit alors du rang).
    """
    if np.issubdtype(temps.dtype, np.datetime64):
        return pd.DatetimeIndex(temps)
    heures = temps.astype(float)
    origine = pd.Timestamp(base)
    if len(heures) <= 1 or np.all(np.diff(heures) > 0):
        return origine + pd.to_timedelta(heures, unit="h")
    if len(heures) % 24 or not np.all(heures < 24):
        raise ErreurCopernicus("disposition des pas de temps du fichier de pollen non reconnue")
    jours = np.arange(len(heures)) // 24
    return origine + pd.to_timedelta(jours, unit="D") + pd.to_timedelta(heures, unit="h")


def lire_netcdf(chemin: Path, debut: date) -> pd.DataFrame:
    """Moyennes journalières par maille et par espèce d'un fichier de prévisions CAMS."""
    import xarray as xr

    morceaux = []
    with xr.open_dataset(chemin) as ds:
        ds = ds.rename(
            {k: v for k, v in (("latitude", "lat"), ("longitude", "lon")) if k in ds.dims}
        )
        instants = horodatages(ds["time"].values, date_de_base(ds.attrs, debut))
        lats = np.round(ds["lat"].values.astype(float), 2)
        lons = np.round(ds["lon"].values.astype(float), 2)
        for nom, variable in ds.data_vars.items():
            espece = espece_de(nom)
            if espece is None or "time" not in variable.dims:
                continue
            valeurs = variable.squeeze(
                [d for d in variable.dims if d not in ("time", "lat", "lon")]
            )
            valeurs = valeurs.transpose("time", "lat", "lon").values.astype(float)
            tableau = pd.DataFrame(
                {
                    "date": np.repeat(instants.strftime("%Y-%m-%d"), len(lats) * len(lons)),
                    "lat": np.tile(np.repeat(lats, len(lons)), len(instants)),
                    "lon": np.tile(lons, len(instants) * len(lats)),
                    "valeur": valeurs.ravel(),
                }
            )
            jour = tableau.groupby(["date", "lat", "lon"], as_index=False)["valeur"].agg(
                ["mean", "count"]
            )
            jour["valeur"] = jour["mean"].where(jour["count"] >= HEURES_MIN)
            jour["espece"], jour["source"] = espece, SOURCE
            morceaux.append(jour[COLONNES])
    if not morceaux:
        raise ErreurCopernicus(f"aucune variable de pollen reconnue dans {chemin.name}")
    return pd.concat(morceaux, ignore_index=True)


def lire_archive(chemin: Path, debut: date) -> pd.DataFrame:
    """Lit un zip de netCDF (ou un netCDF seul)."""
    if not zipfile.is_zipfile(chemin):
        return lire_netcdf(chemin, debut)
    dossier = chemin.with_suffix("")
    with zipfile.ZipFile(chemin) as archive:
        archive.extractall(dossier)
    fichiers = sorted(dossier.rglob("*.nc"))
    if not fichiers:
        raise ErreurCopernicus(f"archive {chemin.name} sans fichier netCDF")
    return pd.concat([lire_netcdf(f, debut) for f in fichiers], ignore_index=True)


def obtenir(
    client: Any,
    debut: date,
    fin: date,
    journal: Journal,
    attendre: Callable[[float], None],
    dossier_morceaux: Path,
    refusees: set,
) -> pd.DataFrame:
    """Télécharge [debut, fin] et renvoie les moyennes journalières par maille."""
    fichiers = telecharger_decoupe(
        client, JEU, requete(debut, fin), dossier_morceaux, journal, attendre, refusees
    )
    with tempfile.TemporaryDirectory() as temporaire:
        tableaux = []
        for fichier in fichiers:
            copie = Path(temporaire) / fichier.name
            copie.write_bytes(fichier.read_bytes())
            tableaux.append(lire_archive(copie, debut))
    tableau = pd.concat(tableaux, ignore_index=True)
    hors = tableau[(tableau["date"] < debut.isoformat()) | (tableau["date"] > fin.isoformat())]
    if len(hors):
        raise ErreurCopernicus(
            f"dates hors de la période demandée ({hors['date'].min()} à {hors['date'].max()}) : "
            "disposition temporelle du fichier à vérifier"
        )
    return tableau


def en_csv(tableau: pd.DataFrame) -> bytes:
    trie = tableau.sort_values(["espece", "date", "lat", "lon"])[COLONNES]
    return trie.to_csv(index=False, lineterminator="\n", float_format="%.6g").encode("utf-8")


def creer_client() -> Any:
    import cdsapi

    return cdsapi.Client(quiet=True, progress=False)


def executer(
    config: dict,
    client: Any = None,
    aujourd_hui: date | None = None,
    attendre: Callable[[float], None] = time.sleep,
    racine: Path = RACINE,
    session: Any = requests,
    forcer: bool = False,
) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    aujourd_hui = aujourd_hui or date.today()
    periode = config["periode"]
    debut = date.fromisocalendar(int(periode["debut"][:4]), int(periode["debut"][6:]), 1)
    fin = min(
        date.fromisocalendar(int(periode["fin"][:4]), int(periode["fin"][6:]), 7),
        aujourd_hui - timedelta(days=1),
    )
    archive = debut_archive(aujourd_hui)
    blocs = mois_entre(debut, fin)
    journal(
        "INFO",
        "début du téléchargement du pollen CAMS",
        debut=debut.isoformat(),
        fin=fin.isoformat(),
        debut_archive_estime=archive.isoformat(),
        especes=[e for _, e in ESPECES.values()],
    )
    try:
        assurer_contours(racine / chemins["data_raw"] / CONTOURS_RELATIFS, journal, session)
        client = client or creer_client()
    except Exception as exc:  # noqa: BLE001 (réseau ou .cdsapirc absent)
        journal("ERROR", "initialisation impossible (contours ou clé ADS)", erreur=str(exc)[:300])
        return 1

    cache = racine / chemins["data_raw"] / DOSSIER_CACHE
    morceaux = cache / "morceaux"
    if forcer and morceaux.is_dir():
        shutil.rmtree(morceaux)
    refusees: set = set()
    tableaux, absents = [], []
    for nom, premier, dernier in blocs:
        fichier = cache / f"{nom}.csv"
        en_cours = dernier >= aujourd_hui - timedelta(days=7)
        # Un mois déjà sorti de l'archive n'est jamais retéléchargé, même avec --forcer.
        if fichier.is_file() and (premier < archive or not (en_cours or forcer)):
            tableaux.append(pd.read_csv(fichier, dtype={"date": str, "espece": str}))
            journal("INFO", "mois lu dans le cache", mois=nom)
            continue
        if dernier < archive:
            absents.append(nom)
            continue
        tableau = None
        for decalage in DECALAGES_BORD:
            depart = max(premier, archive + timedelta(days=decalage))
            if depart > dernier:
                break
            try:
                tableau = obtenir(client, depart, dernier, journal, attendre, morceaux, refusees)
                break
            except ErreurCopernicus as exc:
                # Au bord de l'archive, le premier jour estimé peut déjà être sorti : on décale.
                refus = "valid combination" in str(exc) or "400" in str(exc)
                if premier >= archive + timedelta(days=decalage) or not refus:
                    journal("ERROR", "téléchargement interrompu", mois=nom, erreur=str(exc)[:600])
                    return 1
                journal(
                    "WARNING",
                    "début de l'archive refusé, nouvel essai plus tard dans le mois",
                    mois=nom,
                    depart=depart.isoformat(),
                )
        if tableau is None:
            absents.append(nom)
            continue
        journal.nb_lignes_downloaded += len(tableau)
        ecrire(fichier, en_csv(tableau))
        tableaux.append(pd.read_csv(fichier, dtype={"date": str, "espece": str}))
        journal(
            "INFO",
            "mois téléchargé",
            mois=nom,
            premier_jour=tableau["date"].min(),
            dernier_jour=tableau["date"].max(),
            lignes=len(tableau),
        )

    if absents:
        journal(
            "WARNING",
            "mois hors de l'archive glissante de 3 ans : pollen manquant",
            mois=absents,
            nombre=len(absents),
        )
    if not tableaux:
        journal("ERROR", "aucune donnée de pollen disponible sur la période")
        return 1
    tout = pd.concat(tableaux, ignore_index=True)
    ecrire(racine / chemins["data_raw"] / SORTIE_RELATIVE, en_csv(tout))
    journal(
        "INFO",
        "fin du téléchargement du pollen CAMS",
        lignes=len(tout),
        premier_jour=tout["date"].min(),
        dernier_jour=tout["date"].max(),
        mailles=int(tout[["lat", "lon"]].drop_duplicates().shape[0]),
    )
    print(f"Pollen CAMS : {tout['date'].min()} à {tout['date'].max()}, {len(tout)} lignes")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config",
        default=str(RACINE / "config" / "config.yaml"),
        help="chemin du fichier de configuration",
    )
    parser.add_argument(
        "--forcer",
        action="store_true",
        help="retélécharger les mois en cache encore entièrement dans l'archive",
    )
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration invalide : {exc}", file=sys.stderr)
        return 2
    return executer(config, forcer=args.forcer)


if __name__ == "__main__":
    sys.exit(main())
