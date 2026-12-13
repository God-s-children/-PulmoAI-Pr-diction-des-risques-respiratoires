"""Régression par quantiles avec XGBoost : quantiles 5, 50 et 95 % (PULMO-043).

Trois XGBRegressor(objective="reg:quantileerror", quantile_alpha=q) sont entraînés avec les
meilleurs hyperparamètres de PULMO-038 (models/xgboost_best_params.json) sur la même cible que les
autres modèles, log(taux + 1). Un quantile se conserve par une transformation croissante : le
quantile q de log(taux + 1), ramené par exp(.) - 1, est le quantile q du taux. Les prédictions
sont donc ramenées sur l'échelle du taux avant le calcul des métriques.

Entrées : data/models/train.csv et test.csv (PULMO-035), models/xgboost_best_params.json (PULMO-038).
Sorties :
- models/xgboost_q05_v1.pkl, models/xgboost_q50_v1.pkl, models/xgboost_q95_v1.pkl ;
- models/xgboost_quantiles_metrics.csv : une ligne par quantile (quantile, MAE_test, coverage_pct,
  pinball_loss, prediction_moyenne) ; coverage_pct est la part des observations du test
  inférieures ou égales à la prédiction du quantile, en % ;
- models/xgboost_quantiles_predictions_test.csv : observations et trois prédictions par ligne ;
- logs/xgboost_quantiles_coverage.log : couverture de l'intervalle [q05, q95], SUCCESS si elle est
  entre 88 et 92 %, WARNING sinon, avec la largeur de l'intervalle, les croisements de quantiles
  et la couverture par département.

Usage (à la racine du projet) :
    python src/models/train_xgboost_quantiles.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/train_xgboost_quantiles.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.models import baselines as bl
from src.models import optimize_xgboost as ox
from src.models import train_xgboost as tx
from src.utils.journal import Journal

QUANTILES = {"q05": 0.05, "q50": 0.50, "q95": 0.95}
OBJECTIF_COUVERTURE = (88.0, 92.0)
TOLERANCE_COUVERTURE = (85.0, 95.0)
JOURNAL_NOM = "xgboost_quantiles.log"
JOURNAL_COUVERTURE = "xgboost_quantiles_coverage.log"


class ErreurQuantiles(Exception):
    """Paramètres de PULMO-038 absents ou invalides."""


def parametres_quantile(meilleurs: dict, alpha: float) -> dict:
    """Meilleurs hyperparamètres de PULMO-038, objectif remplacé par la perte quantile."""
    inconnus = set(meilleurs) - set(ox.GRILLE)
    if inconnus:
        raise ErreurQuantiles(f"hyperparamètres inattendus : {sorted(inconnus)}")
    return {
        **ox.FIXES,
        **meilleurs,
        "objective": "reg:quantileerror",
        "quantile_alpha": alpha,
    }


def entrainer(train: pd.DataFrame, variables: list[str], meilleurs: dict) -> dict:
    garder = train[tx.CIBLE].notna()
    x, y = tx.matrice(train[garder], variables), tx.cible_log(train.loc[garder, tx.CIBLE])
    modeles = {}
    for nom, alpha in QUANTILES.items():
        modele = xgboost.XGBRegressor(**parametres_quantile(meilleurs, alpha))
        modele.fit(x, y)
        modeles[nom] = modele
    return modeles


def lignes_evaluees(test: pd.DataFrame) -> pd.Series:
    """Mêmes lignes que les évaluations de PULMO-036 à 039."""
    return test[tx.CIBLE].notna() & bl.matrice_glm(test).notna().all(axis=1) & (test[tx.CIBLE] > 0)


def ordonner_quantiles(q05, q50, q95):
    """Ordonne chaque ligne pour garantir Q05 <= Q50 <= Q95, même si les modèles se croisent."""
    pile = np.sort(
        np.vstack(
            [
                np.asarray(q05, dtype=float),
                np.asarray(q50, dtype=float),
                np.asarray(q95, dtype=float),
            ]
        ),
        axis=0,
    )
    return pile[0], pile[1], pile[2]


def predire(modeles: dict, test: pd.DataFrame, variables: list[str]) -> pd.DataFrame:
    evaluees = test[lignes_evaluees(test)].reset_index(drop=True)
    x = tx.matrice(evaluees, variables)
    sortie = evaluees[["departement", "semaine", tx.CIBLE]].rename(columns={tx.CIBLE: "y_test"})
    for nom, modele in modeles.items():
        sortie[f"y_pred_{nom}"] = tx.inverse(modele.predict(x)).astype(float)
    return sortie


def couverture(y_test, y_pred_q05, y_pred_q95) -> float:
    """Part (en %) des observations comprises entre les prédictions des quantiles 5 et 95."""
    y = np.asarray(y_test, dtype=float)
    return float(np.mean((y >= np.asarray(y_pred_q05)) & (y <= np.asarray(y_pred_q95))) * 100)


def perte_pinball(y, prediction, alpha: float) -> float:
    ecart = np.asarray(y, dtype=float) - np.asarray(prediction, dtype=float)
    return float(np.mean(np.maximum(alpha * ecart, (alpha - 1) * ecart)))


def metriques(predictions: pd.DataFrame) -> pd.DataFrame:
    y = predictions["y_test"].to_numpy()
    lignes = []
    for nom, alpha in QUANTILES.items():
        p = predictions[f"y_pred_{nom}"].to_numpy()
        lignes.append(
            {
                "quantile": alpha,
                "MAE_test": float(np.mean(np.abs(y - p))),
                "coverage_pct": float(np.mean(y <= p) * 100),
                "pinball_loss": perte_pinball(y, p, alpha),
                "prediction_moyenne": float(p.mean()),
            }
        )
    return pd.DataFrame(lignes)


def statut(couverture_pct: float) -> str:
    bas, haut = OBJECTIF_COUVERTURE
    return "SUCCESS" if bas <= couverture_pct <= haut else "WARNING"


def resume_intervalle(predictions: pd.DataFrame) -> dict:
    p = predictions
    largeur = p["y_pred_q95"] - p["y_pred_q05"]
    croisements = (p["y_pred_q05"] > p["y_pred_q50"]) | (p["y_pred_q50"] > p["y_pred_q95"])
    au_dessus = float((p["y_test"] > p["y_pred_q95"]).mean() * 100)
    en_dessous = float((p["y_test"] < p["y_pred_q05"]).mean() * 100)
    par_departement = {
        dep: round(couverture(g["y_test"], g["y_pred_q05"], g["y_pred_q95"]), 1)
        for dep, g in p.groupby("departement")
    }
    return {
        "largeur_mediane": float(largeur.median()),
        "largeur_relative_mediane_pct": float((largeur / p["y_pred_q50"]).median() * 100),
        "croisements_pct": float(croisements.mean() * 100),
        "au_dessus_q95_pct": au_dessus,
        "en_dessous_q05_pct": en_dessous,
        "couverture_par_departement": par_departement,
    }


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def csv(table: pd.DataFrame) -> bytes:
    return table.to_csv(index=False, lineterminator="\n").encode("utf-8")


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    modeles_dir = racine / chemins["models"]
    jeux = racine / Path(chemins["data_clean"]).parent / bl.JEUX_RELATIFS
    requis = [modeles_dir / "xgboost_best_params.json", jeux / "train.csv", jeux / "test.csv"]
    absents = [str(c) for c in requis if not c.is_file()]
    if absents:
        journal(
            "ERROR",
            "fichiers introuvables : lancer split_data.py et optimize_xgboost.py",
            fichiers=absents,
        )
        print(f"Fichiers introuvables : {absents}", file=sys.stderr)
        return 1
    meilleurs = json.loads(requis[0].read_text(encoding="utf-8"))
    train, test = (pd.read_csv(c, dtype={"departement": str, "semaine": str}) for c in requis[1:])
    debut = time.perf_counter()
    try:
        bl.verifier_colonnes(train, "train.csv")
        bl.verifier_colonnes(test, "test.csv")
        ox.verifier_test_posterieur(train, test)
        variables = tx.liste_variables(list(train.columns))
        tx.verifier_sans_fuite(variables)
        modeles = entrainer(train, variables, meilleurs)
        predictions = predire(modeles, test, variables)
    except (ErreurQuantiles, tx.ErreurXgboost, bl.ErreurReference, ox.ErreurFuite) as exc:
        journal("ERROR", "régression par quantiles impossible", erreur=str(exc))
        print(f"Régression par quantiles impossible : {exc}", file=sys.stderr)
        return 1
    duree = time.perf_counter() - debut
    tableau = metriques(predictions)
    couv = couverture(predictions["y_test"], predictions["y_pred_q05"], predictions["y_pred_q95"])
    etat = statut(couv)
    resume = resume_intervalle(predictions)
    for nom, modele in modeles.items():
        ecrire(modeles_dir / f"xgboost_{nom}_v1.pkl", pickle.dumps(modele))
    ecrire(modeles_dir / "xgboost_quantiles_metrics.csv", csv(tableau))
    ecrire(modeles_dir / "xgboost_quantiles_predictions_test.csv", csv(predictions))
    Journal(racine / chemins["logs"] / JOURNAL_COUVERTURE)(
        etat,
        "couverture de l'intervalle de prédiction à 90 % [q05, q95] sur le jeu de test",
        couverture_pct=round(couv, 2),
        objectif_pct=list(OBJECTIF_COUVERTURE),
        tolerance_pct=list(TOLERANCE_COUVERTURE),
        dans_la_tolerance=TOLERANCE_COUVERTURE[0] <= couv <= TOLERANCE_COUVERTURE[1],
        lignes_test=len(predictions),
        **{k: (round(v, 2) if isinstance(v, float) else v) for k, v in resume.items()},
    )
    journal(
        "INFO",
        "modèles de quantiles entraînés",
        parametres=meilleurs,
        variables=len(variables),
        couverture_pct=round(couv, 2),
        statut=etat,
        duree_secondes=round(duree, 1),
    )
    print(tableau.round(2).to_string(index=False))
    print(
        f"Couverture de l'intervalle [q05, q95] : {couv:.1f} % sur {len(predictions)} lignes "
        f"(objectif 88 à 92 %) : {etat} ; au-dessus de q95 {resume['au_dessus_q95_pct']:.1f} %, "
        f"en dessous de q05 {resume['en_dessous_q05_pct']:.1f} % ; largeur médiane "
        f"{resume['largeur_mediane']:.0f} ; croisements {resume['croisements_pct']:.1f} % ; "
        f"{duree:.1f} s"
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
