"""Population des 8 départements d'Île-de-France par année et par semaine (PULMO-014).

Source : INSEE, API Melodi, jeu DS_ESTIMATION_POPULATION (estimations de population au
1er janvier de chaque année, 1975 à l'année en cours), une requête par département
(GEO=DEP-75…, pages suivies si l'API en renvoie plusieurs). Seule la population totale est
gardée : mesure POP_JAN_1ST, SEX et AGE à « _T » (total), autres dimensions à « _Z ». Le jeu
DS_POPULATIONS_REFERENCE (populations légales) ne contient que le dernier millésime et ne
permet pas de séries annuelles.

population_estimee vaut True pour les valeurs provisoires de l'INSEE (statut PROV) et pour
les années absentes de la source, complétées avec la dernière population disponible.

Sorties :
- data/raw/population_dept_annee.csv : departement, annee, population, population_estimee,
  pour 2020 à 2026 (8 × 7 = 56 lignes) ;
- data/clean/population_semaine.csv : semaine, departement, annee, population, la population
  annuelle étant répliquée sur les semaines ISO de la période de la configuration (l'année
  d'une semaine est son année ISO) ;
- data/api_tests/melodi_population_<dep>.json : réponse brute en cas de format inattendu.
Journal : logs/fetch_population.log (JSON Lines), avec le total régional de chaque année.

Usage : python src/ingestion/fetch_population.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import requests

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/ingestion/fetch_population.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

JEU = "DS_ESTIMATION_POPULATION"
DIMENSIONS_IGNOREES = {"GEO", "TIME_PERIOD", "FREQ"}
TOTAL = "_T"
SANS_OBJET = "_Z"
PAGES_MAX = 50
ANNEES = range(2020, 2027)
TOTAL_MIN, TOTAL_MAX = 11.5e6, 13.0e6
DELAIS_REPRISE = (4, 8, 16, 32)
BRUT_NOM = "population_dept_annee.csv"
SORTIE_NOM = "population_semaine.csv"
JOURNAL_NOM = "fetch_population.log"


class ErreurPopulation(Exception):
    """Réponse de l'API absente ou inexploitable."""


def obtenir_json(
    session: Any,
    url: str,
    params: dict,
    journal: Journal,
    attendre: Callable[[float], None] = time.sleep,
) -> dict:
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
            reponse = session.get(url, params=params, timeout=60)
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
            raise ErreurPopulation(f"réponse HTTP {reponse.status_code} pour {params}")
        return reponse.json()
    raise ErreurPopulation(f"échec après {len(DELAIS_REPRISE)} reprises")


def obtenir_pages(
    session: Any,
    url: str,
    departement: str,
    journal: Journal,
    attendre: Callable[[float], None],
) -> dict:
    """Toutes les pages d'un département, observations concaténées."""
    params: dict | None = {"GEO": f"DEP-{departement}", "maxResult": 10000}
    page_url = url
    resultat: dict = {"observations": []}
    for _ in range(PAGES_MAX):
        donnees = obtenir_json(session, page_url, params or {}, journal, attendre)
        resultat["observations"] += donnees.get("observations") or []
        suivante = (donnees.get("paging") or {}).get("next")
        if not suivante or suivante == page_url:
            return resultat
        page_url, params = suivante, None  # l'URL suivante contient déjà les paramètres
    raise ErreurPopulation(f"plus de {PAGES_MAX} pages pour le département {departement}")


def valeur_mesure(mesures: dict) -> float | None:
    """Première mesure numérique (OBS_VALUE, OBS_VALUE_NIVEAU… sous forme {"value": x})."""
    for contenu in mesures.values():
        valeur = contenu.get("value") if isinstance(contenu, dict) else contenu
        if valeur is not None:
            return float(valeur)
    return None


