"""Lecture paginée des séries départementales (PULMO-078, règles de PULMO-050).

Les noms demandés sont les noms courts de l'API. Les colonnes SQL viennent uniquement de la
table de correspondance. Les semaines, le département, la limite et le décalage sont des
paramètres, jamais des morceaux de la chaîne SQL.
"""

from __future__ import annotations

import math
from numbers import Integral

import duckdb
import numpy as np
import pandas as pd

from src.services import DonneesIndisponibles, ParametreInvalide
from src.services import models as depot
from src.services.features import lundi_semaine, normaliser_departement

# Nom court -> colonne de la table features.
COLONNES = {
    "taux_asthme": "taux_asthme",
    "pm25": "pm25_mean",
    "no2": "no2_mean",
    "o3": "o3_mean",
    "pollen": "pollen_total",
    "temperature": "temperature_mean",
    "humidity": "humidity_mean",
    "ira": "ira_lag0",
    "vacances": "vacances",
}
VARIABLES_DEFAUT = ("taux_asthme", "pm25", "no2", "o3")
LIMITE_DEFAUT = 1000
LIMITE_MAX = 5000


def pythoniser(valeur):
    """Nombre, booléen ou None, sans type numpy."""
    if valeur is None or valeur is pd.NA:
        return None
    if isinstance(valeur, (bool, np.bool_)):
        return bool(valeur)
    if isinstance(valeur, (float, np.floating)):
        nombre = float(valeur)
        return None if not math.isfinite(nombre) else nombre
    if isinstance(valeur, (int, np.integer)):
        return int(valeur)
    try:
        if pd.isna(valeur):
            return None
    except (TypeError, ValueError):
        pass
    return valeur


def valider_variables(variables: list[str] | None) -> list[str]:
    if variables is None:
        return list(VARIABLES_DEFAUT)
    if not isinstance(variables, list) or not variables:
        raise ParametreInvalide("la liste de variables est vide")
    if len(set(variables)) != len(variables):
        raise ParametreInvalide("variables en double")
    inconnues = [v for v in variables if v not in COLONNES]
    if inconnues:
        raise ParametreInvalide(f"variable inconnue : {inconnues}")
    return list(variables)


def _entier(nom: str, valeur, mini: int, maxi: int | None = None) -> int:
    if isinstance(valeur, bool) or not isinstance(valeur, Integral):
        raise ParametreInvalide(f"{nom} doit être un entier")
    nombre = int(valeur)
    if nombre < mini or (maxi is not None and nombre > maxi):
        if maxi is None:
            raise ParametreInvalide(f"{nom} {nombre} inférieur à {mini}")
        raise ParametreInvalide(f"{nom} {nombre} hors de {mini} à {maxi}")
    return nombre


def colonnes_sql(variables: list[str]) -> str:
    """Liste SELECT : identifiants pris dans COLONNES, alias égaux aux noms courts."""
    morceaux = ['"semaine_iso" AS "semaine"', '"departement"']
    for nom in variables:
        morceaux.append(f'"{COLONNES[nom]}" AS "{nom}"')
    return ", ".join(morceaux)


def requete_lignes(variables: list[str], avec_departement: bool) -> str:
    filtre = "semaine BETWEEN ? AND ?"
    if avec_departement:
        filtre += " AND departement = ?"
    return (
        f"SELECT {colonnes_sql(variables)} FROM features WHERE {filtre} "
        "ORDER BY departement, semaine LIMIT ? OFFSET ?"
    )


def requete_total(avec_departement: bool) -> str:
    filtre = "semaine BETWEEN ? AND ?"
    if avec_departement:
        filtre += " AND departement = ?"
    return f"SELECT count(*) FROM features WHERE {filtre}"


def _parametres(departement: str | None, debut, fin) -> list:
    valeurs = [debut, fin]
    if departement is not None:
        valeurs.append(departement)
    return valeurs


def _executer(connexion, sql: str, parametres: list):
    try:
        return connexion.execute(sql, parametres)
    except duckdb.Error as exc:
        raise DonneesIndisponibles(f"lecture impossible : {exc}") from exc


def get_data(
    departement,
    start_week: str,
    end_week: str,
    variables: list[str] | None = None,
    limit: int = LIMITE_DEFAUT,
    offset: int = 0,
    artefacts=None,
) -> dict:
    """Séries filtrées. departement peut être None pour les huit départements."""
    debut = lundi_semaine(start_week)
    fin = lundi_semaine(end_week)
    if debut > fin:
        raise ParametreInvalide(f"{start_week} est postérieure à {end_week}")
    dept = None if departement is None else normaliser_departement(departement)
    noms = valider_variables(variables)
    limite = _entier("limit", limit, 1, LIMITE_MAX)
    decalage = _entier("offset", offset, 0)
    connexion = artefacts.connexion if artefacts is not None else depot.load_artifacts().connexion
    bornes = _parametres(dept, debut, fin)
    total = int(_executer(connexion, requete_total(dept is not None), bornes).fetchone()[0])
    table = _executer(
        connexion, requete_lignes(noms, dept is not None), [*bornes, limite, decalage]
    ).df()
    donnees = []
    for _, ligne in table.iterrows():
        point = {"semaine": str(ligne["semaine"]), "departement": int(ligne["departement"])}
        for nom in noms:
            point[nom] = pythoniser(ligne[nom])
        donnees.append(point)
    return {"donnees": donnees, "total": total, "limit": limite, "offset": decalage}
