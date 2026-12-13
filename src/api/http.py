"""Traduction des erreurs métier et journal des requêtes HTTP."""

from __future__ import annotations

import logging
import time

from fastapi import HTTPException
from pydantic import ValidationError

from src.services import DonneesIndisponibles, ParametreInvalide
from src.services.models import Artefacts

JOURNAL = logging.getLogger("pulmoai.api")


def exiger_modeles(app) -> Artefacts:
    if not getattr(app.state, "pret", False):
        raise HTTPException(status_code=503, detail="modèles non chargés")
    return Artefacts(
        modele=app.state.xgboost_model,
        quantiles=app.state.quantiles,
        explicateur=app.state.shap_explainer,
        variables=list(app.state.variables),
        connexion=app.state.connexion,
    )


def refus_validation(exc: ValidationError) -> HTTPException:
    return HTTPException(status_code=422, detail=[str(err["msg"]) for err in exc.errors()])


def traduire(exc: Exception) -> HTTPException:
    if isinstance(exc, ParametreInvalide):
        return HTTPException(status_code=422, detail=str(exc))
    if isinstance(exc, DonneesIndisponibles):
        texte = str(exc)
        if texte.startswith(("pas d'historique", "historique trop court")):
            return HTTPException(status_code=404, detail=texte)
        JOURNAL.exception("lecture interrompue")
        return HTTPException(status_code=500, detail="lecture des données impossible")
    JOURNAL.exception("requête interrompue")
    return HTTPException(status_code=500, detail="erreur interne")


def entete_lien(url, total: int, limit: int, offset: int) -> str | None:
    liens = []
    if offset > 0:
        precedent = max(offset - limit, 0)
        liens.append(f'<{url.include_query_params(offset=precedent)}>; rel="prev"')
    if offset + limit < total:
        liens.append(f'<{url.include_query_params(offset=offset + limit)}>; rel="next"')
    if not liens:
        return None
    return ", ".join(liens)


class JournalRequetes:
    """Enregistre méthode, chemin, code et durée de chaque requête."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        debut = time.perf_counter()
        code = 500

        async def envoyer(message):
            nonlocal code
            if message["type"] == "http.response.start":
                code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, envoyer)
        finally:
            duree_ms = (time.perf_counter() - debut) * 1000
            JOURNAL.info("%s %s %s %.1fms", scope.get("method"), scope.get("path"), code, duree_ms)
