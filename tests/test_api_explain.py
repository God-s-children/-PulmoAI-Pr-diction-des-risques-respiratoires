"""Tests d'intégration simulés de GET /v1/explain (PULMO-060)."""

import time

from src.api.main import app
from src.api.schemas import ExplainResponse

URL = "/v1/explain?departement=75&semaine=2024-W10"


def test_get_valide(client):
    assert client.get(URL).status_code == 200


def test_schema(client):
    ExplainResponse.model_validate(client.get(URL).json())


def test_shap_non_vide(client):
    assert client.get(URL).json()["shap_values"]


def test_dix_contributions(client):
    assert len(client.get(URL).json()["top_contributors"]) == 10


def test_departement_invalide(client):
    assert client.get("/v1/explain?departement=76&semaine=2024-W10").status_code == 422


def test_erreur_explicateur(client):
    app.state.shap_explainer.shap_values.side_effect = RuntimeError("shap")
    assert client.get(URL).status_code == 500


def test_latence(client):
    debut = time.perf_counter()
    assert client.get(URL).status_code == 200
    assert time.perf_counter() - debut < 2


def test_service_indisponible(client):
    app.state.pret = False
    assert client.get(URL).status_code == 503
