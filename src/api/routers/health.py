"""Point de santé de l'API."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/v1", tags=["health"])


async def health() -> dict:
    return {"status": "ok", "version": "1.0.0"}


router.add_api_route("/health", health, methods=["GET"])
