"""Tests SHAP du petit modèle (PULMO-059). Aucun seuil sur les modèles de production."""

import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.models import compute_shap as cs

FIXTURES = Path(__file__).parent / "fixtures"
VARIABLES = ["pm25_mean", "no2_mean", "o3_mean", "temperature_mean", "inutilisee"]


def _modele():
    with (FIXTURES / "xgboost_tiny.pkl").open("rb") as fichier:
        return pickle.load(fichier)


def _entrees():
    return pd.read_csv(FIXTURES / "X_test_sample.csv")


def _explication():
    modele = _modele()
    explicateur, base = cs.creer_explicateur(modele)
    valeurs = np.asarray(explicateur.shap_values(_entrees()), dtype=float)
    return modele, base, valeurs


def test_explicateur_se_charge():
    explicateur, base = cs.creer_explicateur(_modele())
    assert explicateur is not None
    assert np.isfinite(base)


def test_forme_des_valeurs_shap():
    _, _, valeurs = _explication()
    assert valeurs.shape == (100, len(VARIABLES))


def test_additivite_a_un_centieme():
    modele, base, valeurs = _explication()
    prediction = modele.predict(_entrees())
    ecart = np.abs(base + valeurs.sum(axis=1) - prediction).max()
    assert ecart <= 0.01


def test_contributeurs_tries_par_valeur_absolue():
    top = cs.contributeurs(["a", "b", "c", "d"], np.array([0.1, -0.5, 0.0, 0.2]))
    assert [item["feature"] for item in top] == ["b", "d", "a", "c"]
    absolues = [abs(item["shap_value"]) for item in top]
    assert absolues == sorted(absolues, reverse=True)


def test_variable_jamais_utilisee_a_une_shap_nulle():
    _, _, valeurs = _explication()
    colonne = VARIABLES.index("inutilisee")
    assert np.all(valeurs[:, colonne] == 0.0)


def test_valeurs_shap_nan_levent_une_exception():
    with pytest.raises(cs.ErreurShap, match="non finies"):
        cs.verifier_valeurs(np.array([np.nan, 0.1]))
