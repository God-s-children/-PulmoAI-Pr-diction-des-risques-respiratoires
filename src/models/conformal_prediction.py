"""Prédiction conforme avec MAPIE et comparaison à la régression par quantiles (PULMO-044).

Découpage temporel, sans recouvrement :
- modèle de base : XGBoost avec les meilleurs hyperparamètres de PULMO-038, entraîné sur les
  semaines 2021-W05 à 2023-W52 du fichier train.csv ;
- calibration : semaines 2024-W01 à 2024-W52 du même fichier, jamais vues par le modèle de base ;
- test : data/models/test.csv (2025-W01 à 2026-W49), comme les tickets précédents.

MAPIE >= 1.0 : SplitConformalRegressor(estimator=modele, confidence_level=0.9, prefit=True),
conformalize(X_calib, y_calib), puis predict_interval(X_test). Le score de conformité est l'erreur
absolue sur l'échelle log(taux + 1) : l'intervalle y est de largeur constante, et la transformation
inverse exp(.) - 1, croissante, conserve la couverture et donne sur le taux un intervalle
proportionnel au niveau prédit.

Une série temporelle n'est pas échangeable : la garantie de couverture de la prédiction conforme
ne tient qu'approximativement sur le futur. La couverture est donc mesurée sur le test, au
global et par trimestre, et rapportée telle quelle.

Sorties :
- models/mapie_regressor_v1.pkl : le SplitConformalRegressor calibré (modèle de base inclus) ;
- models/mapie_metadata.json : version de MAPIE, périodes, demi-largeur en log, couvertures ;
- models/mapie_predictions_test.csv : semaine, departement, y_test, y_pred, lower, upper ;
- models/uncertainty_comparison.csv : quantile_regression et conformal_prediction (method,
  coverage_pct, interval_width_mean, et quelques colonnes complémentaires) ;
- models/uncertainty_coverage_by_quarter.csv : couverture et largeur par trimestre et par méthode ;
- journal logs/conformal_prediction.log (SUCCESS si la couverture est entre 88 et 92 %).

Usage (à la racine du projet) :
    python src/models/conformal_prediction.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from pathlib import Path

import mapie
import numpy as np
import pandas as pd
import xgboost
from mapie.regression import SplitConformalRegressor

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/conformal_prediction.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.models import baselines as bl
from src.models import optimize_xgboost as ox
from src.models import split_data as sd
from src.models import train_xgboost as tx
from src.models import train_xgboost_quantiles as tq
from src.utils.journal import Journal

NIVEAU_CONFIANCE = 0.9
FIN_BASE = "2023-W52"
DEBUT_CALIBRATION = "2024-W01"
FIN_CALIBRATION = "2024-W52"
JOURNAL_NOM = "conformal_prediction.log"
COLONNES_PREDICTIONS = ["semaine", "departement", "y_test", "y_pred", "lower", "upper"]


class ErreurConforme(Exception):
    """Données ou fichiers manquants, ou découpage temporel incorrect."""


def decouper(train: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lignes du modèle de base (jusqu'à FIN_BASE) et de calibration (année 2024)."""
    lignes = train[train[tx.CIBLE].notna()]
    base = lignes[lignes["semaine"] <= FIN_BASE].reset_index(drop=True)
    calibration = lignes[
        (lignes["semaine"] >= DEBUT_CALIBRATION) & (lignes["semaine"] <= FIN_CALIBRATION)
    ].reset_index(drop=True)
    if base.empty or calibration.empty:
        raise ErreurConforme(
            f"période vide : {len(base)} lignes d'entraînement, {len(calibration)} de calibration"
        )
    return base, calibration


def verifier_separation(base: pd.DataFrame, calibration: pd.DataFrame, test: pd.DataFrame) -> None:
    """Aucune semaine de calibration ou de test dans l'entraînement, et ordre chronologique."""
    semaines_base = set(base["semaine"])
    communes = semaines_base & (set(calibration["semaine"]) | set(test["semaine"]))
    if communes:
        raise ErreurConforme(f"semaines communes avec l'entraînement : {sorted(communes)[:5]}")
    if set(calibration["semaine"]) & set(test["semaine"]):
        raise ErreurConforme("semaines communes entre calibration et test")
    if not (max(semaines_base) < min(calibration["semaine"])):
        raise ErreurConforme("la calibration ne suit pas l'entraînement")
    if not (max(calibration["semaine"]) < min(test["semaine"])):
        raise ErreurConforme("le test ne suit pas la calibration")


