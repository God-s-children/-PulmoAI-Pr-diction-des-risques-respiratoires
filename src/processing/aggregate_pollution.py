"""Agrégation départementale et hebdomadaire des concentrations CAMS (PULMO-009).

Entrées :
- data/raw/pollution/cams_idf_journalier.csv : moyennes journalières par maille CAMS
  (colonnes date, polluant, lat, lon, valeur en µg/m³), produit par src/ingestion/fetch_atmo.py ;
- data/raw/geo/departements-1000m.geojson : contours des départements (Etalab).

Sortie : data/clean/pollution_semaine.csv, une ligne par département et semaine ISO, colonnes
semaine, departement, pm25_mean, no2_mean, o3_mean, pm25_std, no2_std, o3_std.
Poids utilisés : data/interim/poids_cams_departements.csv. Journal : logs/aggregate_pollution.log.

Usage (à la racine du projet) :
    python src/processing/aggregate_pollution.py --config config/config.yaml

Méthode :
1. spatiale : moyenne des mailles pondérée par la surface de chaque maille comprise dans le
   département ; repli sur la moyenne simple des mailles dont le centre est dans le
   département (ou sur la maille la plus proche) si la pondération échoue, repli journalisé ;
2. contrôle des plages physiques (valeur hors bornes remplacée par NaN) et signalement des
   valeurs au-delà du 99,9e percentile ;
3. temporelle : moyenne et écart type des valeurs journalières par semaine ISO (lundi au
   dimanche), NaN si moins de 4 jours disponibles. Aucune imputation.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/processing/aggregate_pollution.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.processing.ponderation import (  # noqa: F401 (réexportés pour compatibilité)
    ErreurAgregation,
    calculer_poids,
    lire_contours,
    lire_contours_dict,
    pas_de_grille,
)
from src.utils.journal import Journal

POLLUANTS = ("pm25", "no2", "o3")
BORNES = {"pm25": (0.0, 150.0), "no2": (0.0, 200.0), "o3": (0.0, 180.0)}
COLONNES = (
    ["semaine", "departement"] + [f"{p}_mean" for p in POLLUANTS] + [f"{p}_std" for p in POLLUANTS]
)
JOURS_MIN = 4
COUVERTURE_MIN = 0.95
ENTREE_RELATIVE = Path("pollution") / "cams_idf_journalier.csv"
CONTOURS_RELATIFS = Path("geo") / "departements-1000m.geojson"
SORTIE_NOM = "pollution_semaine.csv"
POIDS_NOM = "poids_cams_departements.csv"
JOURNAL_NOM = "aggregate_pollution.log"


def agreger_spatial(journalier: pd.DataFrame, poids: pd.DataFrame) -> pd.DataFrame:
    """Moyenne pondérée par jour, polluant et département, poids renormalisés si mailles vides."""
    fusion = journalier.dropna(subset=["valeur"]).merge(poids, on=["lat", "lon"])
    fusion["produit"] = fusion["valeur"] * fusion["poids"]
    groupes = fusion.groupby(["departement", "polluant", "date"], as_index=False)[
        ["produit", "poids"]
    ].sum()
    groupes["valeur"] = groupes["produit"] / groupes["poids"]
    return groupes[["departement", "polluant", "date", "valeur"]]


def controler_plages(quotidien: pd.DataFrame, journal: Journal) -> pd.DataFrame:
    """Valeurs hors bornes physiques remplacées par NaN ; 99,9e percentile signalé."""
    quotidien = quotidien.copy()
    for polluant, (bas, haut) in BORNES.items():
        masque = quotidien["polluant"] == polluant
        valeurs = quotidien.loc[masque, "valeur"]
        hors = valeurs[(valeurs < bas) | (valeurs > haut)]
        if len(hors):
            journal(
                "WARNING",
                "valeurs hors plage physique remplacées par NaN",
                polluant=polluant,
                bornes=[bas, haut],
                nombre=len(hors),
                exemples=[round(v, 2) for v in hors.head(5)],
            )
            quotidien.loc[hors.index, "valeur"] = np.nan
        valides = quotidien.loc[masque, "valeur"].dropna()
        if len(valides):
            seuil = float(valides.quantile(0.999))
            extremes = quotidien[masque & (quotidien["valeur"] > seuil)]
            journal(
                "INFO",
                "valeurs au-delà du 99,9e percentile",
                polluant=polluant,
                seuil=round(seuil, 2),
                nombre=len(extremes),
                valeurs=[
                    {"departement": r.departement, "date": r.date, "valeur": round(r.valeur, 2)}
                    for r in extremes.itertuples()
                ][:20],
            )
    return quotidien


def semaine_iso(jour: date) -> str:
    annee, numero, _ = jour.isocalendar()
    return f"{annee}-W{numero:02d}"


def lundi(semaine: str) -> date:
    return date.fromisocalendar(int(semaine[:4]), int(semaine[6:]), 1)


def controler_couverture(
    quotidien: pd.DataFrame, departements: list[str], debut: date, fin: date, journal: Journal
) -> dict[tuple[str, str], float]:
    """Part des jours disponibles par polluant et département, journalisée."""
    attendus = (fin - debut).days + 1
    couvertures = {}
    for polluant in POLLUANTS:
        for departement in departements:
            jours = quotidien[
                (quotidien["polluant"] == polluant)
                & (quotidien["departement"] == departement)
                & quotidien["valeur"].notna()
            ]["date"].nunique()
            part = jours / attendus if attendus > 0 else 0.0
            couvertures[(polluant, departement)] = part
            journal(
                "INFO" if part >= COUVERTURE_MIN else "WARNING",
                "couverture journalière",
                polluant=polluant,
                departement=departement,
                jours=jours,
                attendus=attendus,
                couverture=round(part, 4),
            )
    return couvertures


def agreger_semaine(
    quotidien: pd.DataFrame, departements: list[str], semaines: list[str]
) -> pd.DataFrame:
    """Moyenne et écart type par semaine ISO ; NaN si moins de 4 jours disponibles."""
    q = quotidien.dropna(subset=["valeur"]).copy()
    q["semaine"] = [semaine_iso(date.fromisoformat(d)) for d in q["date"]]
    stats = q.groupby(["departement", "semaine", "polluant"])["valeur"].agg(
        ["mean", "std", "count"]
    )
    stats.loc[stats["count"] < JOURS_MIN, ["mean", "std"]] = np.nan
    large = stats[["mean", "std"]].unstack("polluant")
    large.columns = [f"{polluant}_{stat}" for stat, polluant in large.columns]
    grille = pd.MultiIndex.from_product([departements, semaines], names=["departement", "semaine"])
    large = large.reindex(grille).reset_index()
    for colonne in COLONNES:
        if colonne not in large:
            large[colonne] = np.nan
    return large[COLONNES].sort_values(["departement", "semaine"]).reset_index(drop=True)


def en_csv(tableau: pd.DataFrame) -> bytes:
    return tableau.to_csv(index=False, lineterminator="\n", float_format="%.4f").encode("utf-8")


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    entree = racine / chemins["data_raw"] / ENTREE_RELATIVE
    fichier_contours = racine / chemins["data_raw"] / CONTOURS_RELATIFS
    departements = config["departements"]
    journal("INFO", "début de l'agrégation", entree=str(entree))
    for chemin in (entree, fichier_contours):
        if not chemin.is_file():
            journal(
                "ERROR",
                "fichier d'entrée introuvable : lancer src/ingestion/fetch_atmo.py",
                fichier=str(chemin),
            )
            return 1
    journalier = pd.read_csv(entree, dtype={"date": str, "polluant": str})
    journal.nb_lignes_downloaded = len(journalier)
    contours = lire_contours(fichier_contours, departements)
    manquants = sorted(set(departements) - set(contours))
    if manquants:
        journal("ERROR", "départements absents du fichier de contours", departements=manquants)
        return 1
    mailles = journalier[["lat", "lon"]].drop_duplicates().sort_values(["lat", "lon"])
    poids = calculer_poids(mailles, contours, journal)
    ecrire(
        racine / chemins["data_interim"] / POIDS_NOM,
        poids.to_csv(index=False, lineterminator="\n", float_format="%.6f").encode("utf-8"),
    )

    quotidien = controler_plages(agreger_spatial(journalier, poids), journal)
    debut = lundi(config["periode"]["debut"])
    derniere = min(
        date.fromisoformat(quotidien["date"].max()),
        lundi(config["periode"]["fin"]) + timedelta(days=6),
    )
    controler_couverture(quotidien, departements, debut, derniere, journal)
    semaines = sorted(
        {semaine_iso(debut + timedelta(days=i)) for i in range((derniere - debut).days + 1)}
    )
    hebdo = agreger_semaine(
        quotidien[quotidien["date"] >= debut.isoformat()], departements, semaines
    )
    numeriques = [c for c in COLONNES if c not in ("semaine", "departement")]
    part = float(hebdo[numeriques].isna().sum().sum() / (len(hebdo) * len(numeriques)))
    ecrire(racine / chemins["data_clean"] / SORTIE_NOM, en_csv(hebdo))
    journal(
        "INFO" if part < 0.03 else "WARNING",
        "fin de l'agrégation",
        nb_lignes=len(hebdo),
        semaines=len(semaines),
        part_manquante=round(part, 6),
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
