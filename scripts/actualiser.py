"""Met à jour les séries et réentraîne le modèle lorsqu'une semaine OSCOUR est publiée.

Sans clé Copernicus (CDSAPI_KEY ou ~/.cdsapirc), le modèle déjà en ligne n'est pas touché.
Si la nouvelle erreur absolue moyenne dépasse de plus de 15 % celle des artefacts affichés,
les artefacts ne sont pas remplacés.

Usage, depuis la racine :
    python scripts/actualiser.py
"""

from __future__ import annotations

import csv
import os
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.ingestion.fetch_oscour import JEU, semaine_iso

CONFIG = RACINE / "config" / "config.yaml"
METRIQUES = RACINE / "artifacts" / "xgboost_final_metrics.csv"
PLAFOND = 1.15
ETAPES = (
    ("src/ingestion/fetch_oscour.py", []),
    ("src/processing/clean_oscour.py", []),
    ("src/ingestion/fetch_sentinelles.py", []),
    ("src/ingestion/fetch_vacances.py", []),
    ("src/ingestion/generate_feries.py", []),
    ("src/ingestion/fetch_population.py", []),
    ("src/processing/create_covid_indicator.py", []),
    ("src/ingestion/fetch_atmo.py", []),
    ("src/processing/aggregate_pollution.py", []),
    ("src/ingestion/fetch_era5.py", []),
    ("src/processing/aggregate_meteo.py", []),
    ("src/ingestion/fetch_pollen.py", []),
    ("src/processing/aggregate_pollen.py", []),
    ("src/processing/merge_data.py", []),
    ("src/processing/feature_engineering.py", []),
    ("src/models/split_data.py", []),
    ("src/models/optimize_xgboost.py", ["--aleatoire"]),
    ("src/models/evaluate_xgboost.py", []),
    ("src/models/export_model.py", []),
    ("src/models/train_xgboost_quantiles.py", []),
    ("src/models/compute_shap.py", []),
    ("src/db/import_data.py", []),
)


def decider(fin: str, publiee: str, cle: bool) -> str:
    """rien : déjà à jour. sans_cle : semaine nouvelle, modèle conservé. lancer : enchaîner."""
    if publiee <= fin:
        return "rien"
    if not cle:
        return "sans_cle"
    return "lancer"


def remplacer_fin(texte: str, semaine: str) -> str:
    nouveau, nombre = re.subn(
        r"^([ \t]*fin:[ \t]*)\d{4}-W\d{2}[ \t]*$",
        rf"\g<1>{semaine}",
        texte,
        count=1,
        flags=re.MULTILINE,
    )
    if nombre != 1:
        raise ValueError("la ligne fin de la période est introuvable")
    return nouveau


def lire_mae(chemin: Path) -> float | None:
    if not chemin.is_file():
        return None
    with chemin.open(encoding="utf-8", newline="") as fichier:
        for ligne in csv.DictReader(fichier):
            if ligne.get("modele") == "xgboost_optimized_v1" and ligne.get("MAE"):
                return float(ligne["MAE"])
    return None


def accepter(ancienne: float | None, nouvelle: float | None, plafond: float = PLAFOND) -> bool:
    if nouvelle is None:
        return False
    if ancienne is None:
        return True
    return nouvelle <= ancienne * plafond


def message(decision: str, fin: str, publiee: str) -> str:
    """Ligne de journal. Sans clé, elle dit que le modèle affiché ne change pas."""
    texte = f"{decision} fin={fin} publiee={publiee}"
    if decision == "sans_cle":
        return f"{texte} : clé Copernicus absente, le modèle reste inchangé"
    return texte


def ecrire_fin(config: Path, original: str, publiee: str) -> None:
    config.write_text(remplacer_fin(original, publiee), encoding="utf-8")


def conclure(config: Path, original: str, ancienne: float | None, nouvelle: float | None) -> str:
    """publier si l'erreur est acceptable. Sinon, remet la configuration d'origine."""
    if not accepter(ancienne, nouvelle):
        config.write_text(original, encoding="utf-8")
        return "refus"
    return "publier"


def cle_disponible() -> bool:
    if os.environ.get("CDSAPI_KEY", "").strip():
        return True
    fichier = Path.home() / ".cdsapirc"
    if not fichier.is_file():
        return False
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        if ligne.strip().lower().startswith("key:") and ligne.split(":", 1)[1].strip():
            return True
    return False


def derniere_publiee(session, base: str) -> str:
    """Dernière semaine OSCOUR de Paris, tous âges, au format AAAA-Www."""
    url = f"{base.rstrip('/')}/catalog/datasets/{JEU}/records"
    params = {
        "select": "semaine",
        "where": 'dep="75" and sursaud_cl_age_gene="Tous âges"',
        "order_by": "semaine desc",
        "limit": 1,
    }
    reponse = session.get(url, params=params, timeout=60)
    reponse.raise_for_status()
    corps = reponse.json()
    resultats = corps.get("results") or []
    if not resultats or "semaine" not in resultats[0]:
        raise ValueError("l'API Odissé n'a pas renvoyé de semaine")
    return semaine_iso(resultats[0]["semaine"])


def enchainement(racine: Path) -> int:
    config = str(racine / "config" / "config.yaml")
    for script, extra in ETAPES:
        commande = [sys.executable, str(racine / script), "--config", config, *extra]
        print(" ".join(commande), flush=True)
        code = subprocess.run(commande, check=False, cwd=racine).returncode
        if code != 0:
            print(f"étape interrompue ({code}) : {script}", file=sys.stderr)
            return code
    return 0


def noter(semaine: str) -> None:
    sortie = os.environ.get("GITHUB_OUTPUT")
    if not sortie:
        return
    with open(sortie, "a", encoding="utf-8") as fichier:
        fichier.write(f"publier=oui\nsemaine={semaine}\n")


def main() -> int:
    try:
        config = load_config(CONFIG)
    except ConfigError as exc:
        print(f"Configuration invalide : {exc}", file=sys.stderr)
        return 2
    fin = config["periode"]["fin"]
    try:
        import requests

        publiee = derniere_publiee(requests.Session(), config["apis"]["odisse"])
    except Exception as exc:  # noqa: BLE001 (réseau ou réponse inattendue)
        print(f"semaine publiée illisible : {exc}", file=sys.stderr)
        return 1
    decision = decider(fin, publiee, cle_disponible())
    print(message(decision, fin, publiee))
    if decision != "lancer":
        return 0
    ancienne = lire_mae(METRIQUES)
    original = CONFIG.read_text(encoding="utf-8")
    ecrire_fin(CONFIG, original, publiee)
    if enchainement(RACINE) != 0:
        CONFIG.write_text(original, encoding="utf-8")
        return 1
    nouvelle = lire_mae(RACINE / "models" / "xgboost_final_metrics.csv")
    if conclure(CONFIG, original, ancienne, nouvelle) == "refus":
        print(
            f"modèle conservé : MAE {nouvelle} contre {ancienne}, seuil {PLAFOND}",
            file=sys.stderr,
        )
        return 0
    code = subprocess.run(
        [sys.executable, str(RACINE / "scripts" / "build_artifacts.py")],
        check=False,
        cwd=RACINE,
    ).returncode
    if code != 0:
        CONFIG.write_text(original, encoding="utf-8")
        return code
    noter(publiee)
    print(f"artefacts prêts jusqu'à {publiee}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
