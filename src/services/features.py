"""Reconstruction des variables du modèle à partir de l'historique DuckDB (PULMO-078).

prepare_features lit les semaines du département jusqu'à la semaine demandée, remplace
éventuellement les expositions de cette semaine par un scénario, puis calcule les mêmes
retards, moyennes mobiles et variables cycliques que src/processing/feature_engineering.py.
La ligne renvoyée a exactement les colonnes des métadonnées du modèle, dans le même ordre.
"""

from __future__ import annotations

import math
import re
from datetime import date
from numbers import Integral

import duckdb
import pandas as pd

from src.models.split_data import lundi
from src.models.train_xgboost import ErreurXgboost, matrice
from src.processing.feature_engineering import ErreurVariables, creer_variables
from src.services import DonneesIndisponibles, ParametreInvalide
from src.services import models as depot

DEPARTEMENTS = ("75", "77", "78", "91", "92", "93", "94", "95")
MOTIF_SEMAINE = re.compile(r"^(\d{4})-W(\d{2})$")
# Nom de scénario (PULMO-049) -> colonne d'exposition de la semaine demandée.
CIBLES_SCENARIO = {
    "pm25": "pm25_mean",
    "no2": "no2_mean",
    "o3": "o3_mean",
    "temperature": "temperature_mean",
    "humidity": "humidity_mean",
}
BORNES_SCENARIO = {
    "pm25": (0.0, None),
    "no2": (0.0, None),
    "o3": (0.0, None),
    "humidity": (0.0, 100.0),
    "temperature": (None, None),
}
COLONNES_HISTORIQUE = [
    "departement",
    "semaine_iso",
    "taux_asthme",
    "pm25_mean",
    "no2_mean",
    "o3_mean",
    "temperature_mean",
    "humidity_mean",
    "ira_incidence_regional",
    "pollen_total",
    "vacances",
    "ferie",
    "periode_covid",
]
_COLONNES_SQL = ", ".join(f'"{c}"' for c in COLONNES_HISTORIQUE)
LECTURE_HISTORIQUE = (
    f"SELECT {_COLONNES_SQL} FROM features "
    "WHERE departement = ? AND semaine <= ? ORDER BY semaine"
)
LECTURE_DEPARTEMENT = (
    f"SELECT {_COLONNES_SQL} FROM features WHERE departement = ? ORDER BY semaine"
)
# Une série calculée par connexion et par département : predict relit sinon tout
# l'historique à chaque semaine (une année repassait au-dessus de 5 secondes).
_SERIES: dict[tuple, tuple[pd.DataFrame, set[str]]] = {}


def valider_semaine(semaine: str) -> str:
    """AAAA-Www, avec un numéro de semaine qui existe dans l'année ISO."""
    if not isinstance(semaine, str) or MOTIF_SEMAINE.match(semaine) is None:
        raise ParametreInvalide(f"semaine {semaine!r} : format attendu AAAA-Www")
    try:
        lundi(semaine)
    except ValueError as exc:
        raise ParametreInvalide(f"semaine {semaine!r} inexistante") from exc
    return semaine


def normaliser_departement(departement) -> str:
    if isinstance(departement, bool) or not isinstance(departement, (str, Integral)):
        raise ParametreInvalide(f"département {departement!r} refusé")
    texte = str(departement).strip()
    if texte.isdigit():
        texte = texte.zfill(2)
    if texte not in DEPARTEMENTS:
        raise ParametreInvalide(f"département {texte} hors d'Île-de-France")
    return texte


def _scalaire(nom: str, valeur, mini: float | None, maxi: float | None) -> float:
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float, Integral)):
        raise ParametreInvalide(f"{nom} doit être un nombre")
    nombre = float(valeur)
    if not math.isfinite(nombre):
        raise ParametreInvalide(f"{nom} doit être un nombre fini")
    if mini is not None and nombre < mini:
        raise ParametreInvalide(f"{nom} {nombre} inférieur à {mini}")
    if maxi is not None and nombre > maxi:
        raise ParametreInvalide(f"{nom} {nombre} supérieur à {maxi}")
    return nombre


