"""XGBoost de prévision à une semaine et comparaison aux modèles de référence (PULMO-037).

Entrées : data/models/train.csv et data/models/test.csv (PULMO-035). Sorties :
models/xgboost_baseline_v1.pkl, models/xgboost_baseline_metadata.json,
models/xgboost_baseline_metrics.csv et le compte rendu logs/xgboost_vs_baselines.md.
Définition de la tâche : docs/ml_tache_prevision.md.

Le modèle prédit log(taux_asthme + 1) de la semaine t d'un département à partir des taux
observés jusqu'à t-1, des expositions jusqu'à t, des infections respiratoires et du calendrier.
Les métriques sont calculées sur l'échelle du taux (exp(y) - 1), sur les mêmes lignes de test
que la prévision naïve et le GLM quasi-Poisson de PULMO-036, réajustés ici à l'identique.
Règle de décision : XGBoost n'est retenu que si sa MAE est inférieure d'au moins 10 % à la
meilleure MAE des références (SUCCESS), sinon la meilleure référence est conservée (FAILURE).

Usage (à la racine du projet) :
    python src/models/train_xgboost.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import json
import pickle
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/train_xgboost.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

CIBLE = "taux_asthme"
HYPERPARAMETRES = {
    "n_estimators": 100,
    "max_depth": 6,
    "learning_rate": 0.1,
    "random_state": 42,
    "objective": "reg:squarederror",
}
DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
# Variables retenues : retards (lagK, K >= 0 ; K >= 1 pour le taux), moyennes mobiles arrière,
# variables cycliques et de calendrier. Aucune ne dépend d'une semaine postérieure à t.
MOTIF_RETARD = re.compile(r"^(pm25|no2|o3|temperature|humidity|ira|pollen)_lag\d$")
MOTIF_RETARD_CIBLE = re.compile(r"^taux_asthme_lag[1-9]$")
MOTIF_MOYENNE_MOBILE = re.compile(r"^(pm25|no2|o3)_ma\d$")
CALENDRIER = ["week_of_year_sin", "week_of_year_cos", "vacances", "ferie", "periode_covid"]
SEUIL_AMELIORATION = 10.0
JOURNAL_NOM = "xgboost.log"
COMPTE_RENDU_NOM = "xgboost_vs_baselines.md"


class ErreurXgboost(Exception):
    """Entrée absente ou variables incohérentes."""


def liste_variables(colonnes: list[str]) -> list[str]:
    """Liste ordonnée des variables d'entrée, dans l'ordre des colonnes du fichier."""
    retenues = [
        c
        for c in colonnes
        if MOTIF_RETARD_CIBLE.match(c) or MOTIF_RETARD.match(c) or MOTIF_MOYENNE_MOBILE.match(c)
    ]
    retenues += [c for c in CALENDRIER if c in colonnes]
    return retenues + [f"dep_{d}" for d in DEPARTEMENTS]


def verifier_sans_fuite(variables: list[str]) -> None:
    """Ni la cible de la semaine t, ni un retard nul du taux, ni une variable « future »."""
    interdites = [
        v
        for v in variables
        if v == CIBLE
        or v == "taux_asthme_lag0"
        or (v.startswith(CIBLE) and not MOTIF_RETARD_CIBLE.match(v))
        or re.search(r"(lead|futur|_t\+|next)", v)
    ]
    if interdites:
        raise ErreurXgboost(f"variables interdites (cible ou futur) : {interdites}")
    if not any(MOTIF_RETARD_CIBLE.match(v) for v in variables):
        raise ErreurXgboost("aucun retard autorégressif du taux parmi les variables")


def matrice(table: pd.DataFrame, variables: list[str]) -> pd.DataFrame:
    """Matrice d'entrée : colonnes du fichier et indicatrices de département, en float."""
    x = table.copy()
    for d in DEPARTEMENTS:
        x[f"dep_{d}"] = (x["departement"].astype(str) == d).astype(float)
    manquantes = [v for v in variables if v not in x.columns]
    if manquantes:
        raise ErreurXgboost(f"colonnes absentes : {manquantes}")
    return x[variables].astype(float)


def cible_log(taux: pd.Series) -> pd.Series:
    return np.log(taux + 1)


def inverse(y_log: np.ndarray) -> np.ndarray:
    return np.exp(y_log) - 1


# Au-delà, le taux pour 100 000 n'est plus plausible : on avertit, sans écrêter.
SEUIL_TAUX_EXTREME = 10_000
PLAGES_AVERTISSEMENT = {
    "pm25_mean": (0.0, 500.0),
    "no2_mean": (0.0, 400.0),
    "o3_mean": (0.0, 500.0),
    "temperature_mean": (-40.0, 50.0),
}


