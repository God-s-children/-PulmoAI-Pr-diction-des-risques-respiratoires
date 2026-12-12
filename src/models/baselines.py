"""Modèles de référence : prévision naïve sur 4 semaines et modèle quasi-Poisson (PULMO-036).

Entrées : data/models/train.csv et data/models/test.csv (PULMO-035). Sorties :
models/baseline_naive.pkl, models/baseline_glm.pkl et models/baseline_metrics.csv.
Journal : logs/baselines.log.

- Prévision naïve : le taux de la semaine t d'un département est la moyenne de ses taux des
  semaines t-4 à t-1 (colonnes taux_asthme_lag1 à taux_asthme_lag4 de PULMO-017, calculées sur
  les semaines ISO réelles, donc connues à la date de la prévision). Les semaines manquantes de
  la fenêtre sont ignorées ; si les 4 manquent (début de série), la prévision est la moyenne
  globale du département sur le jeu d'entraînement.
- Modèle linéaire généralisé : statsmodels GLM, famille de Poisson, lien logarithmique, sur
  pm25_mean, no2_mean, o3_mean, temperature_mean, humidity_mean, sin/cos(2 pi semaine / 52) et un
  effet fixe par département (indicatrices, Paris en référence), avec une dispersion estimée par le khi-deux de Pearson (quasi-Poisson) : le taux n'est pas un
  comptage, seule la moyenne log-linéaire et la variance proportionnelle sont supposées.
- Métriques sur le jeu de test (lignes où le taux et toutes les variables sont renseignés, les
  mêmes pour les deux modèles) : MAE, RMSE, R2 et MAPE (en %).

Usage (à la racine du projet) :
    python src/models/baselines.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/baselines.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

CIBLE = "taux_asthme"
RETARDS = [f"taux_asthme_lag{k}" for k in range(1, 5)]
VARIABLES_GLM = ["pm25_mean", "no2_mean", "o3_mean", "temperature_mean", "humidity_mean"]
# Effet fixe par département (Paris en référence) : sans lui, le GLM prédit le même taux pour
# les 8 départements, dont les niveaux diffèrent fortement (révision du ticket du 12/12/2026).
DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
DEPARTEMENT_REFERENCE = "75"
SEMAINES_PAR_AN = 52  # période des termes saisonniers fixée par le ticket
JEUX_RELATIFS = Path("models")  # sous le dossier parent de data/clean
JOURNAL_NOM = "baselines.log"


class ErreurReference(Exception):
    """Entrée absente ou incomplète."""


def verifier_colonnes(table: pd.DataFrame, nom: str) -> None:
    attendues = {"departement", "semaine", CIBLE, *RETARDS, *VARIABLES_GLM}
    manquantes = sorted(attendues - set(table.columns))
    if manquantes:
        raise ErreurReference(f"colonnes absentes de {nom} : {manquantes}")


def ajuster_naive(train: pd.DataFrame) -> dict[str, dict[str, float]]:
    """Par département : moyenne globale du taux (repli de début de série) et dernière moyenne
    mobile sur 4 semaines du jeu d'entraînement."""
    modele = {}
    for dep, groupe in train.sort_values("semaine").groupby("departement"):
        taux = groupe[CIBLE].dropna()
        modele[str(dep)] = {
            "moyenne_globale": float(taux.mean()),
            "derniere_moyenne_mobile": float(taux.tail(4).mean()),
        }
    return modele


def predire_naive(modele: dict[str, dict[str, float]], table: pd.DataFrame) -> pd.Series:
    """Moyenne des taux des semaines t-4 à t-1 ; moyenne globale du département si elles
    manquent toutes."""
    fenetre = table[RETARDS].mean(axis=1, skipna=True)
    repli = (
        table["departement"]
        .astype(str)
        .map({dep: valeurs["moyenne_globale"] for dep, valeurs in modele.items()})
    )
    return fenetre.fillna(repli).rename("prediction_naive")


def matrice_glm(table: pd.DataFrame) -> pd.DataFrame:
    """Variables du modèle linéaire généralisé, avec constante et termes saisonniers."""
    semaine = table["semaine"].str[6:].astype(int)
    x = table[VARIABLES_GLM].copy()
    x["saison_sin"] = np.sin(2 * np.pi * semaine / SEMAINES_PAR_AN)
    x["saison_cos"] = np.cos(2 * np.pi * semaine / SEMAINES_PAR_AN)
    for dep in DEPARTEMENTS:
        if dep != DEPARTEMENT_REFERENCE:
            x[f"dep_{dep}"] = (table["departement"].astype(str) == dep).astype(float)
    return sm.add_constant(x, has_constant="add")


