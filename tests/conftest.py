"""Outils communs des tests.

Les tickets PULMO-057, PULMO-058 et PULMO-059 mesurent la couverture d'un dossier
entier avec quelques fichiers. Les autres scripts ont déjà leurs tests ; on les
ajoute à la collecte quand cette mesure est lancée.
"""

from datetime import date
from pathlib import Path
from unittest import mock
from unittest.mock import MagicMock

import duckdb
import numpy as np
import pandas as pd
import pytest

COMPLEMENT_INGESTION = (
    "test_fetch_atmo.py",
    "test_population.py",
    "test_sentinelles.py",
    "test_vacances.py",
    "test_feries.py",
)
FICHIERS_TICKET = (
    "test_fetch_oscour.py",
    "test_pollution.py",
    "test_meteo.py",
    "test_pollen.py",
)
COMPLEMENT_TRAITEMENT = (
    "test_pollution.py",
    "test_meteo.py",
    "test_pollen.py",
    "test_covid_indicator.py",
)
FICHIERS_TRAITEMENT = (
    "test_clean_oscour.py",
    "test_merge_data.py",
    "test_feature_engineering.py",
)
COMPLEMENT_MODELES = (
    "test_xgboost_baseline.py",
    "test_baselines.py",
    "test_split_data.py",
    "test_prepare_dlnm.py",
    "test_optimize_xgboost.py",
    "test_evaluate_xgboost.py",
    "test_export_model.py",
    "test_compute_shap.py",
    "test_visualize_shap.py",
    "test_xgboost_quantiles.py",
    "test_conformal_prediction.py",
    "test_evaluate_uncertainty.py",
    "test_validate_spatial.py",
)
FICHIERS_MODELES = (
    "test_xgboost_model.py",
    "test_quantile_models.py",
    "test_shap_explainer.py",
)
CAMPAGNES = (
    ("src/ingestion", FICHIERS_TICKET, COMPLEMENT_INGESTION),
    ("src/processing", FICHIERS_TRAITEMENT, COMPLEMENT_TRAITEMENT),
    ("src/models", FICHIERS_MODELES, COMPLEMENT_MODELES),
)


class _Mocker:
    """Équivalent minimal de pytest-mock : mocker.patch, arrêté en fin de test."""

    def __init__(self):
        self._patchers = []

    def patch(self, cible, *args, **kwargs):
        patcher = mock.patch(cible, *args, **kwargs)
        self._patchers.append(patcher)
        return patcher.start()

    def Mock(self, *args, **kwargs):
        return mock.Mock(*args, **kwargs)

    def stopall(self):
        for patcher in reversed(self._patchers):
            patcher.stop()


@pytest.fixture
def mocker():
    outil = _Mocker()
    yield outil
    outil.stopall()


def _mesure(config, dossier_source: str) -> bool:
    sources = getattr(config.option, "cov_source", None) or []
    return any(str(s).replace("\\", "/").rstrip("/").endswith(dossier_source) for s in sources)


@pytest.hookimpl(tryfirst=True)
def pytest_collection(session):
    """Complète la collecte des tickets 057 et 058 sans changer un pytest lancé sur tout le dépôt."""
    config = session.config
    if getattr(config, "_pulmo_complet", False):
        return
    config._pulmo_complet = True
    args = [str(a).replace("\\", "/") for a in config.invocation_params.args]
    texte = " ".join(args)
    if not isinstance(config.args, list):
        config.args = list(config.args)
    deja = " ".join(str(a).replace("\\", "/") for a in config.args)
    dossier = Path(__file__).parent
    for source, declencheurs, complement in CAMPAGNES:
        if not _mesure(config, source) or not any(nom in texte for nom in declencheurs):
            continue
        for nom in complement:
            if nom not in deja:
                config.args.append(str(dossier / nom))
                deja = f"{deja} {nom}"


VARIABLES_API = [f"f{i:02d}" for i in range(12)]
PREDICTION_API = float(np.log1p(500.0))


def _base_api() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute(
        """
        CREATE TABLE features (
            semaine DATE,
            semaine_iso VARCHAR,
            departement VARCHAR,
            taux_asthme DOUBLE,
            pm25_mean DOUBLE,
            no2_mean DOUBLE,
            o3_mean DOUBLE,
            pollen_total DOUBLE,
            temperature_mean DOUBLE,
            humidity_mean DOUBLE,
            ira_lag0 DOUBLE,
            vacances DOUBLE
        )
        """
    )
    lignes = []
    for departement, n_semaines in (("75", 12), ("77", 3)):
        for numero in range(1, n_semaines + 1):
            lignes.append(
                (
                    date.fromisocalendar(2024, numero, 1),
                    f"2024-W{numero:02d}",
                    departement,
                    100.0 + numero,
                    10.0 + numero,
                    20.0,
                    30.0,
                    1.0,
                    8.0,
                    70.0,
                    40.0,
                    0.0,
                )
            )
    con.executemany("INSERT INTO features VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", lignes)
    return con


def _shap_api(n: int) -> np.ndarray:
    base = np.linspace(0.4, 0.05, n)
    return base * ((PREDICTION_API - 1.0) / base.sum())


@pytest.fixture
def mock_models(monkeypatch):
    """Remplace le chargement des modèles par des objets en mémoire."""
    valeurs = _shap_api(len(VARIABLES_API))
    cadre = pd.DataFrame([[0.1] * len(VARIABLES_API)], columns=VARIABLES_API)
    connexion = _base_api()
    explicateur = MagicMock()
    explicateur.expected_value = 1.0
    explicateur.shap_values.return_value = np.array([valeurs])

    def installer(application):
        application.state.pret = True
        application.state.xgboost_model = MagicMock()
        application.state.xgboost_model.predict.return_value = np.array([PREDICTION_API])
        application.state.quantiles = {
            "q05": MagicMock(),
            "q50": MagicMock(),
            "q95": MagicMock(),
        }
        application.state.quantiles["q05"].predict.return_value = np.array([np.log1p(400.0)])
        application.state.quantiles["q95"].predict.return_value = np.array([np.log1p(700.0)])
        application.state.quantiles["q50"].predict.return_value = np.array([PREDICTION_API])
        application.state.shap_explainer = explicateur
        application.state.variables = list(VARIABLES_API)
        application.state.connexion = connexion
        application.state.chargement_s = 0.0

    monkeypatch.setattr("src.api.main.charger", installer)
    monkeypatch.setattr("src.services.prediction.prepare_features", lambda *args, **kwargs: cadre)
    monkeypatch.setattr("src.services.explain.prepare_features", lambda *args, **kwargs: cadre)
    return installer


@pytest.fixture
def client(mock_models):
    from fastapi.testclient import TestClient

    from src.api.main import app

    with TestClient(app) as outil:
        yield outil
