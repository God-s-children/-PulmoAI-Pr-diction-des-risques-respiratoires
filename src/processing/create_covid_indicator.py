"""Indicateur binaire de la période Covid : années ISO 2020 et 2021 (PULMO-015).

periode_covid vaut True pour les semaines ISO de 2020-W01 à 2021-W52 (105 semaines, l'année
ISO 2020 comptant 53 semaines) et False ensuite. L'indicateur est défini sur l'année ISO de
la semaine, pas sur les dates civiles : la semaine 2020-W53 (28/12/2020 au 03/01/2021) est
donc vraie.

Couverture : de 2020-W01, fixé quel que soit le début de la période d'étude, jusqu'à
periode.fin de la configuration. Les semaines de 2020, antérieures aux données sanitaires
(2021-W01), sont ignorées lors de la fusion des tables (PULMO-016).

Usage : utile aux modèles d'apprentissage automatique et aux analyses de sensibilité ; il
n'entre pas dans le DLNM principal, où il serait presque colinéaire à la spline du temps
(PULMO-027).

Sortie : data/clean/covid_semaine.csv (semaine, departement, periode_covid).
Journal : logs/create_covid_indicator.log (JSON Lines).

Usage : python src/processing/create_covid_indicator.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
if (
    str(RACINE) not in sys.path
):  # exécution directe : python src/processing/create_covid_indicator.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

DEBUT_INDICATEUR = "2020-W01"
ANNEES_COVID = {2020, 2021}
COLONNES = ["semaine", "departement", "periode_covid"]
SORTIE_NOM = "covid_semaine.csv"
JOURNAL_NOM = "create_covid_indicator.log"


def semaines_entre(debut: str, fin: str) -> list[str]:
    courant = date.fromisocalendar(int(debut[:4]), int(debut[6:]), 1)
    dernier = date.fromisocalendar(int(fin[:4]), int(fin[6:]), 1)
    semaines = []
    while courant <= dernier:
        annee, numero, _ = courant.isocalendar()
        semaines.append(f"{annee}-W{numero:02d}")
        courant += timedelta(weeks=1)
    return semaines


def est_covid(semaine: str) -> bool:
    """Vrai si l'année ISO de la semaine (AAAA-Www) est 2020 ou 2021."""
    return int(semaine[:4]) in ANNEES_COVID


def indicateur(semaines: list[str], departements: list[str]) -> pd.DataFrame:
    tableau = pd.DataFrame(
        [(s, d, est_covid(s)) for d in departements for s in semaines], columns=COLONNES
    )
    return tableau.sort_values(["departement", "semaine"]).reset_index(drop=True)


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    debut = min(DEBUT_INDICATEUR, config["periode"]["debut"])
    semaines = semaines_entre(debut, config["periode"]["fin"])
    tableau = indicateur(semaines, config["departements"])
    sortie = racine / chemins["data_clean"] / SORTIE_NOM
    ecrire(sortie, tableau.to_csv(index=False, lineterminator="\n").encode("utf-8"))
    vraies = tableau[tableau["departement"] == config["departements"][0]]["periode_covid"]
    journal(
        "INFO",
        "indicateur Covid créé",
        debut=debut,
        fin=config["periode"]["fin"],
        nb_lignes=len(tableau),
        semaines=len(semaines),
        semaines_covid_par_departement=int(vraies.sum()),
        lignes_vraies=int(tableau["periode_covid"].sum()),
        sortie=str(sortie),
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config",
        default=str(RACINE / "config" / "config.yaml"),
        help="chemin du fichier de configuration",
    )
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration invalide : {exc}", file=sys.stderr)
        return 2
    return executer(config)


if __name__ == "__main__":
    sys.exit(main())