def normaliser_scenario(overrides) -> dict[str, float] | None:
    """Dictionnaire d'expositions de la semaine, ou None s'il n'y a pas de scénario."""
    if overrides is None or overrides == {}:
        return None
    if not isinstance(overrides, dict):
        raise ParametreInvalide("le scénario doit être un dictionnaire")
    inconnus = sorted(set(overrides) - set(CIBLES_SCENARIO))
    if inconnus:
        raise ParametreInvalide(f"scénario inconnu : {inconnus}")
    valeurs = {}
    for cle, valeur in overrides.items():
        if valeur is None:
            continue
        mini, maxi = BORNES_SCENARIO[cle]
        valeurs[cle] = _scalaire(cle, valeur, mini, maxi)
    return valeurs or None


def valider_contexte(departement, semaine, overrides) -> tuple[str, str, dict[str, float] | None]:
    return normaliser_departement(departement), valider_semaine(semaine), normaliser_scenario(overrides)


def _mettre_en_forme(table: pd.DataFrame) -> pd.DataFrame:
    table = table.copy()
    table["departement"] = table["departement"].astype(str).str.zfill(2)
    table["semaine"] = table["semaine_iso"].astype(str)
    return table


def _historique(con, departement: str, semaine: str) -> pd.DataFrame:
    try:
        table = con.execute(LECTURE_HISTORIQUE, [departement, lundi(semaine)]).df()
    except duckdb.Error as exc:
        raise DonneesIndisponibles(f"lecture de l'historique impossible : {exc}") from exc
    if table.empty or semaine not in set(table["semaine_iso"].astype(str)):
        raise DonneesIndisponibles(f"pas d'historique pour le {departement} en {semaine}")
    return _mettre_en_forme(table)


def _serie_calculee(con, departement: str) -> tuple[pd.DataFrame, set[str]]:
    """Variables de tout le département, réutilisées par les semaines suivantes."""
    try:
        empreinte = con.execute(
            'SELECT count(*), max("semaine") FROM features WHERE departement = ?',
            [departement],
        ).fetchone()
        cle = (id(con), departement, int(empreinte[0] or 0), str(empreinte[1]))
        if cle in _SERIES:
            return _SERIES[cle]
        table = con.execute(LECTURE_DEPARTEMENT, [departement]).df()
    except duckdb.Error as exc:
        raise DonneesIndisponibles(f"lecture de l'historique impossible : {exc}") from exc
    if table.empty:
        raise DonneesIndisponibles(f"pas d'historique pour le {departement}")
    forme = _mettre_en_forme(table)
    try:
        calcule = creer_variables(forme)
    except ErreurVariables as exc:
        raise DonneesIndisponibles(str(exc)) from exc
    _SERIES.clear()
    _SERIES[cle] = (calcule, set(forme["semaine"]))
    return _SERIES[cle]


def _appliquer(table: pd.DataFrame, semaine: str, scenario: dict[str, float] | None) -> pd.DataFrame:
    if not scenario:
        return table
    masque = table["semaine"] == semaine
    for cle, valeur in scenario.items():
        table.loc[masque, CIBLES_SCENARIO[cle]] = valeur
    return table


def prepare_features(departement, semaine, overrides, con, variables=None) -> pd.DataFrame:
    """Une ligne, colonnes et ordre des métadonnées du modèle."""
    dept = normaliser_departement(departement)
    sem = valider_semaine(semaine)
    scenario = normaliser_scenario(overrides)
    if scenario is None:
        calcule, semaines = _serie_calculee(con, dept)
        if sem not in semaines:
            raise DonneesIndisponibles(f"pas d'historique pour le {dept} en {sem}")
    else:
        historique = _appliquer(_historique(con, dept, sem), sem, scenario)
        try:
            calcule = creer_variables(historique)
        except ErreurVariables as exc:
            raise DonneesIndisponibles(str(exc)) from exc
    ligne = calcule[calcule["semaine"] == sem]
    if len(ligne) != 1:
        raise DonneesIndisponibles(f"historique trop court pour les retards du {dept} en {sem}")
    if variables is None:
        variables = depot.load_artifacts().variables
    try:
        return matrice(ligne, variables)
    except ErreurXgboost as exc:
        raise DonneesIndisponibles(str(exc)) from exc


def lundi_semaine(semaine: str) -> date:
    return lundi(valider_semaine(semaine))
