"""Optimisation des hyperparamètres de XGBoost par validation croisée temporelle (PULMO-038).

Entrées : data/models/train.csv et data/models/test.csv (PULMO-035). Sorties :
models/xgboost_best_params.json, models/xgboost_optimized_v1.pkl,
models/xgboost_optimized_metadata.json, journaux logs/optimize_cv_folds.log (découpages) et
logs/optimize_xgboost.log.

Le jeu d'entraînement empile 8 départements. TimeSeriesSplit(n_splits=5) est donc appliqué à
la liste triée des semaines distinctes, puis chaque découpage est converti en indices de lignes
(toutes les lignes des semaines concernées) : une semaine n'est jamais des deux côtés d'une
coupure. Chaque découpage est contrôlé (entraînement strictement antérieur à la validation,
aucune semaine commune, 8 départements en validation), puis le jeu de test est vérifié
postérieur à tout l'entraînement. La recherche exhaustive GridSearchCV porte sur 243
combinaisons (option --aleatoire : RandomizedSearchCV, 50 tirages), avec le score
neg_mean_absolute_error sur la cible log(taux + 1). Le modèle retenu est évalué sur le jeu de
test, sur l'échelle du taux, et comparé au XGBoost de PULMO-037 réentraîné à l'identique :
SUCCESS si le gain de MAE atteint 5 %, WARNING sinon, le modèle optimisé étant conservé.

Usage (à la racine du projet) :
    python src/models/optimize_xgboost.py --config config/config.yaml [--aleatoire]
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, TimeSeriesSplit

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/optimize_xgboost.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.models import baselines as bl
from src.models import train_xgboost as tx
from src.models.split_data import lundi
from src.utils.journal import Journal

GRILLE = {
    "n_estimators": [50, 100, 200],
    "max_depth": [4, 6, 8],
    "learning_rate": [0.01, 0.05, 0.1],
    "subsample": [0.7, 0.8, 1.0],
    "colsample_bytree": [0.7, 0.8, 1.0],
}
FIXES = {"random_state": 42, "objective": "reg:squarederror", "n_jobs": 1}
N_DECOUPAGES = 5
N_TIRAGES = 50
SEUIL_GAIN = 5.0
JOURNAL_NOM = "optimize_xgboost.log"
JOURNAL_DECOUPAGES = "optimize_cv_folds.log"


class ErreurFuite(AssertionError):
    """Fuite temporelle détectée dans un découpage ou entre entraînement et test."""


def decoupages_par_semaine(
    table: pd.DataFrame, n_decoupages: int = N_DECOUPAGES
) -> list[tuple[np.ndarray, np.ndarray]]:
    """TimeSeriesSplit sur les semaines distinctes triées par date, converti en indices de
    lignes (positions dans `table`)."""
    lundis = table["semaine"].map(lundi)
    semaines = np.array(sorted(lundis.unique()))
    decoupages = []
    for i_train, i_valid in TimeSeriesSplit(n_splits=n_decoupages).split(semaines):
        lignes_train = np.flatnonzero(lundis.isin(semaines[i_train]).to_numpy())
        lignes_valid = np.flatnonzero(lundis.isin(semaines[i_valid]).to_numpy())
        decoupages.append((lignes_train, lignes_valid))
    return decoupages


def verifier_decoupage(table: pd.DataFrame, train_idx, valid_idx, departements: list[str]) -> dict:
    """Lève ErreurFuite si l'entraînement n'est pas strictement antérieur à la validation, si une
    semaine est des deux côtés ou s'il manque un département en validation."""
    a, b = table.iloc[train_idx], table.iloc[valid_idx]
    semaines_a, semaines_b = set(a["semaine"]), set(b["semaine"])
    lundis_a, lundis_b = a["semaine"].map(lundi), b["semaine"].map(lundi)
    if not lundis_a.max() < lundis_b.min():
        raise ErreurFuite(
            f"entraînement jusqu'au {lundis_a.max()}, validation dès le {lundis_b.min()}"
        )
    communes = semaines_a & semaines_b
    if communes:
        raise ErreurFuite(f"semaines des deux côtés : {sorted(communes)[:5]}")
    absents = sorted(set(departements) - set(b["departement"].astype(str)))
    if absents:
        raise ErreurFuite(f"départements absents de la validation : {absents}")
    return {
        "train_debut": str(lundis_a.min()),
        "train_fin": str(lundis_a.max()),
        "validation_debut": str(lundis_b.min()),
        "validation_fin": str(lundis_b.max()),
        "semaines_train": len(semaines_a),
        "semaines_validation": len(semaines_b),
        "lignes_train": len(a),
        "lignes_validation": len(b),
    }


def verifier_test_posterieur(train: pd.DataFrame, test: pd.DataFrame) -> None:
    if not train["semaine"].map(lundi).max() < test["semaine"].map(lundi).min():
        raise ErreurFuite("le jeu de test n'est pas entièrement postérieur à l'entraînement")


def rechercher(x, y, decoupages, grille: dict, aleatoire: bool):
    estimateur = xgboost.XGBRegressor(**FIXES)
    commun = {"scoring": "neg_mean_absolute_error", "cv": decoupages, "refit": True, "n_jobs": -1}
    if aleatoire:
        recherche = RandomizedSearchCV(
            estimateur, grille, n_iter=N_TIRAGES, random_state=42, **commun
        )
    else:
        recherche = GridSearchCV(estimateur, grille, **commun)
    return recherche.fit(x, y)


def gain_pct(mae_reference: float, mae_optimise: float) -> float:
    return 100 * (mae_reference - mae_optimise) / mae_reference


