"""Téléchargement des concentrations CAMS de PM2.5, NO2 et O3 sur l'Île-de-France (PULMO-009).

Le nom du script est conservé par le ticket ; la source retenue est CAMS (voir
docs/decisions/source_pollution.md), et non Atmo Data qui ne publie que des indices.

Produits utilisés, essayés dans cet ordre pour chaque période :
1. réanalyse européenne validée (validated_reanalysis) ;
2. réanalyse européenne intermédiaire (interim_reanalysis), si la validée n'existe pas encore ;
3. analyses du produit de prévision (archive glissante de 3 ans), pour l'année en cours.

Sorties :
- data/raw/pollution/cams/<période>.csv : cache par année (réanalyses) ou trimestre (analyses),
  réutilisé aux exécutions suivantes sauf pour la période en cours ;
- data/raw/pollution/cams_idf_journalier.csv : moyennes journalières (jour UTC) par maille,
  colonnes date, polluant, lat, lon, valeur (µg/m³), source ;
- data/raw/geo/departements-1000m.geojson : contours des départements (Etalab).
Journal : logs/fetch_atmo.log (JSON Lines).

Prérequis : compte ECMWF, licences CAMS acceptées, clé dans le fichier .cdsapirc du dossier
personnel (voir le README). Usage : python src/ingestion/fetch_atmo.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
import time
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/ingestion/fetch_atmo.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

JEU_REANALYSE = "cams-europe-air-quality-reanalyses"
JEU_ANALYSE = "cams-europe-air-quality-forecasts"
VARIABLES = {"particulate_matter_2.5um": "pm25", "nitrogen_dioxide": "no2", "ozone": "o3"}
ZONE_IDF = [49.3, 1.4, 48.1, 3.6]  # nord, ouest, sud, est
HEURES_MIN = 18  # moyenne journalière calculée si au moins 18 heures sur 24
DELAIS_REPRISE = (4, 8, 16, 32)
URL_CONTOURS = (
    "https://etalab-datasets.geo.data.gouv.fr/contours-administratifs/latest/geojson/"
    "departements-1000m.geojson"
)
COLONNES = ["date", "polluant", "lat", "lon", "valeur", "source"]
DOSSIER_CACHE = Path("pollution") / "cams"
SORTIE_RELATIVE = Path("pollution") / "cams_idf_journalier.csv"
CONTOURS_RELATIFS = Path("geo") / "departements-1000m.geojson"
JOURNAL_NOM = "fetch_atmo.log"


class ErreurCams(Exception):
    """Échec définitif d'une requête ou fichier CAMS inexploitable."""


class RequeteTropGrande(ErreurCams):
    """L'ADS refuse la requête car elle dépasse sa limite de coût : il faut la découper."""


@dataclass(frozen=True)
class Periode:
    """Bloc de téléchargement : une année de réanalyse ou un trimestre d'analyses."""

    nom: str
    debut: date
    fin: date

    @property
    def annee(self) -> int:
        return self.debut.year


def periodes(debut: date, fin: date, derniere_annee_reanalyse: int) -> list[Periode]:
    """Années de réanalyse jusqu'à derniere_annee_reanalyse, puis trimestres d'analyses."""
    blocs = []
    for annee in range(debut.year, fin.year + 1):
        if annee <= derniere_annee_reanalyse:
            blocs.append(
                Periode(str(annee), max(debut, date(annee, 1, 1)), min(fin, date(annee, 12, 31)))
            )
            continue
        for trimestre in range(4):
            premier = date(annee, 3 * trimestre + 1, 1)
            dernier = date(annee + (trimestre == 3), (3 * trimestre + 3) % 12 + 1, 1) - timedelta(
                days=1
            )
            if premier > fin or dernier < debut:
                continue
            blocs.append(
                Periode(f"{annee}-T{trimestre + 1}", max(debut, premier), min(fin, dernier))
            )
    return blocs


