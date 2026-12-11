"""Journal au format JSON Lines commun aux scripts du pipeline."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class Journal:
    """Écrit un objet JSON par ligne avec horodatage, niveau, message et compteurs."""

    def __init__(self, chemin: Path, horloge: Callable[[], float] = time.monotonic):
        self.chemin = chemin
        self.horloge = horloge
        self.debut = horloge()
        self.nb_lignes_downloaded = 0
        chemin.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, niveau: str, message: str, **details: Any) -> None:
        enregistrement = {
            "horodatage": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "niveau": niveau,
            "message": message,
            "nb_lignes_downloaded": self.nb_lignes_downloaded,
            "duree_secondes": round(self.horloge() - self.debut, 3),
            **details,
        }
        with self.chemin.open("a", encoding="utf-8") as fichier:
            fichier.write(json.dumps(enregistrement, ensure_ascii=False) + "\n")
