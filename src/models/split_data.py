"""Découpage chronologique des variables en jeux d'entraînement et de test (PULMO-035).

Entrée : data/features/features.csv (PULMO-017). Sorties : data/models/train.csv (semaines
jusqu'à decoupage.fin_entrainement incluse) et data/models/test.csv (à partir de
decoupage.debut_test), les deux bornes étant lues dans config/config.yaml. Les semaines sont
comparées par le lundi de chaque semaine ISO, jamais comme des chaînes de caractères.

Journal : logs/split_stats.log (JSON Lines) avec, pour chaque jeu, le nombre de lignes, la part
d'entraînement, les moyennes et écarts types du taux d'asthme, des polluants et de la température,
et le test de Kolmogorov et Smirnov entre les deux jeux. Une valeur p inférieure ou égale à 0,05
produit un avertissement, qui ne bloque pas le découpage : un écart de distribution entre deux
périodes est attendu (tendance, épisodes de pollution) et doit seulement être connu.

Usage (à la racine du projet) :
    python src/models/split_data.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from scipy import stats

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/split_data.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

ENTREE_RELATIVE = Path("features") / "features.csv"  # sous le dossier parent de data/clean
SORTIE_DOSSIER = Path("models")
JOURNAL_NOM = "split_stats.log"
VARIABLES_SUIVIES = ["taux_asthme", "pm25_mean", "no2_mean", "o3_mean", "temperature_mean"]
SEUIL_KS = 0.05
PART_MIN, PART_MAX = 0.65, 0.85


class ErreurDecoupage(Exception):
    """Entrée absente, incomplète ou découpage incohérent."""


def lundi(semaine: str) -> date:
    """Lundi de la semaine ISO AAAA-Www."""
    return date.fromisocalendar(int(semaine[:4]), int(semaine[6:]), 1)


def decouper(
    variables: pd.DataFrame, fin_entrainement: str, debut_test: str
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sépare les lignes par la date du lundi de leur semaine ; les semaines strictement entre
    les deux bornes (aucune avec la configuration du projet) ne vont dans aucun jeu."""
    manquantes = sorted({"departement", "semaine", *VARIABLES_SUIVIES} - set(variables.columns))
    if manquantes:
        raise ErreurDecoupage(f"colonnes absentes de features.csv : {manquantes}")
    if lundi(debut_test) <= lundi(fin_entrainement):
        raise ErreurDecoupage("debut_test doit suivre strictement fin_entrainement")
    jours = variables["semaine"].map(lundi)
    train = variables[jours <= lundi(fin_entrainement)].reset_index(drop=True)
    test = variables[jours >= lundi(debut_test)].reset_index(drop=True)
    if train.empty or test.empty:
        raise ErreurDecoupage(f"jeu vide : {len(train)} lignes d'entraînement, {len(test)} de test")
    verifier_sans_fuite(train, test)
    return train, test


def verifier_sans_fuite(train: pd.DataFrame, test: pd.DataFrame) -> None:
    """La dernière semaine d'entraînement doit précéder strictement la première de test."""
    derniere = max(train["semaine"].map(lundi))
    premiere = min(test["semaine"].map(lundi))
    if not derniere < premiere:
        raise ErreurDecoupage(
            f"fuite temporelle : entraînement jusqu'au {derniere}, test dès le {premiere}"
        )


def statistiques(train: pd.DataFrame, test: pd.DataFrame) -> dict[str, dict[str, float]]:
    """Moyenne et écart type de chaque variable dans chaque jeu, et test de Kolmogorov et Smirnov."""
    resultats = {}
    for variable in VARIABLES_SUIVIES:
        a, b = train[variable].dropna(), test[variable].dropna()
        ks = stats.ks_2samp(a, b)
        resultats[variable] = {
            "moyenne_train": round(float(a.mean()), 4),
            "ecart_type_train": round(float(a.std()), 4),
            "moyenne_test": round(float(b.mean()), 4),
            "ecart_type_test": round(float(b.std()), 4),
            "ks_statistique": round(float(ks.statistic), 4),
            "ks_p": float(ks.pvalue),
        }
    return resultats


def ecrire(chemin: Path, table: pd.DataFrame) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(
        table.to_csv(index=False, lineterminator="\n", float_format="%.6f").encode("utf-8")
    )
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    donnees = racine / Path(chemins["data_clean"]).parent
    entree, sortie = donnees / ENTREE_RELATIVE, donnees / SORTIE_DOSSIER
    fin, debut = config["decoupage"]["fin_entrainement"], config["decoupage"]["debut_test"]
    journal(
        "INFO", "début du découpage", entree=str(entree), fin_entrainement=fin, debut_test=debut
    )
    if not entree.is_file():
        journal(
            "ERROR",
            "fichier introuvable : lancer src/processing/feature_engineering.py",
            fichier=str(entree),
        )
        print(f"Fichier introuvable : {entree}", file=sys.stderr)
        return 1
    variables = pd.read_csv(entree, dtype={"departement": str, "semaine": str})
    journal.nb_lignes_downloaded = len(variables)
    try:
        train, test = decouper(variables, fin, debut)
    except ErreurDecoupage as exc:
        journal("ERROR", "découpage impossible", erreur=str(exc))
        print(f"Découpage impossible : {exc}", file=sys.stderr)
        return 1
    part = len(train) / (len(train) + len(test))
    ecrire(sortie / "train.csv", train)
    ecrire(sortie / "test.csv", test)
    resultats = statistiques(train, test)
    journal(
        "INFO",
        "découpage chronologique",
        lignes_train=len(train),
        lignes_test=len(test),
        part_train=round(part, 4),
        semaines_train=f"{min(train['semaine'])} à {max(train['semaine'])}",
        semaines_test=f"{min(test['semaine'])} à {max(test['semaine'])}",
        lignes_hors_jeux=len(variables) - len(train) - len(test),
        sans_fuite=True,
    )
    if not PART_MIN <= part <= PART_MAX:
        journal(
            "WARNING", "part d'entraînement hors de la plage attendue", part_train=round(part, 4)
        )
    for variable, valeurs in resultats.items():
        journal("INFO", "statistiques par jeu", variable=variable, **valeurs)
        if valeurs["ks_p"] <= SEUIL_KS:
            journal(
                "WARNING",
                "distributions différentes entre entraînement et test (non bloquant)",
                variable=variable,
                ks_p=valeurs["ks_p"],
            )
    differentes = [v for v, r in resultats.items() if r["ks_p"] <= SEUIL_KS]
    print(
        f"train : {len(train)} lignes, test : {len(test)} lignes, part d'entraînement {100 * part:.1f} % ; "
        f"Kolmogorov-Smirnov p <= {SEUIL_KS} pour {len(differentes)} variable(s) sur {len(resultats)}"
        + (f" ({', '.join(differentes)}, avertissement non bloquant)" if differentes else "")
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
