"""Squelette FastAPI (PULMO-048)."""

import asyncio
import logging

from fastapi.testclient import TestClient

from src.api.http import JournalRequetes
from src.api.main import app, charger
from src.services import DonneesIndisponibles
from src.services.models import Artefacts


def test_metadonnees():
    assert app.title == "PulmoAI API"
    assert app.version == "1.0.0"
    assert app.description == "Prédiction du risque respiratoire en Île-de-France"
    assert app.contact["email"] == "kouroumaelisee@gmail.com"


def test_routeurs_enregistres():
    chemins = set(app.openapi()["paths"])
    assert "/health" in chemins
    assert "/v1/health" in chemins
    assert "/v1/predict" in chemins
    assert "/v1/data" in chemins
    assert "/v1/explain" in chemins


def test_sante_cors_et_docs(client):
    sante = client.get("/health")
    assert sante.status_code == 200
    assert sante.json() == {"status": "ok", "version": "1.0.0"}
    cors = client.get("/health", headers={"Origin": "http://exemple.fr"})
    assert cors.headers["access-control-allow-origin"] == "*"
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    assert schema.json()["info"]["title"] == "PulmoAI API"


def test_journal_duree(client, caplog):
    caplog.set_level(logging.INFO, logger="pulmoai.api")
    assert client.get("/v1/health").status_code == 200
    assert any("/v1/health" in rec.message and "200" in rec.message for rec in caplog.records)


def test_middleware_ignore_le_hors_http():
    vu = {}

    async def suite(scope, receive, send):
        vu["oui"] = scope["type"]

    async def lancer():
        await JournalRequetes(suite)({"type": "lifespan"}, None, None)

    asyncio.run(lancer())
    assert vu["oui"] == "lifespan"


def test_charger_reussit(monkeypatch):
    art = Artefacts(
        modele=object(),
        quantiles={},
        explicateur=object(),
        variables=["f00"],
        connexion=object(),
    )
    monkeypatch.setattr("src.api.main.load_artifacts", lambda: art)
    charger(app)
    assert app.state.pret is True
    assert app.state.xgboost_model is art.modele
    assert app.state.chargement_s >= 0


def test_charger_echec(monkeypatch):
    def echec():
        raise DonneesIndisponibles("base absente")

    monkeypatch.setattr("src.api.main.load_artifacts", echec)
    charger(app)
    assert app.state.pret is False


def test_sante_sans_modeles(monkeypatch):
    def echec(application):
        application.state.pret = False

    monkeypatch.setattr("src.api.main.charger", echec)
    with TestClient(app) as outil:
        assert outil.get("/health").status_code == 200
        assert outil.post("/v1/predict", json={"departement": 75, "semaine": "2025-W10"}).status_code == 503
