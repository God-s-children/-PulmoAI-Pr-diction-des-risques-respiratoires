"""Calendrier des vacances scolaires et variable hebdomadaire de vacances en zone C (PULMO-012).

Source : « Le calendrier scolaire », ministère de l'Éducation nationale (Licence Ouverte 2.0),
référencé sur data.gouv.fr et servi par le portail data.education.gouv.fr (export CSV du jeu
fr-en-calendrier-scolaire). Toute l'Île-de-France est en zone C (académies de Paris, Créteil
et Versailles) : la variable ne varie que dans le temps.

Règles :
- une période de vacances court du premier jour de vacances inclus au jour de reprise exclu
  (dates converties en heure de Paris) ; les « ponts » et les dates propres aux enseignants
  sont exclus ;
- une semaine ISO est une semaine de vacances si au moins 3 de ses 5 jours de classe
  (lundi à vendredi) sont en vacances.

Sorties :
- data/raw/vacances_scolaires.csv : périodes des zones A, B et C (métropole hors Corse) qui
  recoupent 2020 à 2026 ;
- data/clean/vacances_semaine.csv : semaine, departement, zone (« C »), vacances (booléen).
Journal : logs/fetch_vacances.log (JSON Lines).

Usage : python src/ingestion/fetch_vacances.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import io
import sys
import time
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import requests

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/ingestion/fetch_vacances.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

URL = (
    "https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/"
    "fr-en-calendrier-scolaire/exports/csv"
)
PARAMS = {"delimiter": ";", "timezone": "Europe/Paris"}
ZONE = "C"
ACADEMIES_IDF = {"paris", "créteil", "creteil", "versailles"}
JOURS_CLASSE_MIN = 3
DEBUT_BRUT, FIN_BRUT = date(2020, 1, 1), date(2026, 12, 31)
COLONNES = ["semaine", "departement", "zone", "vacances"]
CANDIDATS = {
    "description": ("description", "libelle", "nom_vacances"),
    "debut": ("start_date", "date_debut", "debut"),
    "fin": ("end_date", "date_fin", "fin"),
    "zones": ("zones", "zone"),
    "lieu": ("location", "academie", "localisation"),
    "population": ("population",),
}
DELAIS_REPRISE = (4, 8, 16, 32)
BRUT_NOM = "vacances_scolaires.csv"
SORTIE_NOM = "vacances_semaine.csv"
JOURNAL_NOM = "fetch_vacances.log"


class ErreurVacances(Exception):
    """Téléchargement impossible ou calendrier inexploitable."""


def telecharger(
    session: Any, journal: Journal, attendre: Callable[[float], None] = time.sleep
) -> str:
    for tentative in range(len(DELAIS_REPRISE) + 1):
        if tentative:
            journal(
                "WARNING",
                "nouvelle tentative après attente",
                tentative=tentative,
                attente_secondes=DELAIS_REPRISE[tentative - 1],
            )
            attendre(DELAIS_REPRISE[tentative - 1])
        try:
            reponse = session.get(URL, params=PARAMS, timeout=60)
        except (requests.ConnectionError, requests.Timeout) as exc:
            journal("WARNING", "erreur réseau", tentative=tentative, erreur=type(exc).__name__)
            continue
        if reponse.status_code == 429 or reponse.status_code >= 500:
            journal(
                "WARNING",
                "réponse HTTP à reprendre",
                tentative=tentative,
                statut_http=reponse.status_code,
            )
            continue
        if reponse.status_code != 200:
            raise ErreurVacances(f"réponse HTTP {reponse.status_code} non récupérable")
        return reponse.content.decode("utf-8-sig")
    raise ErreurVacances(f"échec après {len(DELAIS_REPRISE)} reprises")


def lire(texte: str) -> tuple[pd.DataFrame, dict[str, str]]:
    """Lit l'export CSV (séparateur « ; » ou « , ») et repère les colonnes utiles."""
    separateur = (
        ";" if texte.split("\n", 1)[0].count(";") >= texte.split("\n", 1)[0].count(",") else ","
    )
    tableau = pd.read_csv(io.StringIO(texte), sep=separateur, dtype=str).fillna("")
    noms = {c.lower().strip(): c for c in tableau.columns}
    colonnes = {}
    for role, candidats in CANDIDATS.items():
        trouve = next((noms[c] for c in candidats if c in noms), None)
        if trouve:
            colonnes[role] = trouve
    manquantes = {"description", "debut", "fin", "zones"} - set(colonnes)
    if manquantes:
        raise ErreurVacances(
            f"colonnes non reconnues {sorted(manquantes)} ; colonnes du fichier : "
            f"{list(tableau.columns)}"
        )
    return tableau, colonnes


