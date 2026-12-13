"""GET /v1/data (PULMO-050)."""

import time
from unittest.mock import MagicMock

import duckdb
import pytest
from pydantic import ValidationError

from src.api.main import app
from src.api.schemas import DataQuery
from src.services.data import requete_lignes

BASE = "/v1/data?start_week=2024-W01&end_week=2024-W12"


def test_serie_paris(client):
    reponse = client.get(f"{BASE}&departement=75&limit=10")
    assert reponse.status_code == 200
    corps = reponse.json()
    assert len(corps) == 10
    assert reponse.headers["X-Total-Count"] == "12"
    assert 'rel="next"' in reponse.headers["Link"]
    assert corps[0]["departement"] == 75
    assert corps[0]["semaine"] == "2024-W01"
    assert corps[0]["pm25"] == pytest.approx(11.0)


def test_filtre_departement(client):
    reponse = client.get(f"{BASE}&departement=77&limit=10")
    assert reponse.status_code == 200
    assert reponse.headers["X-Total-Count"] == "3"
    assert all(ligne["departement"] == 77 for ligne in reponse.json())
    assert "Link" not in reponse.headers


def test_pagination(client):
    reponse = client.get(f"{BASE}&departement=75&limit=10&offset=10")
    assert reponse.status_code == 200
    assert len(reponse.json()) == 2
    assert 'rel="prev"' in reponse.headers["Link"]
    assert 'rel="next"' not in reponse.headers["Link"]


def test_sous_ensemble_de_variables(client):
    reponse = client.get(f"{BASE}&departement=75&variables=pm25&variables=ira&limit=1")
    assert reponse.status_code == 200
    ligne = reponse.json()[0]
    assert set(ligne) == {"semaine", "departement", "pm25", "ira"}


def test_parametres_invalides(client):
    assert client.get("/v1/data?start_week=2024-W10&end_week=2024-W01").status_code == 422
    assert client.get(f"{BASE}&variables=secret").status_code == 422
    assert client.get(f"{BASE}&departement=99").status_code == 422
    assert client.get(f"{BASE}&limit=6000").status_code == 422
    assert client.get("/v1/data?start_week=2024-W01;drop&end_week=2024-W02").status_code == 422


def test_injection_sql(client):
    sql = requete_lignes(["pm25"], True)
    assert "DROP" not in sql
    assert sql.count("?") == 5
    malveillant = client.get(f"{BASE}&variables=pm25;drop%20table%20features")
    assert malveillant.status_code == 422
    encore = client.get(f"{BASE}&departement=75&limit=1")
    assert encore.status_code == 200
    assert encore.json()[0]["pm25"] == pytest.approx(11.0)


def test_erreur_duckdb(client):
    faux = MagicMock()
    faux.execute.side_effect = duckdb.Error("boom")
    app.state.connexion = faux
    assert client.get(BASE).status_code == 500


def test_latence(client):
    debut = time.perf_counter()
    assert client.get(f"{BASE}&limit=10").status_code == 200
    assert time.perf_counter() - debut < 1


def test_schema_variables_vides():
    with pytest.raises(ValidationError):
        DataQuery(start_week="2024-W01", end_week="2024-W02", variables=[])
    with pytest.raises(ValidationError):
        DataQuery(start_week="2024-W01", end_week="2024-W02", variables=["pm25", "pm25"])
