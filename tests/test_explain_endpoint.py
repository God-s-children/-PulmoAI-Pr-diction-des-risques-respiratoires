"""GET /v1/explain (PULMO-051)."""

import time

import pytest

from src.api.main import app

URL = "/v1/explain?departement=75&semaine=2024-W10&pm25=25&no2=40&o3=50&temperature=12&humidity=70"


def test_reponse_valide(client):
    debut = time.perf_counter()
    reponse = client.get(URL)
    assert time.perf_counter() - debut < 2
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["shap_values"]
    assert len(corps["top_contributors"]) == 10
    assert isinstance(corps["expected_value"], float)
    absolus = [abs(item["shap_value"]) for item in corps["top_contributors"]]
    assert absolus == sorted(absolus, reverse=True)
    somme = corps["expected_value"] + sum(corps["shap_values"].values())
    assert somme == pytest.approx(corps["prediction"])


def test_parametres_invalides(client):
    assert client.get("/v1/explain?departement=99&semaine=2024-W10").status_code == 422
    assert client.get("/v1/explain?departement=75").status_code == 422
    assert client.get("/v1/explain?departement=75&semaine=2024-W10&pm25=-3").status_code == 422


def test_erreur_explicateur(client):
    app.state.shap_explainer.shap_values.side_effect = RuntimeError("shap")
    assert client.get(URL).status_code == 500


def test_modeles_absents(client):
    app.state.pret = False
    assert client.get(URL).status_code == 503
