"""POST /v1/predict."""

from __future__ import annotations

from fastapi import APIRouter, Request

from src.api.http import exiger_modeles, traduire
from src.api.schemas import PredictionRequest, PredictionResponse
from src.services.prediction import predict as predire

router = APIRouter(prefix="/v1", tags=["predict"])


@router.post("/predict", response_model=PredictionResponse)
async def predict(demande: PredictionRequest, request: Request) -> dict:
    art = exiger_modeles(request.app)
    try:
        return predire(demande.departement, demande.semaine, demande.scenario(), art)
    except Exception as exc:
        raise traduire(exc) from exc