def lire_observations(donnees: dict, departement: str) -> pd.DataFrame:
    """Observations Melodi d'un département : annee, population, provisoire.

    Format observé le 11/12/2026 : dimensions GEO, FREQ, TIME_PERIOD, SEASONAL_ADJUST, SEX,
    AGE, UNIT_MEASURE, EP_MEASURE (POP_JAN_1ST, parts, taux d'évolution…) et REF_PERIOD.
    Garde la mesure POP… (population au 1er janvier) puis, pour chaque autre dimension à
    plusieurs valeurs, le total « _T » ou à défaut « _Z » (sans objet).
    """
    observations = donnees.get("observations")
    if not isinstance(observations, list) or not observations:
        raise ErreurPopulation(f"aucune observation pour le département {departement}")
    lignes = []
    for obs in observations:
        dimensions = obs.get("dimensions", {})
        geo = str(dimensions.get("GEO", ""))
        if not geo.endswith(f"DEP-{departement}"):
            continue
        autres = {k: str(v) for k, v in dimensions.items() if k not in DIMENSIONS_IGNOREES}
        attributs = obs.get("attributes", {}) or {}
        statut = str(attributs.get("OBS_STATUS_FR", attributs.get("OBS_STATUS", "")))
        lignes.append(
            {
                "annee": int(str(dimensions.get("TIME_PERIOD", ""))[:4]),
                "population": valeur_mesure(obs.get("measures", {})),
                "provisoire": statut.upper().startswith("P"),
                "geo_ref": geo.split("-")[0] if geo.count("-") >= 2 else "",
                **{f"dim_{k}": v for k, v in autres.items()},
            }
        )
    if not lignes:
        raise ErreurPopulation(f"aucune observation du département {departement} (GEO=DEP-…)")
    tableau = pd.DataFrame(lignes).dropna(subset=["population"])
    colonnes = [c for c in tableau.columns if c.startswith("dim_")]
    # 1. dimension de mesure (EP_MEASURE…) : la population au 1er janvier (POP…)
    mesures = [c for c in colonnes if c.endswith("MEASURE") and c != "dim_UNIT_MEASURE"]
    for colonne in mesures:
        valeurs = set(tableau[colonne].dropna())
        populations = sorted(v for v in valeurs if v.upper().startswith("POP"))
        if len(valeurs) > 1 and len(populations) != 1:
            raise ErreurPopulation(
                f"dimension {colonne[4:]} sans mesure POP unique : {sorted(valeurs)[:15]}"
            )
        if populations:
            tableau = tableau[tableau[colonne] == populations[0]]
    # 2. autres dimensions : total « _T », sinon « sans objet » « _Z », sinon valeur unique
    for colonne in [c for c in colonnes if c not in mesures]:
        valeurs = set(tableau[colonne].dropna())
        if len(valeurs) <= 1:
            continue
        for code in (TOTAL, SANS_OBJET):
            if code in valeurs:
                tableau = tableau[tableau[colonne] == code]
                break
        else:
            raise ErreurPopulation(
                f"dimension {colonne[4:]} sans total « _T » : {sorted(valeurs)[:15]}"
            )
    # plusieurs millésimes géographiques pour une même année : le plus récent
    tableau = tableau.sort_values(["annee", "geo_ref"]).drop_duplicates("annee", keep="last")
    if tableau.empty:
        raise ErreurPopulation(f"aucune population totale pour le département {departement}")
    return tableau[["annee", "population", "provisoire"]].reset_index(drop=True)


def completer(serie: pd.DataFrame, departement: str, annees: range = ANNEES) -> pd.DataFrame:
    """Une ligne par année ; année non publiée = dernière population disponible, estimée."""
    connues = serie.set_index("annee")["population"]
    provisoires = (
        serie.set_index("annee")["provisoire"]
        if "provisoire" in serie
        else pd.Series(False, index=connues.index)
    )
    lignes = []
    for annee in annees:
        if annee in connues.index:
            lignes.append((departement, annee, round(connues[annee]), bool(provisoires[annee])))
            continue
        anterieures = connues[connues.index < annee]
        if anterieures.empty:
            raise ErreurPopulation(f"aucune population antérieure à {annee} pour {departement}")
        lignes.append((departement, annee, round(anterieures.iloc[-1]), True))
    return pd.DataFrame(
        lignes, columns=["departement", "annee", "population", "population_estimee"]
    )