def en_date_paris(serie: pd.Series) -> pd.Series:
    """Date calendaire à Paris (les horodatages avec fuseau sont convertis)."""
    horodatages = pd.to_datetime(serie, utc=True, errors="coerce", format="mixed")
    if horodatages.isna().any():
        invalides = serie[horodatages.isna()].head(3).tolist()
        raise ErreurVacances(f"dates illisibles : {invalides}")
    return horodatages.dt.tz_convert("Europe/Paris").dt.date


def periodes_zone_c(tableau: pd.DataFrame, colonnes: dict[str, str]) -> pd.DataFrame:
    """Périodes de vacances des élèves de zone C en Île-de-France, sans les ponts."""
    t = tableau.copy()
    zone = t[colonnes["zones"]].str.upper().str.replace("ZONE", "").str.strip()
    t = t[zone == ZONE]
    if "lieu" in colonnes:
        t = t[t[colonnes["lieu"]].str.lower().str.strip().isin(ACADEMIES_IDF)]
    if "population" in colonnes:
        t = t[~t[colonnes["population"]].str.lower().str.contains("enseignant")]
    t = t[~t[colonnes["description"]].str.lower().str.contains("pont")]
    if t.empty:
        raise ErreurVacances("aucune période de vacances pour la zone C en Île-de-France")
    t["premier_jour"] = en_date_paris(t[colonnes["debut"]])
    t["reprise"] = en_date_paris(t[colonnes["fin"]])
    if (t["reprise"] < t["premier_jour"]).any():
        raise ErreurVacances("période dont la reprise précède le début")
    # repères d'un seul jour (« Début des Vacances d'Été » d'une année pas encore fixée) :
    # sans durée, ils ne définissent aucun jour de vacances
    reperes = t[t["reprise"] == t["premier_jour"]]
    t = t[t["reprise"] > t["premier_jour"]]
    t.attrs["reperes_ignores"] = sorted(
        f"{d} ({j})"
        for d, j in zip(reperes[colonnes["description"]], reperes["premier_jour"], strict=True)
    )
    return t


def jours_de_vacances(periodes: pd.DataFrame) -> set[date]:
    jours: set[date] = set()
    for premier, reprise in zip(periodes["premier_jour"], periodes["reprise"], strict=True):
        jour = premier
        while jour < reprise:
            jours.add(jour)
            jour += timedelta(days=1)
    return jours


def verifier_academies(periodes: pd.DataFrame, colonnes: dict[str, str], journal: Journal) -> None:
    """Contrôle que Paris, Créteil et Versailles ont le même calendrier."""
    if "lieu" not in colonnes:
        return
    calendriers = {
        lieu: frozenset(jours_de_vacances(groupe))
        for lieu, groupe in periodes.groupby(periodes[colonnes["lieu"]].str.lower().str.strip())
    }
    identiques = len(set(calendriers.values())) <= 1
    journal(
        "INFO" if identiques else "WARNING",
        "calendriers des académies d'Île-de-France",
        academies=sorted(calendriers),
        identiques=identiques,
    )
    if not identiques:
        raise ErreurVacances(f"calendriers différents entre académies : {sorted(calendriers)}")


