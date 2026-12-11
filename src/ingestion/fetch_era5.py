"""Téléchargement horaire ERA5 de t2m et d2m sur l'Île-de-France (PULMO-010).

Source : réanalyse ERA5 (Copernicus Climate Change Service), Climate Data Store (CDS),
grille de 0,25°, zone 48–49,5° N et 1,5–3,5° E (63 points), variables 2m_temperature (t2m)
et 2m_dewpoint_temperature (d2m), en kelvins.

Deux modes :
- « series » (par défaut) : jeu reanalysis-era5-single-levels-timeseries, une requête par
  point pour toute la période. Ce jeu est prévu pour des réponses rapides, alors que le
  jeu maillé passe par une file d'attente qui a dépassé 5 heures par année le 11/12/2026 ;
- « grille » : jeu reanalysis-era5-single-levels, une requête par année sur la zone.
Les deux produisent les mêmes fichiers annuels ; seules les années manquantes sont demandées.

Sorties :
- data/raw/era5/t2m_<année>.nc et data/raw/era5/d2m_<année>.nc (horaires, heure UTC) ;
- data/raw/era5/morceaux/ : morceaux reçus du CDS, réutilisés après une interruption ;
- data/raw/geo/departements-1000m.geojson (contours Etalab), si absent.
Journal : logs/fetch_era5.log (JSON Lines).

Clé d'accès : la même clé ECMWF que pour CAMS. Elle est lue dans la variable
d'environnement CDSAPI_KEY, sinon dans la ligne « key: » du fichier .cdsapirc du dossier
personnel ; l'adresse du CDS vient de config/config.yaml (apis.era5_cds). La licence ERA5
doit avoir été acceptée sur la page du jeu.

Usage : python src/ingestion/fetch_era5.py --config config/config.yaml [--mode grille]
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time
import zipfile
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import requests

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/ingestion/fetch_era5.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.ingestion.copernicus import (
    CONTOURS_RELATIFS,
    ErreurCopernicus,
    assurer_contours,
    telecharger_decoupe,
)
from src.utils.journal import Journal

JEU = "reanalysis-era5-single-levels"
JEU_SERIES = "reanalysis-era5-single-levels-timeseries"
LATITUDES = [48.0 + 0.25 * i for i in range(7)]  # 48 à 49,5° N
LONGITUDES = [1.5 + 0.25 * i for i in range(9)]  # 1,5 à 3,5° E
VARIABLES = {"2m_temperature": "t2m", "2m_dewpoint_temperature": "d2m"}
ZONE = [49.5, 1.5, 48.0, 3.5]  # nord, ouest, sud, est
LATENCE_JOURS = 6  # ERA5 est publié avec environ 5 jours de retard
DOSSIER = Path("era5")
JOURNAL_NOM = "fetch_era5.log"


def lire_cle(fichier: Path | None = None) -> str:
    """Clé ECMWF : variable CDSAPI_KEY, sinon ligne « key: » du fichier .cdsapirc."""
    cle = os.environ.get("CDSAPI_KEY", "").strip()
    if cle:
        return cle
    fichier = fichier or Path.home() / ".cdsapirc"
    if fichier.is_file():
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            if ligne.strip().lower().startswith("key:"):
                return ligne.split(":", 1)[1].strip()
    raise ErreurCopernicus(
        "clé ECMWF introuvable : définir CDSAPI_KEY ou créer le fichier .cdsapirc (README)"
    )


def creer_client(url: str) -> Any:
    import cdsapi

    return cdsapi.Client(url=url, key=lire_cle(), quiet=True, progress=False)


def requetes_annee(annee: int, debut: date, fin: date) -> list[dict]:
    """Requêtes d'une année : mois complets, puis le dernier mois partiel jour par jour."""
    premier = max(debut, date(annee, 1, 1)).replace(day=1)
    dernier = min(fin, date(annee, 12, 31))
    commun = {
        "product_type": ["reanalysis"],
        "variable": sorted(VARIABLES),
        "time": [f"{h:02d}:00" for h in range(24)],
        "data_format": "netcdf",
        "download_format": "unarchived",
        "area": ZONE,
        "year": [str(annee)],
    }
    fin_mois = (dernier.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    mois_complets = list(range(premier.month, dernier.month + (dernier == fin_mois)))
    liste = []
    if mois_complets:
        liste.append(
            {
                **commun,
                "month": [f"{m:02d}" for m in mois_complets],
                "day": [f"{j:02d}" for j in range(1, 32)],
            }
        )
    if dernier != fin_mois:
        liste.append(
            {
                **commun,
                "month": [f"{dernier.month:02d}"],
                "day": [f"{j:02d}" for j in range(1, dernier.day + 1)],
            }
        )
    return liste


def ouvrir(chemin: Path, point: tuple[float, float] | None = None):
    """Ouvre un morceau (netCDF, ou zip de netCDF) et le normalise.

    Dimensions renvoyées : time, latitude, longitude ; variables t2m et d2m en kelvins.
    Les dimensions annexes (expver, number) sont réduites en gardant la première valeur
    non manquante. Pour une série temporelle d'un point (jeu « timeseries »), `point`
    donne sa latitude et sa longitude, qui deviennent des dimensions de taille 1.
    """
    import xarray as xr

    with tempfile.TemporaryDirectory() as temporaire:
        fichiers = [chemin]
        if zipfile.is_zipfile(chemin):
            with zipfile.ZipFile(chemin) as archive:
                archive.extractall(temporaire)
            fichiers = sorted(Path(temporaire).rglob("*.nc"))
        morceaux = []
        for fichier in fichiers:
            with xr.open_dataset(fichier) as ds:
                ds = ds.load()
            if "valid_time" in ds.dims:
                ds = ds.rename({"valid_time": "time"})
            if point is not None:  # série temporelle d'un seul point
                ds = ds.drop_vars(
                    [c for c in ("latitude", "longitude", "lat", "lon") if c in ds.variables]
                )
                ds = ds.squeeze([d for d in ds.dims if d != "time" and ds.sizes[d] == 1])
                ds = ds.expand_dims(latitude=[point[0]], longitude=[point[1]])
            for dim in [d for d in ds.dims if d not in ("time", "latitude", "longitude")]:
                tranches = [ds.isel({dim: i}, drop=True) for i in range(ds.sizes[dim])]
                ds = tranches[0]
                for autre in tranches[1:]:
                    ds = ds.combine_first(autre)
            garder = [v for v in ds.data_vars if v in VARIABLES.values()]
            morceaux.append(
                ds[garder].drop_vars(
                    [c for c in ds.coords if c not in ("time", "latitude", "longitude")]
                )
            )
    resultat = xr.merge(morceaux, compat="no_conflicts", join="outer")
    manquantes = set(VARIABLES.values()) - set(resultat.data_vars)
    if manquantes:
        raise ErreurCopernicus(f"variables absentes de {chemin.name} : {sorted(manquantes)}")
    return resultat.sortby(["time", "latitude", "longitude"])


def fichiers_annee(dossier: Path, annee: int) -> dict[str, Path]:
    return {court: dossier / f"{court}_{annee}.nc" for court in VARIABLES.values()}


def annee_complete(dossier: Path, annee: int, debut: date, fin: date) -> bool:
    """Vrai si t2m et d2m de l'année existent et couvrent toutes les heures attendues."""
    import xarray as xr

    attendu_debut = max(debut, date(annee, 1, 1))
    attendu_fin = min(fin, date(annee, 12, 31))
    for chemin in fichiers_annee(dossier, annee).values():
        if not chemin.is_file():
            return False
        with xr.open_dataset(chemin) as ds:
            temps = ds["time"].values
            if (
                str(temps.min())[:10] > attendu_debut.isoformat()
                or str(temps.max())[:13] < f"{attendu_fin.isoformat()}T23"
            ):
                return False
    return True


def requete_point(lat: float, lon: float, debut: date, fin: date) -> dict:
    """Requête d'une série temporelle horaire pour un point de la grille ERA5."""
    return {
        "variable": sorted(VARIABLES),
        "location": {"latitude": lat, "longitude": lon},
        "date": [f"{debut.isoformat()}/{fin.isoformat()}"],
        "data_format": "netcdf",
    }


def telecharger_series(
    client: Any,
    debut: date,
    fin: date,
    dossier: Path,
    journal: Journal,
    attendre: Callable[[float], None],
):
    """Télécharge les 63 points un par un et les assemble en grille (time, latitude, longitude)."""
    import xarray as xr

    refusees: set = set()
    grilles = []
    total = len(LATITUDES) * len(LONGITUDES)
    for numero, (lat, lon) in enumerate(
        ((la, lo) for la in LATITUDES for lo in LONGITUDES), start=1
    ):
        chrono = time.monotonic()
        pieces = telecharger_decoupe(
            client,
            JEU_SERIES,
            requete_point(lat, lon, debut, fin),
            dossier,
            journal,
            attendre,
            refusees,
        )
        grilles.append(ouvrir_morceaux(pieces, (lat, lon)))
        journal(
            "INFO",
            "point reçu",
            point=f"{numero}/{total}",
            latitude=lat,
            longitude=lon,
            duree_secondes_point=round(time.monotonic() - chrono, 1),
        )
    return xr.combine_by_coords(grilles).sortby(["time", "latitude", "longitude"])


def ecrire_annee(ds, dossier: Path, annee: int, debut: date, fin: date) -> int:
    """Écrit t2m_<année>.nc et d2m_<année>.nc pour l'année, bornés à [debut, fin]."""
    borne_debut = np.datetime64(max(debut, date(annee, 1, 1)).isoformat())
    borne_fin = np.datetime64(min(fin, date(annee, 12, 31)).isoformat()) + np.timedelta64(1, "D")
    ds = ds.sel(time=(ds["time"] >= borne_debut) & (ds["time"] < borne_fin))
    dossier.mkdir(parents=True, exist_ok=True)
    for court, chemin in fichiers_annee(dossier, annee).items():
        temporaire = chemin.with_suffix(".nc.tmp")
        ds[[court]].to_netcdf(temporaire)
        temporaire.replace(chemin)
    return int(ds.sizes["time"])


def executer(
    config: dict,
    client: Any = None,
    aujourd_hui: date | None = None,
    attendre: Callable[[float], None] = time.sleep,
    racine: Path = RACINE,
    session: Any = requests,
    mode: str = "series",
) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    aujourd_hui = aujourd_hui or date.today()
    periode = config["periode"]
    debut = date.fromisocalendar(int(periode["debut"][:4]), int(periode["debut"][6:]), 1)
    fin = min(
        date.fromisocalendar(int(periode["fin"][:4]), int(periode["fin"][6:]), 7),
        aujourd_hui - timedelta(days=LATENCE_JOURS),
    )
    dossier = racine / chemins["data_raw"] / DOSSIER
    journal("INFO", "début du téléchargement ERA5", debut=debut.isoformat(), fin=fin.isoformat())
    try:
        assurer_contours(racine / chemins["data_raw"] / CONTOURS_RELATIFS, journal, session)
        client = client or creer_client(config["apis"]["era5_cds"])
    except Exception as exc:  # noqa: BLE001 (réseau, cdsapi absent ou clé absente)
        journal("ERROR", "initialisation impossible (contours ou clé ECMWF)", erreur=str(exc)[:300])
        return 1

    a_faire = [
        a for a in range(debut.year, fin.year + 1) if not annee_complete(dossier, a, debut, fin)
    ]
    for annee in sorted(set(range(debut.year, fin.year + 1)) - set(a_faire)):
        journal("INFO", "année déjà complète, conservée", annee=annee)
    if not a_faire:
        journal("INFO", "fin du téléchargement ERA5", dossier=str(dossier))
        return 0
    if mode == "series":
        debut_series = max(debut, date(a_faire[0], 1, 1))
        journal(
            "INFO",
            "mode séries temporelles : un point à la fois",
            points=len(LATITUDES) * len(LONGITUDES),
            debut=debut_series.isoformat(),
            fin=fin.isoformat(),
            annees=a_faire,
        )
        try:
            ds = telecharger_series(
                client, debut_series, fin, dossier / "series", journal, attendre
            )
        except ErreurCopernicus as exc:
            journal("ERROR", "téléchargement interrompu", erreur=str(exc)[:600])
            return 1
        for annee in a_faire:
            heures = ecrire_annee(ds, dossier, annee, debut, fin)
            journal.nb_lignes_downloaded += heures
            journal("INFO", "année écrite", annee=annee, heures=heures, mode="series")
        journal("INFO", "fin du téléchargement ERA5", dossier=str(dossier))
        return 0

    refusees: set = set()
    for annee in a_faire:
        chrono = time.monotonic()
        try:
            pieces = []
            for requete in requetes_annee(annee, debut, fin):
                pieces += telecharger_decoupe(
                    client, JEU, requete, dossier / "morceaux", journal, attendre, refusees
                )
            ds = ouvrir_morceaux(pieces)
        except ErreurCopernicus as exc:
            journal("ERROR", "téléchargement interrompu", annee=annee, erreur=str(exc)[:600])
            return 1
        heures = ecrire_annee(ds, dossier, annee, debut, fin)
        journal.nb_lignes_downloaded += heures
        journal(
            "INFO",
            "année écrite",
            annee=annee,
            heures=heures,
            points=int(ds.sizes["latitude"] * ds.sizes["longitude"]),
            morceaux=len(pieces),
            duree_secondes_annee=round(time.monotonic() - chrono, 1),
        )
    journal("INFO", "fin du téléchargement ERA5", dossier=str(dossier))
    return 0


def ouvrir_morceaux(pieces: list[Path], point: tuple[float, float] | None = None):
    import xarray as xr

    jeux = [ouvrir(p, point) for p in pieces]
    ds = xr.concat(jeux, dim="time") if len(jeux) > 1 else jeux[0]
    _, uniques = np.unique(ds["time"].values, return_index=True)
    return ds.isel(time=np.sort(uniques))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config",
        default=str(RACINE / "config" / "config.yaml"),
        help="chemin du fichier de configuration",
    )
    parser.add_argument(
        "--mode",
        choices=["series", "grille"],
        default="series",
        help="series : un point à la fois (rapide) ; grille : une année à la fois (file d'attente)",
    )
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration invalide : {exc}", file=sys.stderr)
        return 2
    return executer(config, mode=args.mode)


if __name__ == "__main__":
    sys.exit(main())