def requetes(periode: Periode, analyse: bool) -> list[tuple[str, str, dict]]:
    """Requêtes à essayer dans l'ordre pour une période : (jeu, source, requête).

    Réanalyse validée, puis intermédiaire, puis analyses (si la période est dans
    l'archive glissante de 3 ans) ; directement les analyses pour l'année en cours.
    """
    commun = {
        "variable": sorted(VARIABLES),
        "model": ["ensemble"],
        "level": ["0"],
        "area": ZONE_IDF,
    }
    requete_analyse = (
        JEU_ANALYSE,
        "analysis",
        {
            **commun,
            "type": ["analysis"],
            "leadtime_hour": ["0"],
            "time": [f"{h:02d}:00" for h in range(24)],
            "date": [f"{periode.debut.isoformat()}/{periode.fin.isoformat()}"],
            "data_format": "netcdf_zip",
        },
    )
    if analyse:
        return [requete_analyse]
    mois = [f"{m:02d}" for m in range(periode.debut.month, periode.fin.month + 1)]
    reanalyses = [
        (
            JEU_REANALYSE,
            source,
            {**commun, "type": [source], "year": [str(periode.annee)], "month": mois},
        )
        for source in ("validated_reanalysis", "interim_reanalysis")
    ]
    return [*reanalyses, requete_analyse]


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
                raise ErreurCams(f"requête refusée par l'ADS : {str(exc)[:300]}") from exc
            journal(
                "WARNING", "échec de la requête CAMS", tentative=tentative, erreur=str(exc)[:300]
            )
    raise ErreurCams(f"échec après {len(DELAIS_REPRISE)} reprises")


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
    """Télécharge la requête, découpée tant que l'ADS la juge trop grande.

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
            "requête trop grande pour l'ADS : découpage",
            variables=morceau["variable"],
            mois=morceau.get("month"),
            dates=morceau.get("date"),
            morceaux=len(parts),
        )
        a_faire = parts + a_faire
    return fichiers


def polluant_de(nom: str) -> str | None:
    nom = nom.lower()
    for prefixe, polluant in (("pm2", "pm25"), ("no2", "no2"), ("o3", "o3")):
        if nom.startswith(prefixe):
            return polluant
    return None


def date_de_base(attributs: dict, defaut: date) -> date:
    """Date de début d'un fichier d'analyses (attribut ANALYSIS « 20261207-20261208+[0H_23H] »)."""
    correspondance = re.search(r"(\d{8})-\d{8}", str(attributs.get("ANALYSIS", "")))
    if correspondance:
        texte = correspondance[1]
        return date(int(texte[:4]), int(texte[4:6]), int(texte[6:]))
    return defaut


def lire_netcdf(chemin: Path, source: str, debut: date) -> pd.DataFrame:
    """Moyennes journalières par maille d'un fichier CAMS (réanalyse ou analyse)."""
    import xarray as xr

    morceaux = []
    with xr.open_dataset(chemin) as ds:
        ds = ds.rename(
            {k: v for k, v in (("latitude", "lat"), ("longitude", "lon")) if k in ds.dims}
        )
        temps = ds["time"].values
        if np.issubdtype(temps.dtype, np.datetime64):
            horodatages = pd.to_datetime(temps)
        else:  # analyses : heures écoulées depuis la date de début
            base = pd.Timestamp(date_de_base(ds.attrs, debut))
            horodatages = base + pd.to_timedelta(temps.astype(float), unit="h")
        for nom, variable in ds.data_vars.items():
            polluant = polluant_de(nom)
            if polluant is None or "time" not in variable.dims:
                continue
            valeurs = variable.squeeze(
                [d for d in variable.dims if d not in ("time", "lat", "lon")]
            )
            valeurs = valeurs.transpose("time", "lat", "lon").values.astype(float)
            lats, lons = (
                np.round(ds["lat"].values.astype(float), 2),
                np.round(ds["lon"].values.astype(float), 2),
            )
            tableau = pd.DataFrame(
                {
                    "date": np.repeat(horodatages.strftime("%Y-%m-%d"), len(lats) * len(lons)),
                    "lat": np.tile(np.repeat(lats, len(lons)), len(horodatages)),
                    "lon": np.tile(lons, len(horodatages) * len(lats)),
                    "valeur": valeurs.ravel(),
                }
            )
            jour = tableau.groupby(["date", "lat", "lon"], as_index=False)["valeur"].agg(
                ["mean", "count"]
            )
            jour["valeur"] = jour["mean"].where(jour["count"] >= HEURES_MIN)
            jour["polluant"], jour["source"] = polluant, source
            morceaux.append(jour[COLONNES])
    if not morceaux:
        raise ErreurCams(f"aucune variable de pollution reconnue dans {chemin.name}")
    return pd.concat(morceaux, ignore_index=True)


def lire_archive(chemin: Path, source: str, debut: date) -> pd.DataFrame:
    """Lit un zip de netCDF (ou un netCDF seul)."""
    if not zipfile.is_zipfile(chemin):
        return lire_netcdf(chemin, source, debut)
    dossier = chemin.with_suffix("")
    with zipfile.ZipFile(chemin) as archive:
        archive.extractall(dossier)
    fichiers = sorted(p for p in dossier.rglob("*.nc"))
    if not fichiers:
        raise ErreurCams(f"archive {chemin.name} sans fichier netCDF")
    return pd.concat([lire_netcdf(f, source, debut) for f in fichiers], ignore_index=True)


