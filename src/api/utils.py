"""Préparation des variables, partagée par la prédiction et l'explication."""

from __future__ import annotations

from src.services.features import prepare_features as _prepare


def prepare_features(departement, semaine, overrides, con, variables=None):
    """Une ligne de variables, dans l'ordre attendu par le modèle."""
    return _prepare(departement, semaine, overrides, con, variables)
