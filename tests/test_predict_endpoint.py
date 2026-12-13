"""POST /v1/predict (PULMO-049)."""

import time
from pathlib import Path

import pandas as pd
import pytest

from src.api.main import app
from src.api.utils import prepare_features
from src.services import DonneesIndisponibles
from src.services.models import load_artifacts, reinitialiser_cache

RACINE = Path(__file__).resolve().parents[1]
FICHIER = RACINE / "data" / "features" / "features.csv"
CORPS = {"departement": 75, "semaine": "2025-W10"}


def test_utils_delegue(monkeypatch):
    monkeypatch.setattr("src.api.utils._prepare", lambda *args, **kwargs: "ligne")
    assert prepare_features(75, "2025-W10", None, None) == "ligne"


def test_reponse_valide(client):
    debut = time.perf_counter()
    reponse = client.post("/v1/predict", json=CORPS)
    assert time.perf_counter() - debut < 1
    assert reponse.status_code == 200
    corps = reponse.json()
    assert set(corps) == {
        "departement",
        "semaine",
        "taux_predit",
        "intervalle_prediction_90",
        "scenario",
        "timestamp_prediction",
    }
    assert corps["scenario"] is False
    assert 0 <= corps["taux_predit"] <= 5000
    bornes = corps["intervalle_prediction_90"]
    assert bornes["lower"] <= corps["taux_predit"] <= bornes["upper"]


def test_scenario(client):
    corps = {**CORPS, "pm25": 25.0, "no2": 40.0, "o3": 50.0}
    reponse = client.post("/v1/predict", json=corps)
    assert reponse.status_code == 200
    assert reponse.json()["scenario"] is True


def test_idempotence(client):
    premier = client.post("/v1/predict", json=CORPS).json()
    second = client.post("/v1/predict", json=CORPS).json()
    assert premier["taux_predit"] == second["taux_predit"]
    assert premier["intervalle_prediction_90"] == second["intervalle_prediction_90"]
    assert premier["scenario"] == second["scenario"] is False


def test_corps_invalide(client):
    assert client.post("/v1/predict", json={"departement": 76, "semaine": "2025-W10"}).status_code == 422
    assert client.post("/v1/predict", json={"departement": 75, "semaine": "2025-10"}).status_code == 422
    assert client.post("/v1/predict", json={**CORPS, "pm25": -1}).status_code == 422
    assert client.post("/v1/predict", json={**CORPS, "humidity": 140}).status_code == 422
    assert client.post("/v1/predict", json={"departement": 75, "semaine": "2024-W99"}).status_code == 422


def test_historique_absent(client, monkeypatch):
    def absent(*args, **kwargs):
        raise DonneesIndisponibles("pas d'historique pour le 75 en 2010-W01")

    monkeypatch.setattr("src.services.prediction.prepare_features", absent)
    reponse = client.post("/v1/predict", json={"departement": 75, "semaine": "2010-W01"})
    assert reponse.status_code == 404
    assert "historique" in reponse.json()["detail"]


def test_erreur_modele(client):
    app.state.xgboost_model.predict.side_effect = RuntimeError("modèle")
    assert client.post("/v1/predict", json=CORPS).status_code == 500


def test_modeles_absents(client):
    app.state.pret = False
    assert client.post("/v1/predict", json=CORPS).status_code == 503


@pytest.mark.skipif(not FICHIER.is_file(), reason="features.csv absent")
def test_egalite_features_csv():
    reinitialiser_cache()
    art = load_artifacts()
    obtenu = prepare_features(75, "2025-W10", None, art.connexion)
    csv = pd.read_csv(FICHIER, dtype={"departement": str, "semaine": str})
    ligne = csv[(csv["departement"] == "75") & (csv["semaine"] == "2025-W10")]
    assert len(ligne) == 1
    assert list(obtenu.columns) == art.variables
    for colonne in art.variables:
        if colonne.startswith("dep_"):
            assert obtenu[colonne].iloc[0] == (1.0 if colonne == "dep_75" else 0.0)
            continue
        attendu = ligne[colonne].iloc[0]
        valeur = obtenu[colonne].iloc[0]
        if pd.isna(attendu):
            assert pd.isna(valeur)
        else:
            assert float(valeur) == pytest.approx(float(attendu), abs=1e-3, rel=1e-4)
