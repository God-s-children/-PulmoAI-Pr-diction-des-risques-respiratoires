"""Tests de l'évaluation finale du XGBoost optimisé (PULMO-039), sur de petites données fixées.

Aucun test n'impose de seuil sur la performance d'un modèle réel : les tests vérifient les
calculs, les fichiers et le rapport."""

import copy
import json
import pickle
from datetime import date

import numpy as np
import pandas as pd
import pytest
import xgboost

from src.config.load_config import load_config
from src.models import baselines as bl
from src.models import evaluate_xgboost as ev
from src.models import optimize_xgboost as ox
from src.models import train_xgboost as tx
from tests.test_xgboost_baseline import table

TRAIN = table(date(2021, 2, 1), 120, 1)
TEST = table(date(2025, 1, 6), 30, 2)
PARAMETRES = {
    "n_estimators": 30,
    "max_depth": 3,
    "learning_rate": 0.1,
    "subsample": 1.0,
    "colsample_bytree": 1.0,
}


def modele_entraine():
    variables = tx.liste_variables(list(TRAIN.columns))
    modele = xgboost.XGBRegressor(**{**ox.FIXES, **PARAMETRES})
    modele.fit(tx.matrice(TRAIN, variables), tx.cible_log(TRAIN["taux_asthme"]))
    return modele, variables


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine):
    modele, variables = modele_entraine()
    jeux = racine / "data" / bl.JEUX_RELATIFS
    jeux.mkdir(parents=True)
    TRAIN.to_csv(jeux / "train.csv", index=False)
    TEST.to_csv(jeux / "test.csv", index=False)
    modeles = racine / "models"
    modeles.mkdir()
    (modeles / "xgboost_optimized_v1.pkl").write_bytes(pickle.dumps(modele))
    meta = {"features": variables, "meilleurs_parametres": PARAMETRES}
    (modeles / "xgboost_optimized_metadata.json").write_text(json.dumps(meta), encoding="utf-8")


def test_rmse_et_metriques_sur_donnees_fixees():
    assert ev.rmse([1.0, 2.0, 3.0], [1.0, 2.0, 5.0]) == pytest.approx(np.sqrt(4 / 3))
    modele, variables = modele_entraine()
    r = ev.evaluer(modele, variables, PARAMETRES, TRAIN, TEST)
    attendu = bl.metriques(
        TEST["taux_asthme"], tx.inverse(modele.predict(tx.matrice(TEST, variables)))
    )
    for cle in ("MAE", "RMSE", "R2", "MAPE"):
        assert r["metriques"][cle] == pytest.approx(attendu[cle])
    assert np.allclose(r["residus"], r["observe"] - r["predit"])


def test_rapports_de_rmse():
    modele, variables = modele_entraine()
    r = ev.evaluer(modele, variables, PARAMETRES, TRAIN, TEST)
    assert len(r["rmse_plis"]) == 5 and all(v > 0 for v in r["rmse_plis"])
    assert r["rmse_cv"] == pytest.approx(np.mean(r["rmse_plis"]))
    assert r["rapport_test_cv"] == pytest.approx(r["metriques"]["RMSE"] / r["rmse_cv"])
    assert r["rapport_test_train"] == pytest.approx(r["metriques"]["RMSE"] / r["rmse_train"])
    # le pli 1 réajusté à la main donne la même RMSE
    appris = TRAIN.reset_index(drop=True)
    a, b = ox.decoupages_par_semaine(appris)[0]
    pli = xgboost.XGBRegressor(**{**ox.FIXES, **PARAMETRES})
    x = tx.matrice(appris, variables)
    pli.fit(x.iloc[a], tx.cible_log(appris["taux_asthme"]).iloc[a])
    assert r["rmse_plis"][0] == pytest.approx(
        ev.rmse(appris["taux_asthme"].iloc[b], tx.inverse(pli.predict(x.iloc[b])))
    )


def test_tests_des_residus():
    modele, variables = modele_entraine()
    d = ev.tests_residus(ev.evaluer(modele, variables, PARAMETRES, TRAIN, TEST))
    assert 0 <= d["shapiro_p"] <= 1 and 0 <= d["breusch_pagan_p"] <= 1
    assert set(d["acf"]) == set(TRAIN["departement"])
    assert all(-1 <= v["acf_1"] <= 1 and 0 <= v["ljung_box_p"] <= 1 for v in d["acf"].values())


def test_graphiques_crees(tmp_path):
    modele, variables = modele_entraine()
    chemins = ev.tracer(ev.evaluer(modele, variables, PARAMETRES, TRAIN, TEST), tmp_path)
    assert len(chemins) == 5
    noms = {c.name for c in chemins}
    assert "xgboost_obs_vs_pred.png" in noms
    assert len([n for n in noms if n.startswith("xgboost_residuals_")]) == 4
    assert all(c.stat().st_size > 5000 for c in chemins)


def test_rapport_csv_et_journal(tmp_path, config):
    preparer(tmp_path)
    assert ev.executer(config, racine=tmp_path) == 0
    metriques = pd.read_csv(tmp_path / "models" / "xgboost_final_metrics.csv")
    assert metriques.shape == (1, 5) and list(metriques.columns)[1:] == [
        "RMSE",
        "MAE",
        "R2",
        "MAPE",
    ]
    rapport = (tmp_path / "docs" / "xgboost_evaluation.md").read_text(encoding="utf-8")
    for motif in ("Shapiro", "Breusch", "validation croisée", "Rapport test / entraînement", "MAE"):
        assert motif in rapport
    assert ("SUCCESS" in rapport) or ("WARNING" in rapport)
    journal = [
        json.loads(ligne)
        for ligne in (tmp_path / "logs" / ev.JOURNAL_NOM).read_text(encoding="utf-8").splitlines()
    ]
    assert journal[-1]["message"].startswith("évaluation finale")


def test_statut_warning_documente():
    modele, variables = modele_entraine()
    r = ev.evaluer(modele, variables, PARAMETRES, TRAIN, TEST)
    d = ev.tests_residus(r)
    r["rapport_test_cv"] = 1.5
    texte = ev.rapport(r, d, PARAMETRES)
    assert "WARNING" in texte and "Causes" in texte
    r["rapport_test_cv"] = 1.0
    assert "SUCCESS" in ev.rapport(r, d, PARAMETRES)


def test_erreurs(tmp_path, config):
    assert ev.executer(config, racine=tmp_path) == 1
    preparer(tmp_path)
    jeux = tmp_path / "data" / bl.JEUX_RELATIFS
    TRAIN.drop(columns="humidity_mean").to_csv(jeux / "train.csv", index=False)
    assert ev.executer(config, racine=tmp_path) == 1
    assert ev.main(["--config", str(tmp_path / "absente.yaml")]) == 2