def ajuster_glm(train: pd.DataFrame):
    """GLM de Poisson à lien logarithmique, dispersion estimée (quasi-Poisson)."""
    x = matrice_glm(train)
    garder = x.notna().all(axis=1) & train[CIBLE].notna()
    modele = sm.GLM(
        train.loc[garder, CIBLE],
        x.loc[garder],
        family=sm.families.Poisson(link=sm.families.links.Log()),
    )
    return modele.fit(scale="X2")


def metriques(observe: pd.Series, predit: pd.Series) -> dict[str, float]:
    """MAE, RMSE, R2 et MAPE (en %)."""
    y, p = np.asarray(observe, dtype=float), np.asarray(predit, dtype=float)
    erreur = y - p
    return {
        "MAE": float(np.mean(np.abs(erreur))),
        "RMSE": float(np.sqrt(np.mean(erreur**2))),
        "R2": float(1 - np.sum(erreur**2) / np.sum((y - y.mean()) ** 2)),
        "MAPE": float(100 * np.mean(np.abs(erreur / y))),
    }


def evaluer(train: pd.DataFrame, test: pd.DataFrame):
    """Ajuste les deux références et renvoie (naive, glm, tableau des métriques, nb lignes)."""
    verifier_colonnes(train, "train.csv")
    verifier_colonnes(test, "test.csv")
    naive = ajuster_naive(train)
    glm = ajuster_glm(train)
    x_test = matrice_glm(test)
    evaluables = test[CIBLE].notna() & x_test.notna().all(axis=1) & (test[CIBLE] > 0)
    observe = test.loc[evaluables, CIBLE]
    predictions = {
        "naive_4_semaines": predire_naive(naive, test.loc[evaluables]),
        "glm_quasi_poisson": glm.predict(x_test.loc[evaluables]),
    }
    tableau = pd.DataFrame(
        [{"baseline": nom, **metriques(observe, p)} for nom, p in predictions.items()],
        columns=["baseline", "MAE", "RMSE", "R2", "MAPE"],
    )
    return naive, glm, tableau, int(evaluables.sum())


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    jeux = racine / Path(chemins["data_clean"]).parent / JEUX_RELATIFS
    sortie = racine / chemins["models"]
    journal("INFO", "début des modèles de référence", jeux=str(jeux))
    tables = {}
    for nom in ("train", "test"):
        chemin = jeux / f"{nom}.csv"
        if not chemin.is_file():
            journal(
                "ERROR",
                "fichier introuvable : lancer src/models/split_data.py",
                fichier=str(chemin),
            )
            print(f"Fichier introuvable : {chemin}", file=sys.stderr)
            return 1
        tables[nom] = pd.read_csv(chemin, dtype={"departement": str, "semaine": str})
    journal.nb_lignes_downloaded = len(tables["train"]) + len(tables["test"])
    try:
        naive, glm, tableau, n_test = evaluer(tables["train"], tables["test"])
    except ErreurReference as exc:
        journal("ERROR", "modèles de référence impossibles", erreur=str(exc))
        print(f"Modèles de référence impossibles : {exc}", file=sys.stderr)
        return 1
    ecrire(sortie / "baseline_naive.pkl", pickle.dumps(naive))
    ecrire(sortie / "baseline_glm.pkl", pickle.dumps(glm))
    ecrire(
        sortie / "baseline_metrics.csv",
        tableau.to_csv(index=False, lineterminator="\n", float_format="%.6f").encode("utf-8"),
    )
    journal(
        "INFO",
        "modèles de référence évalués",
        lignes_test_evaluees=n_test,
        glm_converge=bool(glm.converged),
        glm_dispersion=round(float(glm.scale), 4),
        glm_coefficients={k: round(float(v), 6) for k, v in glm.params.items()},
        metriques=tableau.round(4).to_dict(orient="records"),
    )
    for _, ligne in tableau.iterrows():
        print(
            f"{ligne['baseline']} : MAE {ligne['MAE']:.1f}, RMSE {ligne['RMSE']:.1f}, "
            f"R2 {ligne['R2']:.3f}, MAPE {ligne['MAPE']:.1f} % ({n_test} semaines de test)"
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