def calibrer(base, calibration, variables: list[str], meilleurs: dict) -> SplitConformalRegressor:
    inconnus = set(meilleurs) - set(ox.GRILLE)
    if inconnus:
        raise ErreurConforme(f"hyperparamètres inattendus : {sorted(inconnus)}")
    modele = xgboost.XGBRegressor(**{**ox.FIXES, **meilleurs})
    modele.fit(tx.matrice(base, variables), tx.cible_log(base[tx.CIBLE]))
    conforme = SplitConformalRegressor(
        estimator=modele, confidence_level=NIVEAU_CONFIANCE, prefit=True
    )
    conforme.conformalize(tx.matrice(calibration, variables), tx.cible_log(calibration[tx.CIBLE]))
    return conforme


def predire(conforme: SplitConformalRegressor, test: pd.DataFrame, variables: list[str]):
    evaluees = test[tq.lignes_evaluees(test)].reset_index(drop=True)
    centre, intervalles = conforme.predict_interval(tx.matrice(evaluees, variables))
    bas_log, haut_log = intervalles[:, 0, 0], intervalles[:, 1, 0]
    predictions = pd.DataFrame(
        {
            "semaine": evaluees["semaine"],
            "departement": evaluees["departement"],
            "y_test": evaluees[tx.CIBLE].astype(float),
            "y_pred": tx.inverse(centre),
            "lower": tx.inverse(bas_log),
            "upper": tx.inverse(haut_log),
        }
    )
    demi_largeur = float(np.median(haut_log - centre))
    return predictions, demi_largeur


def couverture(y_test, lower, upper) -> float:
    y = np.asarray(y_test, dtype=float)
    return float(np.mean((y >= np.asarray(lower)) & (y <= np.asarray(upper))) * 100)


def trimestre(semaine: str) -> str:
    jour = sd.lundi(semaine)
    return f"{jour.year}-T{(jour.month - 1) // 3 + 1}"


def resume(nom: str, y, lower, upper, centre) -> dict:
    largeur = np.asarray(upper) - np.asarray(lower)
    return {
        "method": nom,
        "coverage_pct": couverture(y, lower, upper),
        "interval_width_mean": float(largeur.mean()),
        "interval_width_median": float(np.median(largeur)),
        "above_upper_pct": float(np.mean(np.asarray(y) > np.asarray(upper)) * 100),
        "below_lower_pct": float(np.mean(np.asarray(y) < np.asarray(lower)) * 100),
        "mae_point": float(np.mean(np.abs(np.asarray(y) - np.asarray(centre)))),
        "n_lignes": len(largeur),
    }


