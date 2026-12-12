"""Tests du calcul des valeurs SHAP (PULMO-041), sur un modèle entraîné sur des données simulées."""

import copy
import json
import pickle

import numpy as np
import pandas as pd
import pytest
import shap

from src.config.load_config import load_config
from src.models import compute_shap as cs
from src.models import train_xgboost as tx
from tests.test_evaluate_xgboost import TEST, TRAIN, modele_entraine


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine):
    modele, variables = modele_entraine()
    modeles = racine / "models"
    modeles.mkdir(parents=True)
    (modeles / "xgboost_v1.pkl").write_bytes(pickle.dumps(modele))
    (modeles / "xgboost_v1_metadata.json").write_text(
        json.dumps({"features": variables}), encoding="utf-8"
    )
    jeux = racine / "data" / "models"
    jeux.mkdir(parents=True)
    TEST.to_csv(jeux / "test.csv", index=False)
    return modele, variables


def test_creation_de_l_explicateur_et_valeur_de_base():
    modele, variables = modele_entraine()
    explicateur, base = cs.creer_explicateur(modele)
    assert isinstance(explicateur, shap.TreeExplainer)
    # valeur de base sur l'échelle log du taux, proche de la moyenne des prédictions d'entraînement
    predictions = modele.predict(tx.matrice(TRAIN, variables))
    assert base == pytest.approx(float(predictions.mean()), abs=0.1)


def test_forme_et_additivite_des_valeurs_shap():
    modele, variables = modele_entraine()
    _, base, valeurs, expliquees, echantillon, ecart = cs.calculer(modele, variables, TEST)
    assert valeurs.shape == (len(TEST), len(variables)) and not echantillon
    assert ecart < cs.TOLERANCE_ADDITIVITE
    x = tx.matrice(TEST, variables)
    assert np.allclose(base + valeurs.sum(axis=1), modele.predict(x), atol=1e-3)
    assert list(expliquees.columns) == ["departement", "semaine"] and len(expliquees) == len(TEST)


def test_echantillon_de_500_lignes_si_le_calcul_est_trop_long():
    modele, variables = modele_entraine()
    grand = pd.concat([TEST] * 3, ignore_index=True)  # 720 lignes
    _, _, valeurs, expliquees, echantillon, _ = cs.calculer(modele, variables, grand, duree_max=0.0)
    assert echantillon and valeurs.shape == (500, len(variables)) and len(expliquees) == 500


def test_sauvegarde_pickle_numpy_et_json(tmp_path, config):
    _modele, variables = preparer(tmp_path)
    assert cs.executer(config, racine=tmp_path) == 0
    dossier = tmp_path / "models"
    assert (dossier / "shap_explainer_v1.pkl").stat().st_size < 100 * 1024 * 1024
    explicateur = pickle.loads((dossier / "shap_explainer_v1.pkl").read_bytes())
    assert isinstance(explicateur, shap.TreeExplainer)
    valeurs = np.load(dossier / "shap_values_test.npy")
    assert (
        valeurs.ndim == 2 and (dossier / "shap_values_test.npy").stat().st_size < 50 * 1024 * 1024
    )
    noms = json.loads((dossier / "shap_feature_names.json").read_text(encoding="utf-8"))
    assert noms == variables and valeurs.shape[1] == len(noms)
    base = json.loads((dossier / "shap_expected_value.json").read_text(encoding="utf-8"))
    assert isinstance(base["expected_value"], float)
    assert base["taux_correspondant"] == pytest.approx(np.exp(base["expected_value"]) - 1)
    lignes = pd.read_csv(dossier / "shap_rows_test.csv", dtype=str)
    assert len(lignes) == valeurs.shape[0]


def test_explicateur_recharge_donne_les_memes_valeurs(tmp_path, config):
    _modele, variables = preparer(tmp_path)
    cs.executer(config, racine=tmp_path)
    explicateur = pickle.loads((tmp_path / "models" / "shap_explainer_v1.pkl").read_bytes())
    valeurs = np.load(tmp_path / "models" / "shap_values_test.npy")
    recalcul = explicateur.shap_values(tx.matrice(TEST, variables).head(5))
    assert np.allclose(recalcul, valeurs[:5], atol=1e-5)


def test_erreurs(tmp_path, config):
    assert cs.executer(config, racine=tmp_path) == 1
    preparer(tmp_path)
    meta = tmp_path / "models" / "xgboost_v1_metadata.json"
    meta.write_text(json.dumps({"features": ["variable_absente"]}), encoding="utf-8")
    assert cs.executer(config, racine=tmp_path) == 1
    assert cs.main(["--config", str(tmp_path / "absente.yaml")]) == 2
