"""Contributions SHAP d'une prédiction (PULMO-078, règles de PULMO-051).

prediction et les valeurs SHAP sont sur l'échelle du modèle, log(taux + 1).
Pour une ligne, valeur de base + somme des valeurs SHAP = prédiction du modèle.
"""

from __future__ import annotations

import math

import numpy as np

from src.services import models as depot
from src.services.features import prepare_features, valider_contexte


def _vecteur(brut, taille: int) -> np.ndarray:
    if hasattr(brut, "values") and not isinstance(brut, np.ndarray):
        brut = brut.values
    if isinstance(brut, list):
        brut = brut[0]
    valeurs = np.asarray(brut, dtype=float)
    if valeurs.ndim == 2:
        valeurs = valeurs[0]
    if valeurs.shape != (taille,):
        raise ValueError(f"forme inattendue des valeurs SHAP : {valeurs.shape}")
    return valeurs


def _nombre(valeur) -> float | None:
    try:
        nombre = float(valeur)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(nombre):
        return None
    return nombre


def explain(departement, semaine, overrides=None, artefacts=None) -> dict:
    """Valeurs SHAP, valeur de base, prédiction brute et 10 plus fortes contributions."""
    dept, sem, scenario = valider_contexte(departement, semaine, overrides)
    art = artefacts if artefacts is not None else depot.load_artifacts()
    x = prepare_features(dept, sem, scenario, art.connexion, art.variables)
    # shap_values renvoie une matrice (lignes × variables) : la première ligne est celle de x.
    valeurs = _vecteur(art.explicateur.shap_values(x), len(art.variables))
    base = float(np.ravel(art.explicateur.expected_value)[0])
    prediction = float(art.modele.predict(x)[0])
    contributions = []
    for i, nom in enumerate(art.variables):
        contributions.append(
            {
                "feature": nom,
                "shap_value": float(valeurs[i]),
                "feature_value": _nombre(x.iloc[0, i]),
            }
        )
    contributions.sort(key=lambda c: (-abs(c["shap_value"]), c["feature"]))
    return {
        "departement": int(dept),
        "semaine": sem,
        "shap_values": {c["feature"]: c["shap_value"] for c in contributions},
        "expected_value": base,
        "prediction": prediction,
        "top_contributors": contributions[:10],
    }
