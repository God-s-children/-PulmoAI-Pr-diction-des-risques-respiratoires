"""Outils communs de téléchargement depuis les Data Stores Copernicus (ADS pour CAMS, CDS pour ERA5).

- reprises après erreur réseau ou serveur (4, 8, 16 puis 32 secondes) ;
- découpage automatique d'une requête que le Data Store juge trop grande (limite de coût),
  d'abord par variable, puis en coupant la période en deux ;
- conservation de chaque morceau reçu sous un nom stable, pour reprendre après une interruption ;
- téléchargement des contours des départements (Etalab).
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import requests

from src.utils.journal import Journal

DELAIS_REPRISE = (4, 8, 16, 32)
URL_CONTOURS = (
    "https://etalab-datasets.geo.data.gouv.fr/contours-administratifs/latest/geojson/"
    "departements-1000m.geojson"
)
CONTOURS_RELATIFS = Path("geo") / "departements-1000m.geojson"


class ErreurCopernicus(Exception):
    """Échec définitif d'une requête ou fichier Copernicus inexploitable."""


class RequeteTropGrande(ErreurCopernicus):
    """Le Data Store refuse la requête car elle dépasse sa limite de coût : il faut la découper."""


def est_trop_grande(exc: Exception) -> bool:
    """Refus « cost limits exceeded » (403) : la requête doit être découpée."""
    return "cost limits" in str(exc) or "too large" in str(exc)


def est_refus_definitif(exc: Exception) -> bool:
    """Requête invalide (400) ou produit indisponible : inutile de réessayer."""
    reponse = getattr(exc, "response", None)
    statut = getattr(reponse, "status_code", None)
    return statut in (400, 404) or "valid combination" in str(exc)


def telecharger(
    client: Any,
    jeu: str,
    requete: dict,
    cible: Path,
    journal: Journal,
    attendre: Callable[[float], None] = time.sleep,
) -> None:
    """client.retrieve avec reprises après 4, 8, 16 et 32 s, sauf refus définitif."""
    for tentative in range(len(DELAIS_REPRISE) + 1):
        if tentative:
            journal(
                "WARNING",
                "nouvelle tentative après attente",
                tentative=tentative,
                attente_secondes=DELAIS_REPRISE[tentative - 1],
            )
            attendre(DELAIS_REPRISE[tentative - 1])
        try:
            client.retrieve(jeu, requete, str(cible))
            return
        except Exception as exc:
            if est_trop_grande(exc):
                raise RequeteTropGrande(str(exc)[:300]) from exc
            if est_refus_definitif(exc):
                raise ErreurCopernicus(
                    f"requête refusée par le Data Store : {str(exc)[:300]}"
                ) from exc
            journal(
                "WARNING", "échec de la requête CAMS", tentative=tentative, erreur=str(exc)[:300]
            )
    raise ErreurCopernicus(f"échec après {len(DELAIS_REPRISE)} reprises")


def decouper(requete: dict) -> list[dict]:
    """Coupe une requête en deux : par polluant d'abord, puis par moitié de période."""
    if len(requete["variable"]) > 1:
        return [{**requete, "variable": [v]} for v in requete["variable"]]
    if len(requete.get("month", [])) > 1:
        mois = requete["month"]
        moitie = len(mois) // 2
        return [{**requete, "month": mois[:moitie]}, {**requete, "month": mois[moitie:]}]
    if "date" in requete:
        debut, fin = (date.fromisoformat(d) for d in requete["date"][0].split("/"))
        if fin > debut:
            milieu = debut + timedelta(days=(fin - debut).days // 2)
            return [
                {**requete, "date": [f"{debut}/{milieu}"]},
                {**requete, "date": [f"{milieu + timedelta(days=1)}/{fin}"]},
            ]
    return []


def taille(requete: dict) -> tuple[int, int]:
    """Taille d'une requête : (nombre de polluants, nombre de mois ou de jours)."""
    if "month" in requete:
        return len(requete["variable"]), len(requete["month"])
    debut, fin = (date.fromisoformat(d) for d in requete["date"][0].split("/"))
    return len(requete["variable"]), (fin - debut).days + 1


def nom_morceau(jeu: str, requete: dict) -> str:
    """Nom de fichier stable d'un morceau, pour le reprendre après une interruption."""
    texte = json.dumps({"jeu": jeu, **requete}, sort_keys=True)
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()[:20] + ".zip"


def telecharger_decoupe(
    client: Any,
    jeu: str,
    requete: dict,
    dossier: Path,
    journal: Journal,
    attendre: Callable[[float], None],
    refusees: set[tuple[str, tuple[int, int]]] | None = None,
) -> list[Path]:
    """Télécharge la requête, découpée tant que le Data Store la juge trop grande.

    Chaque morceau reçu est conservé dans `dossier` sous un nom stable : une nouvelle
    exécution le réutilise sans le redemander. `refusees` retient les tailles déjà
    refusées pour découper directement les requêtes suivantes de même taille.
    """
    refusees = set() if refusees is None else refusees
    dossier.mkdir(parents=True, exist_ok=True)
    a_faire, fichiers = [requete], []
    while a_faire:
        morceau = a_faire.pop(0)
        cible = dossier / nom_morceau(jeu, morceau)
        if cible.is_file():
            fichiers.append(cible)
            continue
        n_var, n_temps = taille(morceau)
        trop_grand = any(j == jeu and n_var >= v and n_temps >= t for j, (v, t) in refusees)
        if not trop_grand:
            partiel = cible.with_suffix(".part")
            try:
                telecharger(client, jeu, morceau, partiel, journal, attendre)
            except RequeteTropGrande:
                refusees.add((jeu, (n_var, n_temps)))
                trop_grand = True
            else:
                partiel.replace(cible)
                journal(
                    "INFO",
                    "morceau reçu",
                    variables=morceau["variable"],
                    mois=morceau.get("month"),
                    dates=morceau.get("date"),
                    octets=cible.stat().st_size,
                )
                fichiers.append(cible)
                continue
        parts = decouper(morceau)
        if not parts:
            raise RequeteTropGrande("requête indivisible refusée pour sa taille")
        journal(
            "INFO",
            "requête trop grande pour le Data Store : découpage",
            variables=morceau["variable"],
            mois=morceau.get("month"),
            dates=morceau.get("date"),
            morceaux=len(parts),
        )
        a_faire = parts + a_faire
    return fichiers


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def assurer_contours(chemin: Path, journal: Journal, session: Any = requests) -> None:
    if chemin.is_file():
        return
    reponse = session.get(URL_CONTOURS, timeout=120)
    reponse.raise_for_status()
    ecrire(chemin, reponse.content)
    journal(
        "INFO",
        "contours des départements téléchargés",
        url=URL_CONTOURS,
        octets=len(reponse.content),
    )