def comparer(conformes: pd.DataFrame, quantiles: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tableau global et tableau par trimestre, sur les lignes communes aux deux méthodes."""
    q = quantiles.astype({"departement": str, "semaine": str})
    jointes = conformes.merge(q, on=["departement", "semaine"], how="inner", suffixes=("", "_q"))
    if len(jointes) != len(conformes):
        raise ErreurConforme(
            "les prédictions par quantiles ne couvrent pas les mêmes lignes de test"
        )
    methodes = {
        "quantile_regression": ("y_pred_q05", "y_pred_q95", "y_pred_q50"),
        "conformal_prediction": ("lower", "upper", "y_pred"),
    }

    def tableau(lignes: pd.DataFrame) -> list[dict]:
        return [
            resume(m, lignes["y_test"], lignes[b], lignes[h], lignes[c])
            for m, (b, h, c) in methodes.items()
        ]

    global_ = pd.DataFrame(tableau(jointes))
    par_trimestre = []
    for periode, lignes in jointes.groupby(jointes["semaine"].map(trimestre)):
        for ligne in tableau(lignes):
            par_trimestre.append({"trimestre": periode, **ligne})
    return global_, pd.DataFrame(par_trimestre)


def statut(couverture_pct: float) -> str:
    return "SUCCESS" if 88.0 <= couverture_pct <= 92.0 else "WARNING"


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
    modeles = racine / chemins["models"]
    jeux = racine / Path(chemins["data_clean"]).parent / bl.JEUX_RELATIFS
    requis = [
        modeles / "xgboost_best_params.json",
        modeles / "xgboost_quantiles_predictions_test.csv",
        jeux / "train.csv",
        jeux / "test.csv",
    ]
    absents = [str(c) for c in requis if not c.is_file()]
    if absents:
        journal(
            "ERROR",
            "fichiers introuvables : lancer optimize_xgboost.py et train_xgboost_quantiles.py",
            fichiers=absents,
        )
        print(f"Fichiers introuvables : {absents}", file=sys.stderr)
        return 1
    meilleurs = json.loads(requis[0].read_text(encoding="utf-8"))
    quantiles = pd.read_csv(requis[1], dtype={"departement": str, "semaine": str})
    train, test = (pd.read_csv(c, dtype={"departement": str, "semaine": str}) for c in requis[2:])
    debut = time.perf_counter()
    try:
        bl.verifier_colonnes(train, "train.csv")
        bl.verifier_colonnes(test, "test.csv")
        base, calibration = decouper(train)
        verifier_separation(base, calibration, test)
        variables = tx.liste_variables(list(train.columns))
        tx.verifier_sans_fuite(variables)
        conforme = calibrer(base, calibration, variables, meilleurs)
        predictions, demi_largeur = predire(conforme, test, variables)
        comparaison, par_trimestre = comparer(predictions, quantiles)
    except (ErreurConforme, tx.ErreurXgboost, bl.ErreurReference) as exc:
        journal("ERROR", "prédiction conforme impossible", erreur=str(exc))
        print(f"Prédiction conforme impossible : {exc}", file=sys.stderr)
        return 1
    duree = time.perf_counter() - debut
    couv = float(
        comparaison.loc[comparaison["method"] == "conformal_prediction", "coverage_pct"].iloc[0]
    )
    conformes = par_trimestre[par_trimestre["method"] == "conformal_prediction"]
    etat = statut(couv)
    metadonnees = {
        "methode": "SplitConformalRegressor (score absolu sur log(taux + 1))",
        "mapie_version": mapie.__version__,
        "xgboost_version": xgboost.__version__,
        "niveau_confiance": NIVEAU_CONFIANCE,
        "parametres_modele_base": {**ox.FIXES, **meilleurs},
        "features": variables,
        "entrainement": [base["semaine"].min(), base["semaine"].max(), len(base)],
        "calibration": [
            calibration["semaine"].min(),
            calibration["semaine"].max(),
            len(calibration),
        ],
        "test": [predictions["semaine"].min(), predictions["semaine"].max(), len(predictions)],
        "demi_largeur_log": demi_largeur,
        "facteur_multiplicatif": [float(np.exp(-demi_largeur)), float(np.exp(demi_largeur))],
        "couverture_test_pct": couv,
        "couverture_par_trimestre_pct": dict(
            zip(conformes["trimestre"], conformes["coverage_pct"].round(1), strict=True)
        ),
        "statut": etat,
    }
    ecrire(modeles / "mapie_regressor_v1.pkl", pickle.dumps(conforme))
    ecrire(
        modeles / "mapie_metadata.json",
        json.dumps(metadonnees, ensure_ascii=False, indent=2).encode("utf-8"),
    )
    ecrire(modeles / "mapie_predictions_test.csv", csv(predictions[COLONNES_PREDICTIONS]))
    ecrire(modeles / "uncertainty_comparison.csv", csv(comparaison))
    ecrire(modeles / "uncertainty_coverage_by_quarter.csv", csv(par_trimestre))
    journal(
        etat,
        "couverture de l'intervalle conforme à 90 % sur le jeu de test",
        couverture_pct=round(couv, 2),
        mapie_version=mapie.__version__,
        demi_largeur_log=round(demi_largeur, 4),
        couverture_par_trimestre=metadonnees["couverture_par_trimestre_pct"],
        duree_secondes=round(duree, 1),
    )
    print(
        f"MAPIE {mapie.__version__} ; demi-largeur {demi_largeur:.3f} en log, soit un intervalle de "
        f"x{np.exp(-demi_largeur):.2f} à x{np.exp(demi_largeur):.2f} autour de la prédiction"
    )
    print(comparaison.round(1).to_string(index=False))
    print("Couverture par trimestre (%) :")
    print(
        par_trimestre.pivot(index="trimestre", columns="method", values="coverage_pct")
        .round(1)
        .to_string()
    )
    print(f"Couverture conforme : {couv:.1f} % (objectif 88 à 92 %) : {etat} ; {duree:.1f} s")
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