def inverse_borne(y_log: np.ndarray) -> np.ndarray:
    """Taux pour 100 000. Une valeur négative après exp(y) - 1 est ramenée à 0."""
    return np.maximum(inverse(np.asarray(y_log, dtype=float)), 0.0)


def signaler_taux_extremes(taux, journal) -> int:
    """Avertit si un taux dépasse 10 000 pour 100 000. Le nombre de cas est renvoyé."""
    nombre = int(np.sum(np.asarray(taux, dtype=float) > SEUIL_TAUX_EXTREME))
    if nombre:
        journal("WARNING", "prédiction supérieure à 10000 pour 100 000", nombre=nombre)
    return nombre


def signaler_hors_plage(table: pd.DataFrame, journal) -> list[str]:
    """Avertit si une variable connue sort de sa plage. La valeur est transmise telle quelle."""
    alertes = []
    for colonne, (bas, haut) in PLAGES_AVERTISSEMENT.items():
        if colonne not in table.columns:
            continue
        serie = table[colonne].dropna()
        nombre = int(((serie < bas) | (serie > haut)).sum())
        if nombre:
            alertes.append(colonne)
            journal("WARNING", "variable hors plage", variable=colonne, nombre=nombre)
    return alertes


def verifier_ordre_colonnes(colonnes: list[str], variables: list[str]) -> None:
    """Lève une exception si une variable manque ou si l'ordre n'est pas celui du modèle."""
    manquantes = [v for v in variables if v not in colonnes]
    if manquantes:
        raise ErreurXgboost(f"colonnes absentes : {manquantes}")
    presentes = [c for c in colonnes if c in set(variables)]
    if presentes != list(variables):
        raise ErreurXgboost("colonnes dans le désordre")


def entrainer(train: pd.DataFrame, variables: list[str]) -> xgboost.XGBRegressor:
    garder = train[CIBLE].notna()
    modele = xgboost.XGBRegressor(**HYPERPARAMETRES)
    modele.fit(matrice(train[garder], variables), cible_log(train.loc[garder, CIBLE]))
    return modele


def amelioration(mae_xgboost: float, mae_references: dict[str, float]) -> float:
    """(plus petite MAE des références - MAE XGBoost) / plus petite MAE des références x 100."""
    meilleure = min(mae_references.values())
    return 100 * (meilleure - mae_xgboost) / meilleure


def comparer(train: pd.DataFrame, test: pd.DataFrame):
    """Entraîne XGBoost et les références, puis compare sur les mêmes lignes de test."""
    from src.models import baselines as bl

    bl.verifier_colonnes(train, "train.csv")
    bl.verifier_colonnes(test, "test.csv")
    variables = liste_variables(list(train.columns))
    verifier_sans_fuite(variables)
    modele = entrainer(train, variables)
    naive = bl.ajuster_naive(train)
    glm = bl.ajuster_glm(train)
    x_glm = bl.matrice_glm(test)
    lignes = test[CIBLE].notna() & x_glm.notna().all(axis=1) & (test[CIBLE] > 0)
    evaluees = test[lignes]
    observe = evaluees[CIBLE]
    predictions = {
        "xgboost": inverse(modele.predict(matrice(evaluees, variables))),
        "naive_4_semaines": bl.predire_naive(naive, evaluees).to_numpy(),
        "glm_quasi_poisson": glm.predict(x_glm[lignes]).to_numpy(),
    }
    tableau = pd.DataFrame(
        [{"modele": nom, **bl.metriques(observe, p)} for nom, p in predictions.items()],
        columns=["modele", "MAE", "RMSE", "R2", "MAPE"],
    )
    mae = dict(zip(tableau["modele"], tableau["MAE"], strict=True))
    gain = amelioration(mae["xgboost"], {k: v for k, v in mae.items() if k != "xgboost"})
    return modele, variables, tableau, gain, int(lignes.sum())


