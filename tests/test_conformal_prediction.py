"""Tests de la prédiction conforme (PULMO-044), sur de petites données simulées.

Aucun test n'impose de seuil sur la couverture obtenue avec les données réelles."""

import copy
import json
import pickle
from datetime import date

import numpy as np
import pandas as pd
import pytest
from mapie.regression import SplitConformalRegressor

from src.config.load_config import load_config
from src.models import baselines as bl
from src.models import conformal_prediction as cp
from src.models import train_xgboost as tx
from src.models import train_xgboost_quantiles as tq
from tests.test_evaluate_xgboost import PARAMETRES, TEST
from tests.test_xgboost_baseline import table

TRAIN = table(date(2021, 2, 1), 205, 1)
TRAIN = TRAIN[TRAIN["semaine"] <= "2024-W52"].reset_index(drop=True)


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine, parametres=PARAMETRES, quantiles=True):
    jeux = racine / "data" / bl.JEUX_RELATIFS
    jeux.mkdir(parents=True)
    TRAIN.to_csv(jeux / "train.csv", index=False)
    TEST.to_csv(jeux / "test.csv", index=False)
    modeles = racine / "models"
    modeles.mkdir()
    (modeles / "xgboost_best_params.json").write_text(json.dumps(parametres), encoding="utf-8")
    if quantiles:
        variables = tx.liste_variables(list(TRAIN.columns))
        entraines = tq.entrainer(TRAIN, variables, PARAMETRES)
        predictions = tq.predire(entraines, TEST, variables)
        predictions.to_csv(modeles / "xgboost_quantiles_predictions_test.csv", index=False)


def test_separation_temporelle_entrainement_calibration_test():
    base, calibration = cp.decouper(TRAIN)
    assert base["semaine"].max() <= "2023-W52" and base["semaine"].min() == "2021-W05"
    assert calibration["semaine"].min() == "2024-W01" and calibration["semaine"].max() == "2024-W52"
    cp.verifier_separation(base, calibration, TEST)
    vues = set(base["semaine"])
    assert not vues & set(calibration["semaine"]) and not vues & set(TEST["semaine"])
    with pytest.raises(cp.ErreurConforme):
        cp.verifier_separation(TRAIN, calibration, TEST)  # calibration incluse dans l'entraînement
    with pytest.raises(cp.ErreurConforme):
        cp.verifier_separation(base, calibration, calibration)
    with pytest.raises(cp.ErreurConforme):
        cp.decouper(TRAIN[TRAIN["semaine"] <= "2023-W52"])


def test_calcul_de_la_couverture_sur_un_exemple_fixe():
    y = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
    assert cp.couverture(y, [5, 20, 31, 0, 0], [15, 25, 35, 39, 50]) == pytest.approx(60.0)
    assert cp.statut(90.0) == "SUCCESS" and cp.statut(86.0) == "WARNING"
    assert cp.trimestre("2025-W01") == "2024-T4"  # lundi 30/12/2024
    assert cp.trimestre("2025-W02") == "2025-T1" and cp.trimestre("2026-W49") == "2026-T4"
    ligne = cp.resume("m", y, y - 1, y + 3, y)
    assert ligne["interval_width_mean"] == 4.0 and ligne["coverage_pct"] == 100.0


def test_ordre_des_bornes_et_modele_mapie():
    base, calibration = cp.decouper(TRAIN)
    variables = tx.liste_variables(list(TRAIN.columns))
    conforme = cp.calibrer(base, calibration, variables, PARAMETRES)
    assert isinstance(conforme, SplitConformalRegressor)
    predictions, demi_largeur = cp.predire(conforme, TEST, variables)
    assert demi_largeur > 0
    assert (predictions["lower"] <= predictions["y_pred"]).all()
    assert (predictions["y_pred"] <= predictions["upper"]).all()
    # largeur constante en log : intervalle proportionnel sur le taux
    rapport = np.log(predictions["upper"] + 1) - np.log(predictions["y_pred"] + 1)
    assert np.allclose(rapport, demi_largeur, atol=1e-5)
    with pytest.raises(cp.ErreurConforme):
        cp.calibrer(base, calibration, variables, {**PARAMETRES, "gamma": 1})


def test_fichier_de_comparaison_et_predictions(tmp_path, config):
    preparer(tmp_path)
    assert cp.executer(config, racine=tmp_path) == 0
    comparaison = pd.read_csv(tmp_path / "models" / "uncertainty_comparison.csv")
    assert comparaison.shape[0] == 2
    assert comparaison["method"].tolist() == ["quantile_regression", "conformal_prediction"]
    assert {"method", "coverage_pct", "interval_width_mean"} <= set(comparaison.columns)
    assert not comparaison.isna().any().any()
    predictions = pd.read_csv(tmp_path / "models" / "mapie_predictions_test.csv")
    assert list(predictions.columns) == cp.COLONNES_PREDICTIONS
    attendu = cp.couverture(predictions["y_test"], predictions["lower"], predictions["upper"])
    assert comparaison.loc[1, "coverage_pct"] == pytest.approx(attendu)
    trimestres = pd.read_csv(tmp_path / "models" / "uncertainty_coverage_by_quarter.csv")
    assert set(trimestres["method"]) == set(comparaison["method"])
    meta = json.loads((tmp_path / "models" / "mapie_metadata.json").read_text(encoding="utf-8"))
    assert meta["mapie_version"] and meta["calibration"][:2] == ["2024-W01", "2024-W52"]


def test_sauvegarde_du_pickle(tmp_path, config):
    preparer(tmp_path)
    cp.executer(config, racine=tmp_path)
    chemin = tmp_path / "models" / "mapie_regressor_v1.pkl"
    assert chemin.stat().st_size < 100 * 1024 * 1024
    conforme = pickle.loads(chemin.read_bytes())
    variables = tx.liste_variables(list(TRAIN.columns))
    _, intervalles = conforme.predict_interval(tx.matrice(TEST.head(3), variables))
    assert intervalles.shape == (3, 2, 1)


def test_erreurs(tmp_path, config):
    preparer(tmp_path, quantiles=False)
    assert cp.executer(config, racine=tmp_path) == 1  # PULMO-043 non lancé
    autre = tmp_path / "autre"
    preparer(autre, parametres={**PARAMETRES, "gamma": 1})
    assert cp.executer(config, racine=autre) == 1
    quantiles = autre / "models" / "xgboost_quantiles_predictions_test.csv"
    with pytest.raises(cp.ErreurConforme):
        cp.comparer(
            pd.DataFrame({"departement": ["75"], "semaine": ["2099-W01"]}), pd.read_csv(quantiles)
        )
    assert cp.main(["--config", str(tmp_path / "absente.yaml")]) == 2
