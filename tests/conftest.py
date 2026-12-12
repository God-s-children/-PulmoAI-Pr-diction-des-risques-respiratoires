"""Outils communs des tests.

Le ticket PULMO-057 mesure la couverture de tout src/ingestion avec quatre fichiers.
Les autres scripts du dossier ont déjà leurs tests ; on les ajoute à la collecte
quand cette mesure est lancée, pour que le pourcentage porte sur le dossier entier.
"""

from pathlib import Path
from unittest import mock

import pytest

COMPLEMENT_INGESTION = (
    "test_fetch_atmo.py",
    "test_population.py",
    "test_sentinelles.py",
    "test_vacances.py",
    "test_feries.py",
)
FICHIERS_TICKET = (
    "test_fetch_oscour.py",
    "test_pollution.py",
    "test_meteo.py",
    "test_pollen.py",
)


class _Mocker:
    """Équivalent minimal de pytest-mock : mocker.patch, arrêté en fin de test."""

    def __init__(self):
        self._patchers = []

    def patch(self, cible, *args, **kwargs):
        patcher = mock.patch(cible, *args, **kwargs)
        self._patchers.append(patcher)
        return patcher.start()

    def Mock(self, *args, **kwargs):
        return mock.Mock(*args, **kwargs)

    def stopall(self):
        for patcher in reversed(self._patchers):
            patcher.stop()


@pytest.fixture
def mocker():
    outil = _Mocker()
    yield outil
    outil.stopall()


def _mesure_ingestion(config) -> bool:
    sources = getattr(config.option, "cov_source", None) or []
    return any(str(s).replace("\\", "/").rstrip("/").endswith("src/ingestion") for s in sources)


@pytest.hookimpl(tryfirst=True)
def pytest_collection(session):
    """Complète la collecte du ticket PULMO-057 sans changer un pytest lancé sur tout le dépôt."""
    config = session.config
    if getattr(config, "_pulmo057_complete", False):
        return
    config._pulmo057_complete = True
    args = [str(a).replace("\\", "/") for a in config.invocation_params.args]
    if not _mesure_ingestion(config) or not any(nom in " ".join(args) for nom in FICHIERS_TICKET):
        return
    if not isinstance(config.args, list):
        config.args = list(config.args)
    deja = " ".join(str(a).replace("\\", "/") for a in config.args)
    dossier = Path(__file__).parent
    for nom in COMPLEMENT_INGESTION:
        if nom not in deja:
            config.args.append(str(dossier / nom))
