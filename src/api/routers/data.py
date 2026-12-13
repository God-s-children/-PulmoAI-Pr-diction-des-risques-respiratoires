"""GET /v1/data."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, Request, Response
from pydantic import ValidationError

from src.api.http import entete_lien, exiger_modeles, refus_validation, traduire
from src.api.schemas import DataPoint, DataQuery
from src.services.data import VARIABLES_DEFAUT
from src.services.data import get_data as lire

router = APIRouter(prefix="/v1", tags=["data"])


@router.get("/data", response_model=list[DataPoint], response_model_exclude_none=True)
async def get_data(
    request: Request,
    response: Response,
    start_week: Annotated[str, Query()],
    end_week: Annotated[str, Query()],
    departement: Annotated[int | None, Query()] = None,
    variables: Annotated[list[str] | None, Query()] = None,
    limit: Annotated[int, Query()] = 1000,
    offset: Annotated[int, Query()] = 0,
) -> list:
    try:
        demande = DataQuery(
            departement=departement,
            start_week=start_week,
            end_week=end_week,
            variables=list(VARIABLES_DEFAUT) if variables is None else variables,
            limit=limit,
            offset=offset,
        )
    except ValidationError as exc:
        raise refus_validation(exc) from exc
    art = exiger_modeles(request.app)
    try:
        resultat = lire(
            demande.departement,
            demande.start_week,
            demande.end_week,
            demande.variables,
            demande.limit,
            demande.offset,
            art,
        )
    except Exception as exc:
        raise traduire(exc) from exc
    response.headers["X-Total-Count"] = str(resultat["total"])
    lien = entete_lien(request.url, resultat["total"], resultat["limit"], resultat["offset"])
    if lien is not None:
        response.headers["Link"] = lien
    return resultat["donnees"]
