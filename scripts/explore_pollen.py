"""Exploration des concentrations de pollen CAMS sur l'ADS (PULMO-077).

Constat du 11/12/2026 : la réanalyse européenne ne contient aucune variable de pollen ; seul le
jeu des prévisions (cams-europe-air-quality-forecasts, archive glissante de 3 ans) en propose,
en grains/m³. Ce script teste, pour chaque espèce et en pleine saison (mi-mai) :
- le type « analysis » ;
- le type « forecast » (échéances 0 à 23 h du run de 00 h, soit la journée elle-même) ;
pour mai 2026 et mai 2024, afin de mesurer la profondeur réelle de l'archive.
Résumé : data/api_tests/pollen_structure.json.

Usage : python scripts/explore_pollen.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scripts"))

from explore_cams import essayer

DOSSIER = RACINE / "data" / "api_tests" / "pollen"
RESUME = RACINE / "data" / "api_tests" / "pollen_structure.json"
JEU = "cams-europe-air-quality-forecasts"
ZONE_IDF = [49.3, 1.4, 48.1, 3.6]
ESPECES = [
    "alder_pollen",
    "birch_pollen",
    "grass_pollen",
    "hazel_pollen",
    "mugwort_pollen",
    "olive_pollen",
    "ragweed_pollen",
]
HEURES = [f"{h:02d}:00" for h in range(24)]


def requete(especes: list[str], type_: str, jour: str) -> dict:
    base = {
        "variable": especes,
        "model": ["ensemble"],
        "level": ["0"],
        "date": [f"{jour}/{jour}"],
        "data_format": "netcdf_zip",
        "area": ZONE_IDF,
    }
    if type_ == "analysis":
        return {**base, "type": ["analysis"], "time": HEURES, "leadtime_hour": ["0"]}
    return {
        **base,
        "type": ["forecast"],
        "time": ["00:00"],
        "leadtime_hour": [str(h) for h in range(24)],
    }


def main() -> int:
    import cdsapi

    client = cdsapi.Client()
    DOSSIER.mkdir(parents=True, exist_ok=True)
    resume: dict = {}
    # 1. une espèce, les deux types, mai 2026 : quel type porte le pollen ?
    for type_ in ("analysis", "forecast"):
        cle = f"graminees_{type_}_2026-05-14"
        print(f"[{cle}]")
        resume[cle] = essayer(
            client,
            JEU,
            requete(["grass_pollen"], type_, "2026-05-14"),
            DOSSIER / f"{cle}.zip",
        )
    types_ok = [t for t in ("analysis", "forecast") if resume[f"graminees_{t}_2026-05-14"]["ok"]]
    if not types_ok:
        RESUME.write_text(json.dumps(resume, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Aucun type accepté pour les graminées en mai 2026 : envoyez le résumé à Claude.")
        return 1
    type_ = types_ok[0]
    # 2. toutes les espèces avec le type accepté
    for espece in ESPECES:
        cle = f"{espece}_{type_}_2026-05-14"
        print(f"[{cle}]")
        resume[cle] = essayer(
            client, JEU, requete([espece], type_, "2026-05-14"), DOSSIER / f"{cle}.zip"
        )
    # 3. profondeur de l'archive
    for jour in ("2024-05-14", "2023-12-15", "2023-05-15"):
        cle = f"graminees_{type_}_{jour}"
        print(f"[{cle}]")
        resume[cle] = essayer(
            client, JEU, requete(["grass_pollen"], type_, jour), DOSSIER / f"{cle}.zip"
        )
    RESUME.write_text(json.dumps(resume, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Acceptées :", [k for k, r in resume.items() if r["ok"]])
    print(f"Résumé écrit dans {RESUME.relative_to(RACINE)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