def semaines_entre(debut: str, fin: str) -> list[str]:
    courant = date.fromisocalendar(int(debut[:4]), int(debut[6:]), 1)
    dernier = date.fromisocalendar(int(fin[:4]), int(fin[6:]), 1)
    semaines = []
    while courant <= dernier:
        annee, numero, _ = courant.isocalendar()
        semaines.append(f"{annee}-W{numero:02d}")
        courant += timedelta(weeks=1)
    return semaines


def variable_hebdomadaire(
    jours: set[date], semaines: list[str], departements: list[str]
) -> pd.DataFrame:
    lignes = []
    for semaine in semaines:
        lundi = date.fromisocalendar(int(semaine[:4]), int(semaine[6:]), 1)
        en_vacances = sum((lundi + timedelta(days=i)) in jours for i in range(5))
        lignes += [(semaine, d, ZONE, en_vacances >= JOURS_CLASSE_MIN) for d in departements]
    tableau = pd.DataFrame(lignes, columns=COLONNES)
    return tableau.sort_values(["departement", "semaine"]).reset_index(drop=True)


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(
    config: dict,
    session: Any = None,
    attendre: Callable[[float], None] = time.sleep,
    racine: Path = RACINE,
) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    journal("INFO", "début du téléchargement du calendrier scolaire", url=URL)
    try:
        tableau, colonnes = lire(telecharger(session or requests.Session(), journal, attendre))
        journal.nb_lignes_downloaded = len(tableau)
        debuts = en_date_paris(tableau[colonnes["debut"]])
        fins = en_date_paris(tableau[colonnes["fin"]])
        zones_abc = tableau[colonnes["zones"]].str.upper().str.replace("ZONE", "").str.strip()
        brut = tableau[
            (fins >= DEBUT_BRUT) & (debuts <= FIN_BRUT) & zones_abc.isin(["A", "B", "C"])
        ]
        periodes = periodes_zone_c(tableau, colonnes)
        if periodes.attrs.get("reperes_ignores"):
            journal(
                "INFO",
                "repères d'un seul jour ignorés (sans durée de vacances)",
                reperes=sorted(set(periodes.attrs["reperes_ignores"])),
            )
        verifier_academies(periodes, colonnes, journal)
    except ErreurVacances as exc:
        journal("ERROR", "calendrier inexploitable", erreur=str(exc))
        return 1
    zones = sorted(brut[colonnes["zones"]].unique())
    ecrire(
        racine / chemins["data_raw"] / BRUT_NOM,
        brut.sort_values(list(brut.columns))
        .to_csv(index=False, lineterminator="\n")
        .encode("utf-8"),
    )
    journal(
        "INFO",
        "calendrier brut enregistré",
        lignes=len(brut),
        zones=zones,
        colonnes_utilisees=colonnes,
    )
    semaines = semaines_entre(config["periode"]["debut"], config["periode"]["fin"])
    jours = jours_de_vacances(periodes)
    hebdo = variable_hebdomadaire(jours, semaines, config["departements"])
    sortie = racine / chemins["data_clean"] / SORTIE_NOM
    ecrire(sortie, hebdo.to_csv(index=False, lineterminator="\n").encode("utf-8"))
    par_annee = (
        hebdo[hebdo["departement"] == config["departements"][0]]
        .assign(annee=lambda d: d["semaine"].str[:4])
        .groupby("annee")["vacances"]
        .sum()
        .astype(int)
        .to_dict()
    )
    journal(
        "INFO",
        "fin du calendrier scolaire",
        nb_lignes=len(hebdo),
        semaines=len(semaines),
        semaines_de_vacances_par_annee=par_annee,
        sortie=str(sortie),
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config",
        default=str(RACINE / "config" / "config.yaml"),
        help="chemin du fichier de configuration",
    )
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration invalide : {exc}", file=sys.stderr)
        return 2
    return executer(config)


if __name__ == "__main__":
    sys.exit(main())
