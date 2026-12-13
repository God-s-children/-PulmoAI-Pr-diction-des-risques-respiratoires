"""Tests d'intégration simulés de GET /v1/data (PULMO-060)."""

from unittest.mock import MagicMock

import duckdb

from src.api.main import app
from src.api.schemas import DataPoint

BASE = "/v1/data?start_week=2024-W01&end_week=2024-W12"


def test_get_valide(client):
    assert client.get(BASE).status_code == 200


def test_schema(client):
    for ligne in client.get(f"{BASE}&limit=2").json():
        DataPoint.model_validate(ligne)


def test_filtre_departement(client):
    corps = client.get(f"{BASE}&departement=77").json()
    assert corps
    assert {ligne["departement"] for ligne in corps} == {77}


def test_filtre_semaines(client):
    corps = client.get("/v1/data?start_week=2024-W01&end_week=2024-W02&departement=75").json()
    assert [ligne["semaine"] for ligne in corps] == ["2024-W01", "2024-W02"]


def test_pagination(client):
    page = client.get(f"{BASE}&departement=75&limit=5&offset=5")
    assert page.status_code == 200
    assert len(page.json()) == 5
    assert page.headers["X-Total-Count"] == "12"


def test_semaines_inversees(client):
    assert client.get("/v1/data?start_week=2024-W12&end_week=2024-W01").status_code == 422


def test_variables_invalides(client):
    assert client.get(f"{BASE}&variables=inconnu").status_code == 422


def test_erreur_duckdb(client):
    faux = MagicMock()
    faux.execute.side_effect = duckdb.Error("boom")
    app.state.connexion = faux
    assert client.get(BASE).status_code == 500
