"""Publication en mémoire des prédictions vers les abonnements."""

from __future__ import annotations

import asyncio

_files: dict[int, list[asyncio.Queue]] = {}


def abonner(departement: int) -> asyncio.Queue:
    file: asyncio.Queue = asyncio.Queue()
    _files.setdefault(departement, []).append(file)
    return file


def desabonner(departement: int, file: asyncio.Queue) -> None:
    files = _files.get(departement, [])
    if file in files:
        files.remove(file)
    if not files:
        _files.pop(departement, None)


def publier(departement: int, message) -> None:
    for file in list(_files.get(departement, ())):
        file.put_nowait(message)
