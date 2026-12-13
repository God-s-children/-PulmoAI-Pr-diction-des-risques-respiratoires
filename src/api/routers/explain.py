"""GET /v1/explain."""

from __future__ import annotations

import time
from typing import Annotated

from fastapi import APIRouter, Query, Request
from pydantic import ValidationError

from src.api.http import JOURNAL, exiger_modeles, refus_validation, traduire
from src.api.schemas import ExplainResponse, PredictionRequest
from src.services.explain import explain as expliquer

router = APIRouter(prefix="/v1", tags=["explain"])


@router.get("/explain", response_model=ExplainResponse)
async def explain(
    request: Request,
    departement: Annotated[int, Query()],
    semaine: Annotated[str, Query()],
    pm25: Annotated[float | None, Query()] = None,
    no2: Annotated[float | None, Query()] = None,
    o3: Annotated[float | None, Query()] = None,
    temperature: Annotated[float | None, Query()] = None,
    humidity: Annotated[float | None, Query()] = None,
) -> dict:
    try:
        demande = PredictionRequest(
            departement=departement,
            semaine=semaine,
            pm25=pm25,
            no2=no2,
            o3=o3,
            temperature=temperature,
            humidity=humidity,
        )
    except ValidationError as exc:
        raise refus_validation(exc) from exc
    art = exiger_modeles(request.app)
    debut = time.perf_counter()
    try:
        resultat = expliquer(demande.departement, demande.semaine, demande.scenario(), art)
    except Exception as exc:
        raise traduire(exc) from exc
    JOURNAL.info(
        "shap departement=%s semaine=%s duree_ms=%.1f",
        demande.departement,
        demande.semaine,
        (time.perf_counter() - debut) * 1000,
    )
    return resultat