def obtenir_periode(
    client: Any,
    periode: Periode,
    analyse: bool,
    journal: Journal,
    attendre: Callable[[float], None],
    dossier_morceaux: Path,
    refusees: set | None = None,
) -> pd.DataFrame:
    """Télécharge une période en essayant les produits dans l'ordre, renvoie le journalier."""
    erreurs = []
    for jeu, source, requete in requetes(periode, analyse):
        debut_chrono = time.monotonic()
        try:
            fichiers = telecharger_decoupe(
                client, jeu, requete, dossier_morceaux, journal, attendre, refusees
            )
        except ErreurCams as exc:
            erreurs.append(f"{source} : {exc}")
            journal(
                "WARNING",
                "produit indisponible, essai du suivant",
                periode=periode.nom,
                source=source,
                erreur=str(exc)[:300],
            )
            continue
        with tempfile.TemporaryDirectory() as temporaire:
            tableaux = []
            for fichier in fichiers:
                copie = Path(temporaire) / fichier.name
                copie.write_bytes(fichier.read_bytes())
                tableaux.append(lire_archive(copie, source, periode.debut))
        tableau = pd.concat(tableaux, ignore_index=True)
        journal(
            "INFO",
            "période téléchargée",
            periode=periode.nom,
            source=source,
            requetes=len(fichiers),
            octets=sum(f.stat().st_size for f in fichiers),
            duree_requete=round(time.monotonic() - debut_chrono, 1),
            lignes=len(tableau),
        )
        return tableau[
            (tableau["date"] >= periode.debut.isoformat())
            & (tableau["date"] <= periode.fin.isoformat())
        ]
    raise ErreurCams(f"période {periode.nom} indisponible : {' | '.join(erreurs)}")


def en_csv(tableau: pd.DataFrame) -> bytes:
    trie = tableau.sort_values(["polluant", "date", "lat", "lon"])[COLONNES]
    return trie.to_csv(index=False, lineterminator="\n", float_format="%.4f").encode("utf-8")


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
    periode_cfg = config["periode"]
    debut = date.fromisocalendar(int(periode_cfg["debut"][:4]), int(periode_cfg["debut"][6:]), 1)
    fin = min(
        date.fromisocalendar(int(periode_cfg["fin"][:4]), int(periode_cfg["fin"][6:]), 7),
        aujourd_hui - timedelta(days=1),
    )
    # Réanalyses disponibles jusqu'à l'année précédente ; l'année en cours par les analyses.
    derniere_reanalyse = aujourd_hui.year - 1
    blocs = periodes(debut, fin, derniere_reanalyse)
    journal(
        "INFO",
        "début du téléchargement CAMS",
        debut=debut.isoformat(),
        fin=fin.isoformat(),
        periodes=[b.nom for b in blocs],
    )
    try:
        assurer_contours(racine / chemins["data_raw"] / CONTOURS_RELATIFS, journal, session)
        client = client or creer_client()
    except Exception as exc:  # noqa: BLE001 (réseau ou .cdsapirc absent)
        journal("ERROR", "initialisation impossible (contours ou clé CAMS)", erreur=str(exc)[:300])
        return 1

    cache = racine / chemins["data_raw"] / DOSSIER_CACHE
    morceaux = cache / "morceaux"
    if forcer and morceaux.is_dir():
        shutil.rmtree(morceaux)
    refusees: set = set()
    tableaux = []
    for bloc in blocs:
        fichier = cache / f"{bloc.nom}.csv"
        en_cours = bloc.fin >= aujourd_hui - timedelta(days=7)
        if fichier.is_file() and not en_cours and not forcer:
            en_cache = pd.read_csv(fichier, dtype={"date": str})
            if (en_cache["date"].min(), en_cache["date"].max()) == (
                bloc.debut.isoformat(),
                bloc.fin.isoformat(),
            ):
                tableaux.append(en_cache)
                journal("INFO", "période lue dans le cache", periode=bloc.nom)
                continue
            journal(
                "INFO", "cache incomplet pour la période, nouveau téléchargement", periode=bloc.nom
            )
        try:
            tableau = obtenir_periode(
                client,
                bloc,
                bloc.annee > derniere_reanalyse,
                journal,
                attendre,
                morceaux,
                refusees,
            )
        except ErreurCams as exc:
            journal("ERROR", "téléchargement interrompu", periode=bloc.nom, erreur=str(exc)[:600])
            return 1
        journal.nb_lignes_downloaded += len(tableau)
        ecrire(fichier, en_csv(tableau))
        tableaux.append(pd.read_csv(fichier, dtype={"date": str}))

    tout = pd.concat(tableaux, ignore_index=True)
    ecrire(racine / chemins["data_raw"] / SORTIE_RELATIVE, en_csv(tout))
    sources = tout.groupby("source")["date"].agg(["min", "max"]).reset_index()
    journal(
        "INFO",
        "fin du téléchargement CAMS",
        lignes=len(tout),
        mailles=int(tout[["lat", "lon"]].drop_duplicates().shape[0]),
        sources=sources.to_dict(orient="records"),
    )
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
        help="retélécharger toutes les périodes, même celles en cache",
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