def optimiser(
    train: pd.DataFrame,
    test: pd.DataFrame,
    grille: dict = GRILLE,
    aleatoire: bool = False,
    journal_decoupages=None,
):
    """Recherche, contrôles de fuite, évaluation sur le test et comparaison à PULMO-037."""
    bl.verifier_colonnes(train, "train.csv")
    bl.verifier_colonnes(test, "test.csv")
    verifier_test_posterieur(train, test)
    train = train[train[tx.CIBLE].notna()].reset_index(drop=True)
    variables = tx.liste_variables(list(train.columns))
    tx.verifier_sans_fuite(variables)
    x, y = tx.matrice(train, variables), tx.cible_log(train[tx.CIBLE])
    decoupages = decoupages_par_semaine(train)
    departements = sorted(train["departement"].astype(str).unique())
    bornes = []
    for numero, (a, b) in enumerate(decoupages, start=1):
        borne = verifier_decoupage(train, a, b, departements)
        bornes.append(borne)
        if journal_decoupages is not None:
            journal_decoupages("INFO", "découpage de validation croisée", decoupage=numero, **borne)
    recherche = rechercher(x, y, decoupages, grille, aleatoire)
    lignes = (
        test[tx.CIBLE].notna() & bl.matrice_glm(test).notna().all(axis=1) & (test[tx.CIBLE] > 0)
    )
    evaluees = test[lignes]
    x_test = tx.matrice(evaluees, variables)
    mae_optimise = bl.metriques(
        evaluees[tx.CIBLE], tx.inverse(recherche.best_estimator_.predict(x_test))
    )
    reference = tx.entrainer(train, variables)
    mae_037 = bl.metriques(evaluees[tx.CIBLE], tx.inverse(reference.predict(x_test)))["MAE"]
    return recherche, variables, bornes, mae_optimise, mae_037, int(lignes.sum())


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(
    config: dict, racine: Path = RACINE, grille: dict = GRILLE, aleatoire: bool = False
) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    journal_decoupages = Journal(racine / chemins["logs"] / JOURNAL_DECOUPAGES)
    jeux = racine / Path(chemins["data_clean"]).parent / bl.JEUX_RELATIFS
    sortie = racine / chemins["models"]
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
    combinaisons = int(np.prod([len(v) for v in grille.values()]))
    journal("INFO", "début de la recherche", combinaisons=combinaisons, aleatoire=aleatoire)
    try:
        recherche, variables, bornes, test_opt, mae_037, n_test = optimiser(
            tables["train"], tables["test"], grille, aleatoire, journal_decoupages
        )
    except ErreurFuite as exc:
        journal("ERROR", "fuite temporelle détectée", erreur=str(exc))
        print(f"Fuite temporelle détectée : {exc}", file=sys.stderr)
        return 1
    except (tx.ErreurXgboost, bl.ErreurReference) as exc:
        journal("ERROR", "optimisation impossible", erreur=str(exc))
        print(f"Optimisation impossible : {exc}", file=sys.stderr)
        return 1
    gain = gain_pct(mae_037, test_opt["MAE"])
    statut = "SUCCESS" if gain >= SEUIL_GAIN else "WARNING"
    meilleurs = {
        k: (v.item() if hasattr(v, "item") else v) for k, v in recherche.best_params_.items()
    }
    metadonnees = {
        "modele": "xgboost.XGBRegressor",
        "recherche": "RandomizedSearchCV (50 tirages)"
        if aleatoire
        else f"GridSearchCV ({combinaisons} combinaisons)",
        "decoupages": "TimeSeriesSplit(n_splits=5) sur les semaines distinctes",
        "bornes_decoupages": bornes,
        "meilleurs_parametres": meilleurs,
        "parametres_fixes": FIXES,
        "features": variables,
        "transformation_cible": "y = log(taux_asthme + 1) ; prédiction = exp(y) - 1",
        "mae_validation_croisee_log": float(-recherche.best_score_),
        "mae_test": float(test_opt["MAE"]),
        "rmse_test": float(test_opt["RMSE"]),
        "r2_test": float(test_opt["R2"]),
        "mape_test": float(test_opt["MAPE"]),
        "mae_test_pulmo_037": float(mae_037),
        "lignes_test_evaluees": n_test,
        "improvement_pct": float(gain),
        "statut": statut,
    }
    ecrire(sortie / "xgboost_best_params.json", json.dumps(meilleurs, indent=2).encode("utf-8"))
    ecrire(sortie / "xgboost_optimized_v1.pkl", pickle.dumps(recherche.best_estimator_))
    ecrire(
        sortie / "xgboost_optimized_metadata.json",
        json.dumps(metadonnees, ensure_ascii=False, indent=2).encode("utf-8"),
    )
    niveau = "INFO" if statut == "SUCCESS" else "WARNING"
    journal(
        niveau,
        f"optimisation terminée : {statut}",
        **{k: v for k, v in metadonnees.items() if k != "features"},
    )
    print(
        f"Meilleurs paramètres : {meilleurs} ; MAE de validation croisée (log) {-recherche.best_score_:.4f} ; "
        f"MAE de test {test_opt['MAE']:.1f} contre {mae_037:.1f} (PULMO-037) : gain {gain:.1f} % -> {statut}"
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
        "--aleatoire", action="store_true", help="RandomizedSearchCV avec 50 tirages"
    )
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration invalide : {exc}", file=sys.stderr)
        return 2
    return executer(config, aleatoire=args.aleatoire)


if __name__ == "__main__":
    sys.exit(main())
