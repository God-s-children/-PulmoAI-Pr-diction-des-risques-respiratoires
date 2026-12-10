"""Vérifie que l'environnement Python de PulmoAI est conforme (ticket PULMO-002)."""
import re
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent


def test_version_python_minimale():
    assert sys.version_info >= (3, 11), f"Python 3.11 ou supérieur requis, trouvé {sys.version}"


@pytest.mark.parametrize("module", ["pandas", "requests", "yaml", "pytest", "pytest_cov"])
def test_modules_principaux_importables(module):
    __import__(module)


def test_requirements_epingles():
    lignes = [
        ligne.strip()
        for ligne in (RACINE / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if ligne.strip() and not ligne.startswith("#")
    ]
    assert len(lignes) >= 10
    for ligne in lignes:
        assert re.fullmatch(r"[A-Za-z0-9_.\-]+==[A-Za-z0-9_.\-]+", ligne), ligne
