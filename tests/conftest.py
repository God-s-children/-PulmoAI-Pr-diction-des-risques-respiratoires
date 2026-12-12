"""Outils communs des tests.

Les tickets PULMO-057 et PULMO-058 mesurent la couverture d'un dossier entier
avec quelques fichiers. Les autres scripts ont déjà leurs tests ; on les ajoute
à la collecte quand cette mesure est lancée.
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
COMPLEMENT_TRAITEMENT = (
    "test_pollution.py",
    "test_meteo.py",
    "test_pollen.py",
    "test_covid_indicator.py",
)
FICHIERS_TRAITEMENT = (
    "test_clean_oscour.py",
    "test_merge_data.py",
    "test_feature_engineering.py",
)
CAMPAGNES = (
    ("src/ingestion", FICHIERS_TICKET, COMPLEMENT_INGESTION),
    ("src/processing", FICHIERS_TRAITEMENT, COMPLEMENT_TRAITEMENT),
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


def _mesure(config, dossier_source: str) -> bool:
    sources = getattr(config.option, "cov_source", None) or []
    return any(str(s).replace("\\", "/").rstrip("/").endswith(dossier_source) for s in sources)


@pytest.hookimpl(tryfirst=True)
def pytest_collection(session):
    """Complète la collecte des tickets 057 et 058 sans changer un pytest lancé sur tout le dépôt."""
    config = session.config
    if getattr(config, "_pulmo_complet", False):
        return
    config._pulmo_complet = True
    args = [str(a).replace("\\", "/") for a in config.invocation_params.args]
    texte = " ".join(args)
    if not isinstance(config.args, list):
        config.args = list(config.args)
    deja = " ".join(str(a).replace("\\", "/") for a in config.args)
    dossier = Path(__file__).parent
    for source, declencheurs, complement in CAMPAGNES:
        if not _mesure(config, source) or not any(nom in texte for nom in declencheurs):
            continue
        for nom in complement:
            if nom not in deja:
                config.args.append(str(dossier / nom))
                deja = f"{deja} {nom}"
