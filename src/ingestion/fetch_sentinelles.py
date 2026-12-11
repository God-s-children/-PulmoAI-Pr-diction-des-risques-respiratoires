"""Incidence hebdomadaire des infections respiratoires aiguës (IRA) du réseau Sentinelles (PULMO-011).

Source : réseau Sentinelles (INSERM, Sorbonne Université), API Sentiweb, jeu « inc-25-RDD » :
indicateur 25 (infection respiratoire aiguë), régions post-2016 (RDD), source Sentinelles
seule, hebdomadaire depuis 2020-W12. L'incidence n'existe qu'au niveau régional : la valeur de
l'Île-de-France (code INSEE 11) est répliquée sur les 8 départements, comme variable approchée.

Sorties :
- data/raw/sentinelles/inc-25-RDD-idf.csv : lignes brutes de l'Île-de-France ;
- data/clean/sentinelles_semaine.csv : semaine, departement, ira_incidence_regional (taux pour
  100 000 habitants), source (« Sentinelles »), une ligne par département et semaine de la
  période de la configuration ; semaine absente de la source = incidence vide.
Journal : logs/fetch_sentinelles.log (JSON Lines).

Une seule requête par exécution, avec reprises espacées sur erreur réseau, 429 ou 5xx :
l'API limite le débit et peut bloquer une adresse qui insiste.

Usage : python src/ingestion/fetch_sentinelles.py --config config/config.yaml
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
if str(RACINE) not in sys.path:  # exécution directe : python src/ingestion/fetch_sentinelles.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

JEU = "inc-25-RDD"
CODE_IDF = "11"
SOURCE = "Sentinelles"
COLONNES = ["semaine", "departement", "ira_incidence_regional", "source"]
DELAIS_REPRISE = (4, 8, 16, 32)
DELAI_REQUETE = 60
BRUT_RELATIF = Path("sentinelles") / "inc-25-RDD-idf.csv"
SORTIE_NOM = "sentinelles_semaine.csv"
JOURNAL_NOM = "fetch_sentinelles.log"


class ErreurSentinelles(Exception):
    """Téléchargement impossible ou fichier inexploitable."""


def telecharger_csv(
    session: Any,
    url: str,
    params: dict,
    journal: Journal,
    attendre: Callable[[float], None] = time.sleep,
) -> str:
    """GET avec reprises après 4, 8, 16 et 32 s sur erreur réseau, 429 ou 5xx."""
    for tentative in range(len(DELAIS_REPRISE) + 1):
        if tentative:
            delai = DELAIS_REPRISE[tentative - 1]
            journal(
                "WARNING",
                "nouvelle tentative après attente",
                tentative=tentative,
                attente_secondes=delai,
            )
            attendre(delai)
        try:
            reponse = session.get(url, params=params, timeout=DELAI_REQUETE)
        except (requests.ConnectionError, requests.Timeout) as exc:
            journal("WARNING", "erreur réseau", tentative=tentative, erreur=type(exc).__name__)
            continue
        limites = {
            k: v
            for k, v in getattr(reponse, "headers", {}).items()
            if k.lower().startswith("x-ratelimit")
        }
        if reponse.status_code == 429 or reponse.status_code >= 500:
            journal(
                "WARNING",
                "réponse HTTP à reprendre",
                tentative=tentative,
                statut_http=reponse.status_code,
                limites=limites,
            )
            continue
        if reponse.status_code != 200:
            raise ErreurSentinelles(f"réponse HTTP {reponse.status_code} non récupérable")
        journal("INFO", "réponse reçue", octets=len(reponse.content), limites=limites)
        return reponse.content.decode("utf-8")
    raise ErreurSentinelles(f"échec après {len(DELAIS_REPRISE)} reprises")


def lire_csv(texte: str) -> pd.DataFrame:
    """CSV Sentiweb : lignes de commentaire (« # ») puis en-tête week, indicator, inc… ."""
    lignes = [ligne for ligne in texte.splitlines() if ligne.strip() and not ligne.startswith("#")]
    if not lignes:
        raise ErreurSentinelles("fichier vide")
    tableau = pd.read_csv(io.StringIO("\n".join(lignes)), dtype=str)
    tableau.columns = [c.strip() for c in tableau.columns]
    manquantes = {"week", "inc100", "geo_insee"} - set(tableau.columns)
    if manquantes:
        raise ErreurSentinelles(f"colonnes absentes : {sorted(manquantes)}")
    return tableau


def semaine_iso(valeur: str) -> str:
    """AAAASS (ISO 8601, ex. 202649) vers AAAA-Www."""
    texte = str(valeur).strip()
    if len(texte) != 6 or not texte.isdigit():
        raise ErreurSentinelles(f"semaine '{valeur}' : format attendu AAAASS")
    annee, numero = int(texte[:4]), int(texte[4:])
    date.fromisocalendar(annee, numero, 1)  # lève ValueError si la semaine n'existe pas
    return f"{annee}-W{numero:02d}"


def semaines_entre(debut: str, fin: str) -> list[str]:
    courant = date.fromisocalendar(int(debut[:4]), int(debut[6:]), 1)
    dernier = date.fromisocalendar(int(fin[:4]), int(fin[6:]), 1)
    semaines = []
    while courant <= dernier:
        annee, numero, _ = courant.isocalendar()
        semaines.append(f"{annee}-W{numero:02d}")
        courant += timedelta(weeks=1)
    return semaines


def construire(brut: pd.DataFrame, departements: list[str], debut: str, fin: str) -> pd.DataFrame:
    """Lignes de l'Île-de-France répliquées sur les départements, grille complète de semaines."""
    idf = brut[brut["geo_insee"].str.strip() == CODE_IDF].copy()
    if idf.empty:
        raise ErreurSentinelles(f"aucune ligne pour la région {CODE_IDF} (Île-de-France)")
    try:
        idf["semaine"] = [semaine_iso(w) for w in idf["week"]]
    except ValueError as exc:
        raise ErreurSentinelles(f"semaine invalide : {exc}") from exc
    if idf["semaine"].duplicated().any():
        raise ErreurSentinelles("plusieurs lignes pour une même semaine")
    idf["ira_incidence_regional"] = pd.to_numeric(idf["inc100"], errors="coerce")
    negatives = idf["ira_incidence_regional"] < 0
    if negatives.any():
        raise ErreurSentinelles(f"{int(negatives.sum())} incidence(s) négative(s)")
    semaines = semaines_entre(debut, min(fin, idf["semaine"].max()))
    serie = idf.set_index("semaine")["ira_incidence_regional"].reindex(semaines)
    tableau = pd.DataFrame(
        [(s, d, serie[s]) for d in departements for s in semaines],
        columns=COLONNES[:3],
    )
    tableau["source"] = SOURCE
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
    periode = config["periode"]
    url = f"{config['apis']['sentinelles'].rstrip('/')}/dataset"
    params = {"id": JEU, "span": "all", "$format": "csv"}
    journal(
        "INFO",
        "début du téléchargement Sentinelles",
        url=url,
        jeu=JEU,
        debut=periode["debut"],
        fin=periode["fin"],
    )
    try:
        texte = telecharger_csv(session or requests.Session(), url, params, journal, attendre)
        brut = lire_csv(texte)
        journal.nb_lignes_downloaded = len(brut)
        idf = brut[brut["geo_insee"].str.strip() == CODE_IDF]
        journal(
            "INFO",
            "lignes de l'Île-de-France",
            lignes=len(idf),
            premiere=str(idf["week"].min()),
            derniere=str(idf["week"].max()),
        )
        tableau = construire(brut, config["departements"], periode["debut"], periode["fin"])
    except ErreurSentinelles as exc:
        journal("ERROR", "téléchargement interrompu", erreur=str(exc))
        return 1
    ecrire(
        racine / chemins["data_raw"] / BRUT_RELATIF,
        idf.to_csv(index=False, lineterminator="\n").encode("utf-8"),
    )
    sortie = racine / chemins["data_clean"] / SORTIE_NOM
    ecrire(
        sortie,
        tableau.to_csv(index=False, lineterminator="\n", float_format="%.4f").encode("utf-8"),
    )
    part = float(tableau["ira_incidence_regional"].isna().sum() / (len(tableau) * 2))
    vides = sorted(tableau.loc[tableau["ira_incidence_regional"].isna(), "semaine"].unique())
    journal(
        "INFO" if part < 0.05 else "WARNING",
        "fin du téléchargement Sentinelles",
        nb_lignes=len(tableau),
        semaines=tableau["semaine"].nunique(),
        part_manquante=round(part, 6),
        semaines_sans_valeur=vides[:20],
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
