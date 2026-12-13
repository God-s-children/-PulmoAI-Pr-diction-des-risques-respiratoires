"""Tests du petit modèle XGBoost (PULMO-059), sans les modèles de production.

Les entrées NaN sont laissées telles quelles : XGBoost les gère nativement
(décision de PULMO-040, champ pretraitement.valeurs_manquantes).
"""

import json
import pickle
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.models import export_model as em
from src.models import train_xgboost as tx

FIXTURES = Path(__file__).parent / "fixtures"
VARIABLES = ["pm25_mean", "no2_mean", "o3_mean", "temperature_mean", "inutilisee"]


def _modele():
    with (FIXTURES / "xgboost_tiny.pkl").open("rb") as fichier:
        return pickle.load(fichier)


def _entrees():
    return pd.read_csv(FIXTURES / "X_test_sample.csv")


def _journal():
    entrees = []

    def journal(niveau, message, **details):
        entrees.append({"niveau": niveau, "message": message, **details})

    return entrees, journal


def test_chargement_inferieur_a_deux_secondes():
    debut = time.perf_counter()
    modele = _modele()
    assert time.perf_counter() - debut < 2
    assert modele.n_estimators == 10
    assert (FIXTURES / "xgboost_tiny.pkl").stat().st_size < 1024 * 1024


def test_forme_des_predictions():
    pred = _modele().predict(_entrees())
    assert pred.shape == (100,)
    attendu = pd.read_csv(FIXTURES / "y_pred_expected.csv")
    assert np.allclose(pred, attendu.y_pred_log)


def test_predictions_entre_0_et_5000():
    taux = tx.inverse_borne(_modele().predict(_entrees()))
    assert taux.shape == (100,)
    assert ((taux >= 0) & (taux <= 5000)).all()


def test_schema_des_metadonnees():
    jeu = {"MAE": 10.0, "RMSE": 12.0, "R2": 0.4}
    meta = {
        "version": "v1",
        "date": "2026-12-13",
        "type_modele": "XGBRegressor",
        "hyperparametres": {"n_estimators": 10},
        "metriques": {"entrainement": jeu, "test": dict(jeu)},
        "features": [f"var_{i:02d}" for i in range(50)],
        "cible": "log(taux_asthme + 1)",
        "transformation_inverse": "taux = exp(prediction) - 1",
        "pretraitement": {"valeurs_manquantes": "laissées en NaN, gérées nativement par XGBoost"},
    }
    em.verifier_schema(meta)
    relu = json.loads(json.dumps(meta))
    assert relu["transformation_inverse"].startswith("taux = exp")
    with pytest.raises(em.ErreurExport, match="absents"):
        em.verifier_schema({"version": "v1"})


def test_transformation_inverse():
    assert tx.inverse(np.array([np.log(1001.0)]))[0] == pytest.approx(1000.0)
    assert tx.cible_log(pd.Series([1000.0])).iloc[0] == pytest.approx(np.log(1001.0))
    assert tx.inverse_borne(np.log(np.array([1000.0]) + 1))[0] == pytest.approx(1000.0)


def test_prediction_deterministe():
    entrees = _entrees()
    modele = _modele()
    assert np.array_equal(modele.predict(entrees), modele.predict(entrees))


def test_variables_manquantes_ou_desordre():
    table = _entrees()
    table["departement"] = "75"
    with pytest.raises(tx.ErreurXgboost, match="absentes"):
        tx.matrice(table.drop(columns=["pm25_mean"]), VARIABLES)
    with pytest.raises(tx.ErreurXgboost, match="désordre"):
        tx.verifier_ordre_colonnes(list(reversed(VARIABLES)), VARIABLES)


def test_hors_plage_avertit():
    entrees, journal = _journal()
    alertes = tx.signaler_hors_plage(pd.DataFrame({"pm25_mean": [900.0, 12.0]}), journal)
    assert alertes == ["pm25_mean"]
    assert entrees[0]["niveau"] == "WARNING" and entrees[0]["nombre"] == 1


def test_prediction_negative_ramenee_a_zero():
    assert tx.inverse(np.array([-5.0]))[0] < 0
    assert tx.inverse_borne(np.array([-5.0]))[0] == 0.0


def test_prediction_extreme_avertit():
    entrees, journal = _journal()
    assert tx.signaler_taux_extremes([100.0, 10001.0], journal) == 1
    assert entrees[0]["niveau"] == "WARNING"
    assert "10000" in entrees[0]["message"]


def test_entree_nan_transmise_sans_exception():
    """Décision documentée : NaN transmis à XGBoost, qui le gère nativement."""
    entrees = _entrees()
    entrees.loc[0, "pm25_mean"] = np.nan
    pred = _modele().predict(entrees)
    assert pred.shape == (100,) and np.isfinite(pred).all()
