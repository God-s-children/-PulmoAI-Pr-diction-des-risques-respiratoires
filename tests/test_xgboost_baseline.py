"""Tests de l'entraînement XGBoost et de sa comparaison aux références (PULMO-037)."""

import copy
import json
import pickle
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from src.config.load_config import load_config
from src.models import baselines as bl
from src.models import train_xgboost as tx

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]


def table(debut: date, nb: int, graine: int) -> pd.DataFrame:
    """Colonnes de data/features/features.csv utiles au ticket, retards sur les semaines réelles."""
    rng = np.random.default_rng(graine)
    lignes = []
    for d, dep in enumerate(DEPARTEMENTS):
        taux_passes = [1200.0 + 100 * d] * 4
        expo = {p: [10.0] * 5 for p in ("pm25", "no2", "o3", "temperature", "humidity")}
        for i in range(nb):
            lundi = debut + timedelta(weeks=i)
            annee, numero, _ = lundi.isocalendar()
            courant = {
                "pm25": 8 + rng.normal(0, 3),
                "no2": 14 + rng.normal(0, 5),
                "o3": 55 + rng.normal(0, 15),
                "temperature": 12 + 8 * np.cos(2 * np.pi * numero / 52) + rng.normal(0, 2),
                "humidity": 78 + rng.normal(0, 5),
            }
            for p, v in courant.items():
                expo[p].append(v)
            ira = 150 + 100 * max(np.cos(2 * np.pi * numero / 52), 0)
            taux = 0.6 * taux_passes[-1] + 0.4 * (1300 + 100 * d) + 3 * ira + rng.normal(0, 40)
            ligne = {
                "departement": dep,
                "semaine": f"{annee}-W{numero:02d}",
                "taux_asthme": taux,
                **{
                    f"{p}_mean": expo[p][-1]
                    for p in ("pm25", "no2", "o3", "temperature", "humidity")
                },
                **{f"taux_asthme_lag{k}": taux_passes[-k] for k in range(1, 5)},
                **{f"{p}_lag{k}": expo[p][-1 - k] for p in expo for k in range(5)},
                "ira_lag0": ira,
                "ira_lag1": ira,
                "pollen_lag0": np.nan if annee < 2024 else 20.0,
                "pollen_lag1": np.nan,
                **{
                    f"{p}_ma{f}": np.mean(expo[p][-f:])
                    for p in ("pm25", "no2", "o3")
                    for f in (2, 4)
                },
                "week_of_year": numero,
                "week_of_year_sin": np.sin(2 * np.pi * numero / 52.18),
                "week_of_year_cos": np.cos(2 * np.pi * numero / 52.18),
                "vacances": numero % 7 == 0,
                "ferie": numero % 11 == 0,
                "periode_covid": annee == 2021,
            }
            lignes.append(ligne)
            taux_passes.append(taux)
    return pd.DataFrame(lignes)


TRAIN = table(date(2021, 2, 1), 200, 1)
TEST = table(date(2025, 1, 6), 60, 2)


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine):
    dossier = racine / "data" / bl.JEUX_RELATIFS
    dossier.mkdir(parents=True)
    TRAIN.to_csv(dossier / "train.csv", index=False)
    TEST.to_csv(dossier / "test.csv", index=False)


def test_entrainement_et_hyperparametres():
    variables = tx.liste_variables(list(TRAIN.columns))
    modele = tx.entrainer(TRAIN, variables)
    params = modele.get_params()
    for cle, valeur in tx.HYPERPARAMETRES.items():
        assert params[cle] == valeur
    assert modele.n_features_in_ == len(variables)


def test_ni_cible_ni_variables_futures():
    variables = tx.liste_variables(list(TRAIN.columns) + ["taux_asthme_lead1", "pm25_next"])
    assert "taux_asthme" not in variables and "taux_asthme_lag0" not in variables
    assert {f"taux_asthme_lag{k}" for k in range(1, 5)} <= set(variables)
    assert {"pm25_lag0", "ira_lag1", "pollen_lag0", "no2_ma4", "vacances", "dep_93"} <= set(
        variables
    )
    assert "taux_asthme_lead1" not in variables and "pm25_mean" not in variables
    tx.verifier_sans_fuite(variables)
    with pytest.raises(tx.ErreurXgboost, match="interdites"):
        tx.verifier_sans_fuite([*variables, "taux_asthme"])
    with pytest.raises(tx.ErreurXgboost, match="interdites"):
        tx.verifier_sans_fuite([*variables, "pm25_lead1"])
    with pytest.raises(tx.ErreurXgboost, match="autorégressif"):
        tx.verifier_sans_fuite(["pm25_lag0", "dep_75"])


