"""Tests d'intégration simulés de POST /v1/predict (PULMO-060)."""

import time

from src.api.main import app
from src.api.schemas import PredictionResponse

CORPS = {"departement": 75, "semaine": "2025-W10"}


def test_post_valide(client):
    assert client.post("/v1/predict", json=CORPS).status_code == 200


def test_schema(client):
    corps = client.post("/v1/predict", json=CORPS).json()
    PredictionResponse.model_validate(corps)


def test_prediction_dans_la_plage(client):
    taux = client.post("/v1/predict", json=CORPS).json()["taux_predit"]
    assert 0 <= taux <= 5000


def test_ordre_des_bornes(client):
    corps = client.post("/v1/predict", json=CORPS).json()
    bornes = corps["intervalle_prediction_90"]
    assert bornes["lower"] <= corps["taux_predit"] <= bornes["upper"]


def test_departement_invalide(client):
    assert client.post("/v1/predict", json={"departement": 76, "semaine": "2025-W10"}).status_code == 422


def test_semaine_invalide(client):
    assert client.post("/v1/predict", json={"departement": 75, "semaine": "nimp"}).status_code == 422


def test_pollution_negative(client):
    assert client.post("/v1/predict", json={**CORPS, "no2": -5}).status_code == 422


def test_erreur_modele(client):
    app.state.xgboost_model.predict.side_effect = RuntimeError("modèle")
    assert client.post("/v1/predict", json=CORPS).status_code == 500


def test_latence(client):
    debut = time.perf_counter()
    assert client.post("/v1/predict", json=CORPS).status_code == 200
    assert time.perf_counter() - debut < 1


def test_service_indisponible(client):
    app.state.pret = False
    assert client.post("/v1/predict", json=CORPS).status_code == 503
