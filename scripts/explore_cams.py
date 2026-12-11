"""Exploration de CAMS sur l'ADS avant l'écriture de fetch_atmo.py (PULMO-009).

Prérequis : un compte ECMWF, les licences CAMS acceptées sur les pages des deux jeux
(cams-europe-air-quality-reanalyses et cams-europe-air-quality-forecasts), et la clé
d'API dans le fichier .cdsapirc du dossier personnel (voir le README).

Le script :
1. télécharge les contours des départements (Etalab, 1 km) dans data/raw/geo/ ;
2. demande un mois de NO2 de la réanalyse validée 2024 limité à l'Île-de-France ;
   si l'ADS refuse la zone et que --europe est donné, redemande l'Europe entière ;
3. demande deux jours d'analyses récentes (jeu des prévisions, type analysis) sur l'IDF ;
4. décrit chaque fichier reçu (taille, dimensions, coordonnées, unités) et écrit le
   résumé dans data/api_tests/cams_structure.json.

Usage : python scripts/explore_cams.py [--europe]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
import zipfile
from datetime import date, timedelta
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "data" / "api_tests" / "cams"
RESUME = RACINE / "data" / "api_tests" / "cams_structure.json"
CONTOURS = RACINE / "data" / "raw" / "geo" / "departements-1000m.geojson"
URL_CONTOURS = (
    "https://etalab-datasets.geo.data.gouv.fr/contours-administratifs/latest/geojson/"
    "departements-1000m.geojson"
)
ZONE_IDF = [49.3, 1.4, 48.1, 3.6]  # nord, ouest, sud, est
DEPARTEMENTS = {"75", "77", "78", "91", "92", "93", "94", "95"}


def telecharger_contours() -> dict:
    reponse = requests.get(URL_CONTOURS, timeout=120)
    reponse.raise_for_status()
    donnees = reponse.json()
    codes = {str(f["properties"].get("code")) for f in donnees["features"]}
    CONTOURS.parent.mkdir(parents=True, exist_ok=True)
    CONTOURS.write_bytes(reponse.content)
    return {
        "url": URL_CONTOURS,
        "octets": len(reponse.content),
        "proprietes": sorted(donnees["features"][0]["properties"]),
        "departements_idf_presents": sorted(DEPARTEMENTS & codes),
    }


def decrire(chemin: Path) -> dict:
    """Décrit un fichier netCDF (ou une archive zip de netCDF) avec xarray."""
    import xarray as xr

    fichiers = [chemin]
    if zipfile.is_zipfile(chemin):
        cible = chemin.with_suffix("")
        with zipfile.ZipFile(chemin) as archive:
            archive.extractall(cible)
        fichiers = sorted(p for p in cible.rglob("*") if p.is_file())
    descriptions = []
    for fichier in fichiers:
        with xr.open_dataset(fichier) as ds:
            coords = {}
            for nom, coord in ds.coords.items():
                valeurs = coord.values.ravel()
                coords[nom] = {
                    "taille": int(valeurs.size),
                    "type": str(coord.dtype),
                    "premiere": str(valeurs[0]) if valeurs.size else None,
                    "derniere": str(valeurs[-1]) if valeurs.size else None,
                }
            variables = {
                nom: {
                    "dimensions": list(v.dims),
                    "forme": list(v.shape),
                    "unites": v.attrs.get("units"),
                    "nom_long": v.attrs.get("long_name"),
                    "min": float(v.min()),
                    "max": float(v.max()),
                }
                for nom, v in ds.data_vars.items()
            }
            descriptions.append(
                {
                    "fichier": fichier.name,
                    "octets": fichier.stat().st_size,
                    "dimensions": {k: int(v) for k, v in ds.sizes.items()},
                    "coordonnees": coords,
                    "variables": variables,
                    "attributs": {k: str(v)[:200] for k, v in ds.attrs.items()},
                }
            )
    return {"archive_octets": chemin.stat().st_size, "fichiers": descriptions}


def essayer(client, jeu: str, requete: dict, cible: Path) -> dict:
    debut = time.monotonic()
    print(f"  requête {jeu} : {json.dumps(requete)}")
    try:
        client.retrieve(jeu, requete, str(cible))
    except Exception as exc:  # noqa: BLE001 (on veut le message exact de l'ADS)
        print(f"  -> refus : {exc}")
        return {
            "jeu": jeu,
            "requete": requete,
            "ok": False,
            "erreur": str(exc)[:2000],
            "trace": traceback.format_exc()[-1500:],
        }
    duree = round(time.monotonic() - debut, 1)
    print(f"  -> reçu en {duree} s ({cible.stat().st_size} octets)")
    return {
        "jeu": jeu,
        "requete": requete,
        "ok": True,
        "duree_secondes": duree,
        "description": decrire(cible),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--europe",
        action="store_true",
        help="si la zone est refusée, redemander la réanalyse sur l'Europe",
    )
    args = parser.parse_args()
    DOSSIER.mkdir(parents=True, exist_ok=True)
    resume: dict = {}

    print("[1] Contours des départements (Etalab)")
    resume["contours"] = telecharger_contours()
    print(f"    {resume['contours']}")

    try:
        import cdsapi

        client = cdsapi.Client()
    except Exception as exc:  # noqa: BLE001 (clé absente ou mal formée)
        print(f"ERREUR : client CAMS non configuré ({exc}). Voir la section CAMS du README.")
        return 1

    print("[2] Réanalyse européenne validée, NO2, janvier 2024")
    base = {
        "variable": ["nitrogen_dioxide"],
        "model": ["ensemble"],
        "level": ["0"],
        "type": ["validated_reanalysis"],
        "year": ["2024"],
        "month": ["01"],
    }
    resume["reanalyse_zone"] = essayer(
        client,
        "cams-europe-air-quality-reanalyses",
        {**base, "area": ZONE_IDF},
        DOSSIER / "reanalyse_zone.zip",
    )
    if not resume["reanalyse_zone"]["ok"] and args.europe:
        resume["reanalyse_europe"] = essayer(
            client, "cams-europe-air-quality-reanalyses", base, DOSSIER / "reanalyse_europe.zip"
        )

    print("[3] Analyses récentes (jeu des prévisions), NO2, 2 jours")
    hier = date.today() - timedelta(days=2)
    requete = {
        "variable": ["nitrogen_dioxide"],
        "model": ["ensemble"],
        "level": ["0"],
        "type": ["analysis"],
        "leadtime_hour": ["0"],
        "time": [f"{h:02d}:00" for h in range(24)],
        "date": [f"{hier - timedelta(days=1)}/{hier}"],
        "data_format": "netcdf_zip",
        "area": ZONE_IDF,
    }
    resume["analyse_recente"] = essayer(
        client, "cams-europe-air-quality-forecasts", requete, DOSSIER / "analyse.zip"
    )
    debut_2021 = dict(requete, date=["2021-01-04/2021-01-05"])
    resume["analyse_2021"] = essayer(
        client, "cams-europe-air-quality-forecasts", debut_2021, DOSSIER / "analyse_2021.zip"
    )

    RESUME.write_text(json.dumps(resume, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[4] Résumé écrit dans {RESUME.relative_to(RACINE)} : envoyez ce fichier à Claude.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