def test_transformation_inverse():
    taux = pd.Series([0.0, 99.0, 1400.0])
    assert np.allclose(tx.inverse(tx.cible_log(taux).to_numpy()), taux)
    variables = tx.liste_variables(list(TRAIN.columns))
    modele = tx.entrainer(TRAIN, variables)
    p = tx.inverse(modele.predict(tx.matrice(TEST, variables)))
    assert p.min() > 500 and p.max() < 10000  # échelle du taux, pas du logarithme (environ 8)


def test_metriques_et_comparaison_aux_references():
    _, _variables, tableau, gain, n = tx.comparer(TRAIN, TEST)
    assert list(tableau["modele"]) == ["xgboost", "naive_4_semaines", "glm_quasi_poisson"]
    assert list(tableau.columns) == ["modele", "MAE", "RMSE", "R2", "MAPE"]
    assert not tableau.isna().any().any() and n == len(TEST)
    mae = dict(zip(tableau["modele"], tableau["MAE"], strict=True))
    attendu = 100 * (min(mae["naive_4_semaines"], mae["glm_quasi_poisson"]) - mae["xgboost"])
    assert gain == pytest.approx(attendu / min(mae["naive_4_semaines"], mae["glm_quasi_poisson"]))
    assert tx.amelioration(90.0, {"a": 100.0, "b": 120.0}) == pytest.approx(10.0)
    assert tx.amelioration(110.0, {"a": 100.0}) == pytest.approx(-10.0)


def test_compte_rendu_success_et_failure():
    tableau = pd.DataFrame(
        {
            "modele": ["xgboost", "naive_4_semaines", "glm_quasi_poisson"],
            "MAE": [80.0, 100.0, 120.0],
            "RMSE": [1.0, 1.0, 1.0],
            "R2": [0.5, 0.4, 0.1],
            "MAPE": [5.0, 6.0, 7.0],
        }
    )
    assert "SUCCESS" in tx.compte_rendu(tableau, 20.0, 10)
    echec = tx.compte_rendu(tableau, 5.0, 10)
    assert "FAILURE" in echec and "Surapprentissage" in echec and "naive_4_semaines" in echec


def test_sauvegarde_pkl_et_metadonnees(tmp_path, config):
    preparer(tmp_path)
    assert tx.executer(config, racine=tmp_path) == 0
    dossier = tmp_path / "models"
    assert (dossier / "xgboost_baseline_v1.pkl").stat().st_size < 50 * 1024 * 1024
    modele = pickle.loads((dossier / "xgboost_baseline_v1.pkl").read_bytes())
    meta = json.loads((dossier / "xgboost_baseline_metadata.json").read_text(encoding="utf-8"))
    assert meta["hyperparametres"] == tx.HYPERPARAMETRES
    assert meta["features"] == tx.liste_variables(list(TRAIN.columns))
    assert modele.n_features_in_ == len(meta["features"])
    assert "taux_asthme" not in meta["features"] and "taux_asthme_lag1" in meta["features"]
    assert {"MAE", "RMSE", "R2", "MAPE", "improvement_pct", "transformation_cible"} <= set(meta)
    metriques = pd.read_csv(dossier / "xgboost_baseline_metrics.csv")
    refs = metriques[metriques.modele != "xgboost"]["MAE"]
    assert meta["improvement_pct"] == pytest.approx(
        100 * (refs.min() - meta["MAE"]) / refs.min(), abs=1e-4
    )
    rendu = (tmp_path / "logs" / tx.COMPTE_RENDU_NOM).read_text(encoding="utf-8")
    assert meta["decision"] in rendu and ("SUCCESS" in rendu) == (meta["improvement_pct"] >= 10)


def test_entrees_absentes_ou_incompletes(tmp_path, config):
    assert tx.executer(config, racine=tmp_path) == 1
    with pytest.raises(tx.ErreurXgboost, match="colonnes absentes"):
        tx.matrice(TRAIN.drop(columns="pm25_lag0"), tx.liste_variables(list(TRAIN.columns)))
    dossier = tmp_path / "data" / bl.JEUX_RELATIFS
    dossier.mkdir(parents=True)
    TRAIN.drop(columns="humidity_mean").to_csv(dossier / "train.csv", index=False)
    TEST.to_csv(dossier / "test.csv", index=False)
    assert tx.executer(config, racine=tmp_path) == 1
    assert tx.main(["--config", str(tmp_path / "absente.yaml")]) == 2
