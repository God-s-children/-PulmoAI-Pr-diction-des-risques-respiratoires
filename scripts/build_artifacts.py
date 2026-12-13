"""Copie les fichiers lus par l'application vers artifacts/ (PULMO-064).

Les sources restent dans models/ et data/, exclus du dépôt. artifacts/ est versionné.
Un fichier de plus de 50 Mo, ou un ensemble de plus de 200 Mo, arrête le script :
GitHub refuse les fichiers de plus de 100 Mo.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DESTINATION = RACINE / "artifacts"
PLAFOND_FICHIER = 50 * 1024 * 1024
PLAFOND_TOTAL = 200 * 1024 * 1024
CODES_IDF = {"75", "77", "78", "91", "92", "93", "94", "95"}

# (source relative à la racine, nom dans artifacts/)
COPIES = (
    ("models/xgboost_v1.pkl", "xgboost_v1.pkl"),
    ("models/xgboost_q05_v1.pkl", "xgboost_q05_v1.pkl"),
    ("models/xgboost_q50_v1.pkl", "xgboost_q50_v1.pkl"),
    ("models/xgboost_q95_v1.pkl", "xgboost_q95_v1.pkl"),
    ("models/shap_explainer_v1.pkl", "shap_explainer_v1.pkl"),
    ("models/xgboost_v1_metadata.json", "xgboost_v1_metadata.json"),
    ("models/xgboost_final_metrics.csv", "xgboost_final_metrics.csv"),
    ("models/xgboost_quantiles_metrics.csv", "xgboost_quantiles_metrics.csv"),
    ("data/pulmoai.duckdb", "pulmoai.duckdb"),
)
CONTOURS_SOURCE = Path("data/raw/geo/departements-1000m.geojson")
CONTOURS_NOM = "idf_departements.geojson"


def mo(octets: int) -> str:
    return f"{octets / (1024 * 1024):.2f} Mo"


def copier(source: Path, cible: Path) -> int:
    if not source.is_file():
        raise SystemExit(f"source absente : {source}")
    shutil.copy2(source, cible)
    return cible.stat().st_size


def ecrire_contours(source: Path, cible: Path) -> int:
    """Huit départements seulement : la carte indexe chaque polygone par son code."""
    if not source.is_file():
        raise SystemExit(f"source absente : {source}")
    collection = json.loads(source.read_text(encoding="utf-8"))
    features = [
        feature
        for feature in collection["features"]
        if str(feature["properties"]["code"]).zfill(2) in CODES_IDF
    ]
    if len(features) != 8:
        raise SystemExit(f"contours : {len(features)} départements, 8 attendus")
    cible.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False),
        encoding="utf-8",
    )
    return cible.stat().st_size


def verifier(tailles: list[tuple[str, int]]) -> None:
    total = 0
    for nom, taille in tailles:
        total += taille
        if taille > PLAFOND_FICHIER:
            raise SystemExit(f"{nom} pèse {mo(taille)}, au-dessus de 50 Mo")
    if total > PLAFOND_TOTAL:
        raise SystemExit(f"ensemble {mo(total)}, au-dessus de 200 Mo")


def main() -> None:
    DESTINATION.mkdir(exist_ok=True)
    tailles: list[tuple[str, int]] = []
    for relatif, nom in COPIES:
        taille = copier(RACINE / relatif, DESTINATION / nom)
        tailles.append((nom, taille))
    taille_contours = ecrire_contours(RACINE / CONTOURS_SOURCE, DESTINATION / CONTOURS_NOM)
    tailles.append((CONTOURS_NOM, taille_contours))
    verifier(tailles)
    total = sum(taille for _, taille in tailles)
    for nom, taille in tailles:
        print(f"{nom}\t{mo(taille)}")
    print(f"total\t{mo(total)}")


if __name__ == "__main__":
    sys.exit(main() or 0)
