"""Tests des modèles de référence (PULMO-036), sur des jeux simulés."""

import copy
import json
import pickle
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from src.config.load_config import load_config
from src.models import baselines as bl

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]


def semaine(lundi: date) -> str:
    annee, numero, _ = lundi.isocalendar()
    return f"{annee}-W{numero:02d}"


def table(debut: date, nb: int, graine: int) -> pd.DataFrame:
    """Taux log-linéaire en PM2.5 et en saison, retards calculés sur les semaines réelles."""
    rng = np.random.default_rng(graine)
    lignes = []
    for d, dep in enumerate(DEPARTEMENTS):
        historique = [1200.0 + 100 * d] * 4
        for i in range(nb):
            lundi = debut + timedelta(weeks=i)
            numero = lundi.isocalendar()[1]
            pm25 = 8 + rng.normal(0, 3)
            taux = np.exp(7.1 + 0.1 * d + 0.02 * pm25 + 0.3 * np.cos(2 * np.pi * numero / 52))
            taux *= np.exp(rng.normal(0, 0.05))
            lignes.append(
                {
                    "departement": dep,
                    "semaine": semaine(lundi),
                    "taux_asthme": taux,
                    "pm25_mean": pm25,
                    "no2_mean": 14 + rng.normal(0, 5),
                    "o3_mean": 55 + rng.normal(0, 15),
                    "temperature_mean": 12 + rng.normal(0, 6),
                    "humidity_mean": 78 + rng.normal(0, 5),
                    **{f"taux_asthme_lag{k}": historique[-k] for k in range(1, 5)},
                }
            )
            historique.append(taux)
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


def test_prevision_naive_moyenne_des_4_semaines_precedentes():
    modele = bl.ajuster_naive(TRAIN)
    p = bl.predire_naive(modele, TEST)
    attendu = TEST[[f"taux_asthme_lag{k}" for k in range(1, 5)]].mean(axis=1)
    assert np.allclose(p, attendu)
    # semaine précédente manquante : moyenne des 3 autres ; les 4 manquantes : moyenne globale
    trous = TEST.head(2).copy()
    trous.loc[0, "taux_asthme_lag1"] = np.nan
    trous.loc[1, [f"taux_asthme_lag{k}" for k in range(1, 5)]] = np.nan
    p = bl.predire_naive(modele, trous)
    assert p[0] == pytest.approx(
        trous.loc[0, ["taux_asthme_lag2", "taux_asthme_lag3", "taux_asthme_lag4"]].mean()
    )
    assert p[1] == pytest.approx(TRAIN.loc[TRAIN.departement == "75", "taux_asthme"].mean())
    assert set(modele) == set(DEPARTEMENTS)
    assert modele["93"]["derniere_moyenne_mobile"] == pytest.approx(
        TRAIN[TRAIN.departement == "93"].sort_values("semaine")["taux_asthme"].tail(4).mean()
    )


def test_glm_quasi_poisson_converge_et_retrouve_l_effet():
    glm = bl.ajuster_glm(TRAIN)
    assert glm.converged
    assert isinstance(glm.model.family, bl.sm.families.Poisson)
    assert isinstance(glm.model.family.link, bl.sm.families.links.Log)
    assert glm.scale > 1  # dispersion estimée (quasi-Poisson), pas fixée à 1
    assert glm.params["pm25_mean"] == pytest.approx(0.02, abs=0.01)
    departements = {f"dep_{d}" for d in bl.DEPARTEMENTS if d != bl.DEPARTEMENT_REFERENCE}
    assert set(glm.params.index) == {
        "const",
        *bl.VARIABLES_GLM,
        "saison_sin",
        "saison_cos",
        *departements,
    }
    # effet fixe : le département 93 (rang 5) est simulé 0,5 au-dessus de Paris en logarithme
    assert glm.params["dep_93"] == pytest.approx(0.5, abs=0.03)


def test_forme_des_predictions():
    naive, glm, tableau, n = bl.evaluer(TRAIN, TEST)
    p = glm.predict(bl.matrice_glm(TEST))
    assert len(p) == len(TEST) and np.all(p > 0)
    assert len(bl.predire_naive(naive, TEST)) == len(TEST)
    assert n == len(TEST)
    assert list(tableau.columns) == ["baseline", "MAE", "RMSE", "R2", "MAPE"]
    assert not tableau.isna().any().any()


def test_calcul_des_metriques():
    m = bl.metriques(pd.Series([100.0, 200.0, 300.0]), pd.Series([110.0, 190.0, 330.0]))
    assert m["MAE"] == pytest.approx(50 / 3)
    assert m["RMSE"] == pytest.approx(np.sqrt((100 + 100 + 900) / 3))
    assert m["R2"] == pytest.approx(1 - 1100 / 20000)
    assert m["MAPE"] == pytest.approx(100 * (0.1 + 0.05 + 0.1) / 3)


def test_sauvegarde_des_fichiers(tmp_path, config):
    preparer(tmp_path)
    assert bl.executer(config, racine=tmp_path) == 0
    dossier = tmp_path / "models"
    for nom in ("baseline_naive.pkl", "baseline_glm.pkl"):
        assert (dossier / nom).stat().st_size < 5 * 1024 * 1024
    naive = pickle.loads((dossier / "baseline_naive.pkl").read_bytes())
    assert set(naive) == set(DEPARTEMENTS)
    glm = pickle.loads((dossier / "baseline_glm.pkl").read_bytes())
    assert glm.converged and "pm25_mean" in glm.params.index
    metriques = pd.read_csv(dossier / "baseline_metrics.csv")
    assert metriques.shape == (2, 5)
    journal = [
        json.loads(ligne)
        for ligne in (tmp_path / "logs" / bl.JOURNAL_NOM).read_text(encoding="utf-8").splitlines()
    ]
    assert journal[-1]["glm_converge"] is True


def test_idempotence(tmp_path, config):
    preparer(tmp_path)
    bl.executer(config, racine=tmp_path)
    premiere = (tmp_path / "models" / "baseline_metrics.csv").read_bytes()
    bl.executer(config, racine=tmp_path)
    assert (tmp_path / "models" / "baseline_metrics.csv").read_bytes() == premiere


def test_entrees_absentes_ou_incompletes(tmp_path, config):
    assert bl.executer(config, racine=tmp_path) == 1
    with pytest.raises(bl.ErreurReference, match="colonnes absentes"):
        bl.evaluer(TRAIN.drop(columns="humidity_mean"), TEST)
    dossier = tmp_path / "data" / bl.JEUX_RELATIFS
    dossier.mkdir(parents=True)
    TRAIN.drop(columns="o3_mean").to_csv(dossier / "train.csv", index=False)
    TEST.to_csv(dossier / "test.csv", index=False)
    assert bl.executer(config, racine=tmp_path) == 1
    assert bl.main(["--config", str(tmp_path / "absente.yaml")]) == 2