def semaines_entre(debut: str, fin: str) -> list[str]:
    courant = date.fromisocalendar(int(debut[:4]), int(debut[6:]), 1)
    dernier = date.fromisocalendar(int(fin[:4]), int(fin[6:]), 1)
    semaines = []
    while courant <= dernier:
        annee, numero, _ = courant.isocalendar()
        semaines.append(f"{annee}-W{numero:02d}")
        courant += timedelta(weeks=1)
    return semaines


def repliquer(annuel: pd.DataFrame, semaines: list[str]) -> pd.DataFrame:
    """Population de l'année ISO de chaque semaine, pour chaque département."""
    tableau = pd.DataFrame({"semaine": semaines})
    tableau["annee"] = tableau["semaine"].str[:4].astype(int)
    hebdo = tableau.merge(annuel[["departement", "annee", "population"]], on="annee")
    hebdo = hebdo[["semaine", "departement", "annee", "population"]]
    return hebdo.sort_values(["departement", "semaine"]).reset_index(drop=True)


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
    url = f"{config['apis']['insee'].rstrip('/')}/data/{JEU}"
    session = session or requests.Session()
    journal("INFO", "début du téléchargement des populations", url=url)
    annuels = []
    for departement in config["departements"]:
        donnees = None
        try:
            donnees = obtenir_pages(session, url, departement, journal, attendre)
            serie = lire_observations(donnees, departement)
            annuels.append(completer(serie, departement))
        except (ErreurPopulation, ValueError, TypeError, AttributeError) as exc:
            if donnees is not None:
                diagnostic = racine / "data" / "api_tests" / f"melodi_population_{departement}.json"
                ecrire(
                    diagnostic, json.dumps(donnees, ensure_ascii=False, indent=1).encode("utf-8")
                )
            journal(
                "ERROR", "population inexploitable", departement=departement, erreur=str(exc)[:400]
            )
            return 1
        journal.nb_lignes_downloaded += len(serie)
        journal(
            "INFO",
            "département reçu",
            departement=departement,
            annees_publiees=serie["annee"].tolist(),
            annees_provisoires=serie[serie["provisoire"]]["annee"].tolist(),
        )
    annuel = pd.concat(annuels).sort_values(["departement", "annee"]).reset_index(drop=True)
    totaux = annuel.groupby("annee")["population"].sum()
    hors = {int(a): int(t) for a, t in totaux.items() if not TOTAL_MIN <= t <= TOTAL_MAX}
    for annee, total in totaux.items():
        journal(
            "INFO" if TOTAL_MIN <= total <= TOTAL_MAX else "WARNING",
            "total de l'Île-de-France",
            annee=int(annee),
            population=int(total),
            estimee=bool(annuel[annuel["annee"] == annee]["population_estimee"].any()),
        )
    if hors:
        journal("ERROR", "total régional hors de [11,5 ; 13] millions", totaux=hors)
        return 1
    ecrire(
        racine / chemins["data_raw"] / BRUT_NOM,
        annuel.to_csv(index=False, lineterminator="\n").encode("utf-8"),
    )
    semaines = semaines_entre(config["periode"]["debut"], config["periode"]["fin"])
    hebdo = repliquer(annuel, semaines)
    sortie = racine / chemins["data_clean"] / SORTIE_NOM
    ecrire(sortie, hebdo.to_csv(index=False, lineterminator="\n").encode("utf-8"))
    journal(
        "INFO",
        "fin du téléchargement des populations",
        nb_lignes=len(hebdo),
        semaines=len(semaines),
        moyenne_hebdomadaire_regionale=int(hebdo["population"].sum() / len(semaines)),
        annees_estimees=sorted(annuel[annuel["population_estimee"]]["annee"].unique().tolist()),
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
