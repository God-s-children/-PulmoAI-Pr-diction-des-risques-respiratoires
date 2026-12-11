"""Jours fériés français de 2020 à 2026 et variable hebdomadaire « ferie » (PULMO-013).

Source : package Python holidays (calendrier national, sans téléchargement), appelé par
holidays.France(years=range(2020, 2027), language="fr"). La langue est fixée pour que les
noms ne dépendent pas des réglages régionaux de la machine. Les jours fériés propres à
l'Alsace-Moselle, les ponts et les grèves sont hors périmètre.

Sorties :
- data/raw/jours_feries.csv : date (AAAA-MM-JJ), nom_ferie, semaine (ISO AAAA-Www) ;
- data/clean/feries_semaine.csv : semaine, departement, ferie (booléen, vrai si au moins un
  jour férié tombe dans la semaine ISO, du lundi au dimanche), pour les 8 départements et les
  semaines de la période de la configuration.
Journal : logs/generate_feries.log (JSON Lines).

Usage : python src/ingestion/generate_feries.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import holidays
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/ingestion/generate_feries.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

ANNEES = range(2020, 2027)
LANGUE = "fr"
COLONNES = ["semaine", "departement", "ferie"]
BRUT_NOM = "jours_feries.csv"
SORTIE_NOM = "feries_semaine.csv"
JOURNAL_NOM = "generate_feries.log"


def semaine_iso(jour: date) -> str:
    annee, numero, _ = jour.isocalendar()
    return f"{annee}-W{numero:02d}"


def jours_feries(annees: range = ANNEES) -> pd.DataFrame:
    """Jours fériés nationaux, triés par date, avec leur semaine ISO."""
    # langue fixée : sinon les noms suivent les réglages régionaux de la machine
    fr_holidays = holidays.France(years=annees, language=LANGUE)
    tableau = pd.DataFrame(
        [(jour.isoformat(), nom, semaine_iso(jour)) for jour, nom in sorted(fr_holidays.items())],
        columns=["date", "nom_ferie", "semaine"],
    )
    return tableau


def semaines_entre(debut: str, fin: str) -> list[str]:
    courant = date.fromisocalendar(int(debut[:4]), int(debut[6:]), 1)
    dernier = date.fromisocalendar(int(fin[:4]), int(fin[6:]), 1)
    semaines = []
    while courant <= dernier:
        semaines.append(semaine_iso(courant))
        courant += timedelta(weeks=1)
    return semaines


def variable_hebdomadaire(
    feries: pd.DataFrame, semaines: list[str], departements: list[str]
) -> pd.DataFrame:
    """ferie vrai si et seulement si la semaine contient au moins un jour férié."""
    avec_ferie = set(feries["semaine"])
    tableau = pd.DataFrame(
        [(s, d, s in avec_ferie) for d in departements for s in semaines], columns=COLONNES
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
    feries = jours_feries()
    par_annee = feries.groupby(feries["date"].str[:4]).size().to_dict()
    journal.nb_lignes_downloaded = len(feries)
    journal(
        "INFO",
        "jours fériés générés",
        source=f"holidays {holidays.__version__}",
        total=len(feries),
        par_annee=par_annee,
    )
    ecrire(
        racine / chemins["data_raw"] / BRUT_NOM,
        feries.to_csv(index=False, lineterminator="\n").encode("utf-8"),
    )
    semaines = semaines_entre(config["periode"]["debut"], config["periode"]["fin"])
    hebdo = variable_hebdomadaire(feries, semaines, config["departements"])
    sortie = racine / chemins["data_clean"] / SORTIE_NOM
    ecrire(sortie, hebdo.to_csv(index=False, lineterminator="\n").encode("utf-8"))
    nb = int(hebdo[hebdo["departement"] == config["departements"][0]]["ferie"].sum())
    journal(
        "INFO",
        "fin de la génération",
        nb_lignes=len(hebdo),
        semaines=len(semaines),
        semaines_avec_ferie=nb,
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