def compte_rendu(tableau: pd.DataFrame, gain: float, n_test: int) -> str:
    """Compte rendu Markdown de la règle de décision, avec les causes possibles d'un échec."""
    succes = gain >= SEUIL_AMELIORATION
    references = tableau[tableau["modele"] != "xgboost"]
    meilleure = references.loc[references["MAE"].idxmin(), "modele"]
    lignes = [
        "# XGBoost contre les modèles de référence",
        "",
        f"Produit par `python src/models/train_xgboost.py` le {datetime.now(UTC):%d/%m/%Y} (ticket PULMO-037).",
        "",
        (
            f"**Résultat : {'SUCCESS' if succes else 'FAILURE'}** : amélioration de la MAE de "
            f"{gain:.1f} % par rapport à la meilleure référence ({meilleure}) ; seuil : "
            f"{SEUIL_AMELIORATION:.0f} %."
        ),
        "",
        f"Métriques sur {n_test} semaines-départements de test, échelle du taux pour 100 000 passages :",
        "",
        "| Modèle | MAE | RMSE | R² | MAPE (%) |",
        "|---|---|---|---|---|",
        *[
            f"| {r.modele} | {r.MAE:.1f} | {r.RMSE:.1f} | {r.R2:.3f} | {r.MAPE:.1f} |"
            for r in tableau.itertuples()
        ],
        "",
    ]
    if succes:
        lignes += [
            "XGBoost est retenu comme modèle de prévision de départ (avant réglage, PULMO-038).",
            "",
        ]
    else:
        lignes += [
            f"La meilleure référence ({meilleure}) est conservée. Causes possibles :",
            "",
            (
                "- **Surapprentissage** : 100 arbres de profondeur 6 pour environ 1 600 lignes ; "
                "les hyperparamètres de départ ne sont pas réglés (PULMO-038)."
            ),
            (
                "- **Données insuffisantes** : 4 années d'entraînement, soit 4 cycles saisonniers, et "
                "une période de test (2025-2026) dont le taux moyen est plus bas (PULMO-035), ce "
                "que des arbres ne savent pas extrapoler."
            ),
            (
                "- **Variables peu pertinentes** : au pas hebdomadaire, l'essentiel du signal est "
                "dans les retards du taux, déjà exploités par la référence naïve ; les expositions "
                "apportent peu (PULMO-031)."
            ),
            "",
        ]
    return "\n".join(lignes)


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE) -> int:
    from src.models import baselines as bl

    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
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
    journal.nb_lignes_downloaded = len(tables["train"]) + len(tables["test"])
    try:
        modele, variables, tableau, gain, n_test = comparer(tables["train"], tables["test"])
    except (ErreurXgboost, bl.ErreurReference) as exc:
        journal("ERROR", "entraînement impossible", erreur=str(exc))
        print(f"Entraînement impossible : {exc}", file=sys.stderr)
        return 1
    statut = "SUCCESS" if gain >= SEUIL_AMELIORATION else "FAILURE"
    xgb = tableau[tableau["modele"] == "xgboost"].iloc[0]
    metadonnees = {
        "modele": "xgboost.XGBRegressor",
        "version_xgboost": xgboost.__version__,
        "hyperparametres": HYPERPARAMETRES,
        "features": variables,
        "cible": CIBLE,
        "transformation_cible": "y = log(taux_asthme + 1) ; prédiction = exp(y) - 1",
        "horizon_semaines": 1,
        "lignes_entrainement": int(tables["train"][CIBLE].notna().sum()),
        "lignes_test_evaluees": n_test,
        "MAE": float(xgb["MAE"]),
        "RMSE": float(xgb["RMSE"]),
        "R2": float(xgb["R2"]),
        "MAPE": float(xgb["MAPE"]),
        "metriques_references": tableau[tableau["modele"] != "xgboost"].to_dict(orient="records"),
        "improvement_pct": float(gain),
        "decision": statut,
    }
    ecrire(sortie / "xgboost_baseline_v1.pkl", pickle.dumps(modele))
    ecrire(
        sortie / "xgboost_baseline_metadata.json",
        json.dumps(metadonnees, ensure_ascii=False, indent=2).encode("utf-8"),
    )
    ecrire(
        sortie / "xgboost_baseline_metrics.csv",
        tableau.to_csv(index=False, lineterminator="\n", float_format="%.6f").encode("utf-8"),
    )
    ecrire(
        racine / chemins["logs"] / COMPTE_RENDU_NOM,
        compte_rendu(tableau, gain, n_test).encode("utf-8"),
    )
    journal(
        "INFO", "XGBoost comparé aux références", decision=statut, improvement_pct=round(gain, 2)
    )
    print(
        f"XGBoost : MAE {xgb['MAE']:.1f}, RMSE {xgb['RMSE']:.1f}, R2 {xgb['R2']:.3f}, "
        f"MAPE {xgb['MAPE']:.1f} % ; amélioration {gain:.1f} % -> {statut}"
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
