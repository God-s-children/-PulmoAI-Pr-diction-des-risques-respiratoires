"""Tests de la régression par quantiles (PULMO-043), sur de petites données simulées.

Aucun test n'impose de couverture au modèle réel : les tests vérifient les calculs et les fichiers."""

import copy
import json
import pickle

import numpy as np
import pandas as pd
import pytest
import xgboost

from src.config.load_config import load_config
from src.models import baselines as bl
from src.models import train_xgboost as tx
from src.models import train_xgboost_quantiles as tq
from tests.test_evaluate_xgboost import PARAMETRES, TEST, TRAIN


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine, parametres=PARAMETRES):
    jeux = racine / "data" / bl.JEUX_RELATIFS
    jeux.mkdir(parents=True)
    TRAIN.to_csv(jeux / "train.csv", index=False)
    TEST.to_csv(jeux / "test.csv", index=False)
    modeles = racine / "models"
    modeles.mkdir()
    (modeles / "xgboost_best_params.json").write_text(json.dumps(parametres), encoding="utf-8")


@pytest.fixture(scope="module")
def modeles():
    variables = tx.liste_variables(list(TRAIN.columns))
    return tq.entrainer(TRAIN, variables, PARAMETRES), variables


def test_entrainement_des_trois_modeles(modeles):
    entraines, _ = modeles
    assert list(entraines) == ["q05", "q50", "q95"]
    for nom, modele in entraines.items():
        assert isinstance(modele, xgboost.XGBRegressor)
        assert modele.get_params()["objective"] == "reg:quantileerror"
        assert modele.get_params()["quantile_alpha"] == tq.QUANTILES[nom]
        assert modele.get_params()["max_depth"] == PARAMETRES["max_depth"]


def test_moyennes_des_predictions_ordonnees(modeles):
    entraines, variables = modeles
    predictions = tq.predire(entraines, TEST, variables)
    moyennes = [predictions[f"y_pred_{n}"].mean() for n in ("q05", "q50", "q95")]
    assert moyennes[0] < moyennes[1] < moyennes[2]
    tableau = tq.metriques(predictions)
    assert tableau["prediction_moyenne"].is_monotonic_increasing


def test_calcul_de_la_couverture():
    y = np.array([1.0, 5.0, 10.0, 20.0])
    assert tq.couverture(y, [0, 0, 0, 0], [2, 6, 9, 25]) == pytest.approx(75.0)
    assert tq.couverture(y, y, y) == 100.0  # bornes incluses
    assert (
        tq.statut(90.0) == "SUCCESS"
        and tq.statut(87.9) == "WARNING"
        and tq.statut(92.1) == "WARNING"
    )
    assert tq.perte_pinball([10.0], [8.0], 0.9) == pytest.approx(1.8)
    assert tq.perte_pinball([10.0], [12.0], 0.9) == pytest.approx(0.2)
    predictions = pd.DataFrame(
        {"y_test": y, "y_pred_q05": [0.0] * 4, "y_pred_q50": [3.0] * 4, "y_pred_q95": [12.0] * 4}
    )
    tableau = tq.metriques(predictions)
    assert tableau["coverage_pct"].tolist() == [0.0, 25.0, 75.0]


def test_sauvegarde_des_trois_pickles_et_journal(tmp_path, config):
    preparer(tmp_path)
    assert tq.executer(config, racine=tmp_path) == 0
    for nom in tq.QUANTILES:
        chemin = tmp_path / "models" / f"xgboost_{nom}_v1.pkl"
        assert chemin.stat().st_size < 50 * 1024 * 1024
        assert pickle.loads(chemin.read_bytes()).get_params()["quantile_alpha"] == tq.QUANTILES[nom]
    entree = json.loads((tmp_path / "logs" / tq.JOURNAL_COUVERTURE).read_text(encoding="utf-8"))
    predictions = pd.read_csv(tmp_path / "models" / "xgboost_quantiles_predictions_test.csv")
    attendu = tq.couverture(
        predictions["y_test"], predictions["y_pred_q05"], predictions["y_pred_q95"]
    )
    assert entree["couverture_pct"] == pytest.approx(attendu, abs=0.01)
    assert entree["niveau"] == tq.statut(attendu)
    assert set(entree["couverture_par_departement"]) == set(predictions["departement"].astype(str))


def test_fichier_de_metriques(tmp_path, config):
    preparer(tmp_path)
    tq.executer(config, racine=tmp_path)
    tableau = pd.read_csv(tmp_path / "models" / "xgboost_quantiles_metrics.csv")
    assert tableau.shape[0] == 3 and not tableau.isna().any().any()
    assert {"quantile", "MAE_test", "coverage_pct"} <= set(tableau.columns)
    assert tableau["quantile"].tolist() == [0.05, 0.5, 0.95]
    assert tableau["coverage_pct"].between(0, 100).all()


def test_idempotence(tmp_path, config):
    preparer(tmp_path)
    tq.executer(config, racine=tmp_path)
    fichiers = ["xgboost_quantiles_metrics.csv", "xgboost_quantiles_predictions_test.csv"]
    premier = [(tmp_path / "models" / f).read_bytes() for f in fichiers]
    assert tq.executer(config, racine=tmp_path) == 0
    assert [(tmp_path / "models" / f).read_bytes() for f in fichiers] == premier
    assert not list((tmp_path / "models").glob("*.tmp"))


def test_erreurs(tmp_path, config):
    assert tq.executer(config, racine=tmp_path) == 1
    preparer(tmp_path, {**PARAMETRES, "gamma": 1.0})
    assert tq.executer(config, racine=tmp_path) == 1
    assert tq.main(["--config", str(tmp_path / "absente.yaml")]) == 2
