"""Prédiction du taux d'asthme et intervalle à 90 % (PULMO-078, règles de PULMO-049).

La valeur centrale vient du modèle principal. Les bornes viennent des quantiles 5 % et 95 %.
Les trois prédictions sont sur log(taux + 1) : le taux est exp(y) - 1, et une valeur négative
est ramenée à 0. Le taux central n'est pas remplacé par un quantile : si une borne le croise,
elle est ramenée de l'autre côté pour que lower <= taux_predit <= upper.
"""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np

from src.services import models as depot
from src.services.features import prepare_features, valider_contexte


def taux_depuis_log(y_log: float) -> float:
    valeur = float(np.exp(y_log) - 1.0)
    if not np.isfinite(valeur) or valeur < 0:
        return 0.0
    return valeur


def predict(departement, semaine, overrides=None, artefacts=None) -> dict:
    """Taux pour 100 000 passages, intervalle de prédiction à 90 % et indicateur de scénario."""
    dept, sem, scenario = valider_contexte(departement, semaine, overrides)
    art = artefacts if artefacts is not None else depot.load_artifacts()
    x = prepare_features(dept, sem, scenario, art.connexion, art.variables)
    centre = taux_depuis_log(float(art.modele.predict(x)[0]))
    bas = taux_depuis_log(float(art.quantiles["q05"].predict(x)[0]))
    haut = taux_depuis_log(float(art.quantiles["q95"].predict(x)[0]))
    return {
        "departement": int(dept),
        "semaine": sem,
        "taux_predit": centre,
        "intervalle_prediction_90": {"lower": min(bas, centre), "upper": max(haut, centre)},
        "scenario": scenario is not None,
        "timestamp_prediction": datetime.now(UTC).isoformat(timespec="seconds"),
    }
