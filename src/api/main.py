"""Application FastAPI (PULMO-048)."""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from strawberry.fastapi import GraphQLRouter

from src.api.graphql.schema import schema
from src.api.http import JOURNAL, JournalRequetes
from src.api.routers.data import router as data_router
from src.api.routers.explain import router as explain_router
from src.api.routers.health import health
from src.api.routers.health import router as health_router
from src.api.routers.predict import router as predict_router
from src.services import DonneesIndisponibles
from src.services.models import load_artifacts

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)


def charger(app: FastAPI) -> None:
    """Charge les modèles une fois. Un échec laisse l'API répondre 503, pas 500 au démarrage."""
    debut = time.perf_counter()
    try:
        art = load_artifacts()
    except (DonneesIndisponibles, OSError):
        JOURNAL.exception("chargement des modèles impossible")
        app.state.pret = False
        app.state.chargement_s = time.perf_counter() - debut
        return
    app.state.pret = True
    app.state.xgboost_model = art.modele
    app.state.quantiles = art.quantiles
    app.state.shap_explainer = art.explicateur
    app.state.variables = art.variables
    app.state.connexion = art.connexion
    app.state.chargement_s = time.perf_counter() - debut


@asynccontextmanager
async def duree_de_vie(app: FastAPI):
    charger(app)
    yield


app = FastAPI(
    title="PulmoAI API",
    version="1.0.0",
    description="Prédiction du risque respiratoire en Île-de-France",
    contact={"name": "Néma Elisée Kourouma", "email": "kouroumaelisee@gmail.com"},
    lifespan=duree_de_vie,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(JournalRequetes)
app.include_router(predict_router)
app.include_router(data_router)
app.include_router(explain_router)
app.include_router(health_router)
app.include_router(GraphQLRouter(schema), prefix="/graphql")


@app.get("/health")
async def sante() -> dict:
    return await health()
