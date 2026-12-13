"""Interface GraphQL en parallèle du REST (PULMO-076)."""

import asyncio

import pytest
from fastapi import FastAPI

from src.api.graphql.schema import schema, signaler_fin_ingestion
from src.api.http import exiger_modeles

REQUETE = """
query {
  getPrediction(departement: 75, semaine: "2024-W10") {
    departement
    semaine
    taux_predit
    scenario
    intervalle_prediction_90 { lower upper }
  }
}
"""


def test_introspection(client):
    requete = "{ __schema { types { name } } }"
    noms = {t["name"] for t in client.post("/graphql", json={"query": requete}).json()["data"]["__schema"]["types"]}
    assert {"Prediction", "IntervallePrediction", "DataPoint", "Explanation", "DataFilters"} <= noms


def test_prediction_series_et_shap(client):
    prediction = client.post("/graphql", json={"query": REQUETE}).json()["data"]["getPrediction"]
    assert prediction["departement"] == 75
    assert prediction["semaine"] == "2024-W10"
    assert prediction["taux_predit"] == pytest.approx(500)
    assert prediction["scenario"] is False
    assert prediction["intervalle_prediction_90"]["lower"] <= 500
    assert prediction["intervalle_prediction_90"]["upper"] >= 500

    series = """
    query {
      listData(filters: {start_week: "2024-W01", end_week: "2024-W02", departement: 75}) {
        semaine
        departement
        pm25
      }
    }
    """
    points = client.post("/graphql", json={"query": series}).json()["data"]["listData"]
    assert [p["semaine"] for p in points] == ["2024-W01", "2024-W02"]
    assert points[0]["pm25"] == 11.0

    shap = """
    query {
      getExplanation(departement: 75, semaine: "2024-W10") {
        expected_value
        departement
      }
    }
    """
    explication = client.post("/graphql", json={"query": shap}).json()["data"]["getExplanation"]
    assert explication["expected_value"] == 1.0
    assert explication["departement"] == 75


def test_semaine_invalide(client):
    requete = 'query { getPrediction(departement: 75, semaine: "2024-W99") { taux_predit } }'
    corps = client.post("/graphql", json={"query": requete}).json()
    assert corps["data"] is None or corps["data"]["getPrediction"] is None
    assert "inexistante" in corps["errors"][0]["message"]


def test_mutation_refuse_sans_jeton(client, monkeypatch):
    monkeypatch.delenv("PULMOAI_INGESTION_TOKEN", raising=False)
    corps = client.post("/graphql", json={"query": "mutation { triggerIngestion }"}).json()
    assert corps["data"] is None
    assert any("authentification" in err["message"] for err in corps["errors"])


def test_mutation_accepte_le_jeton(client, monkeypatch):
    monkeypatch.setenv("PULMOAI_INGESTION_TOKEN", "jeton-test")
    corps = client.post(
        "/graphql",
        json={"query": "mutation { triggerIngestion }"},
        headers={"Authorization": "Bearer jeton-test"},
    ).json()
    assert corps["data"]["triggerIngestion"] is True


def test_modeles_non_charges(client):
    client.app.state.pret = False
    corps = client.post("/graphql", json={"query": REQUETE}).json()
    assert corps["data"] is None or corps["data"]["getPrediction"] is None
    assert "modèles non chargés" in corps["errors"][0]["message"]


def test_abonnement_apres_ingestion(mock_models):
    application = FastAPI()
    mock_models(application)
    art = exiger_modeles(application)

    async def scenario():
        agen = await schema.subscribe(
            'subscription { predictionUpdates(departement: 75) { taux_predit semaine } }'
        )
        attente = asyncio.create_task(anext(agen))
        await asyncio.sleep(0.05)
        signaler_fin_ingestion(75, "2024-W10", art)
        resultat = await asyncio.wait_for(attente, timeout=2)
        await agen.aclose()
        return resultat

    resultat = asyncio.run(scenario())
    assert resultat.errors is None
    assert resultat.data["predictionUpdates"]["taux_predit"] == pytest.approx(500)
    assert resultat.data["predictionUpdates"]["semaine"] == "2024-W10"
