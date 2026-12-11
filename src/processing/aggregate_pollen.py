"""Agrégation départementale et hebdomadaire des concentrations de pollen CAMS (PULMO-077).

Entrées :
- data/raw/pollen/cams_idf_journalier.csv : moyennes journalières par maille CAMS (colonnes
  date, espece, lat, lon, valeur en grains/m³), produit par src/ingestion/fetch_pollen.py ;
- data/raw/geo/departements-1000m.geojson : contours des départements (Etalab).

Sortie : data/clean/pollen_semaine.csv, une ligne par département et semaine ISO de la période
d'étude, colonnes semaine, departement, pollen_total, puis pollen_<espece> (grains/m³).
Les semaines hors de l'archive CAMS restent vides (NaN). Poids :
data/interim/poids_pollen_departements.csv. Journal : logs/aggregate_pollen.log.

Usage (à la racine du projet) :
    python src/processing/aggregate_pollen.py --config config/config.yaml

Méthode (identique à la pollution et à la météo, PULMO-009 et PULMO-010) :
1. spatiale : moyenne des mailles pondérée par leur part de surface dans le département ;
2. contrôle : les valeurs négatives sont rejetées (bruit numérique de -1e-3 à 0 ramené à 0,
   valeurs plus basses remplacées par NaN et journalisées), les valeurs au-delà du 99,9e centile
   sont signalées ;
3. temporelle : moyenne des valeurs journalières par semaine ISO (lundi au dimanche), NaN si
   moins de 4 jours ; pollen_total = somme des espèces, NaN si une espèce manque.
La part de pollen_total manquante sur la période décide de l'usage : modèle principal du DLNM
(PULMO-027) sous 10 %, analyse de sensibilité (PULMO-031) sinon.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/processing/aggregate_pollen.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.processing.ponderation import calculer_poids, lire_contours
from src.utils.journal import Journal

ESPECES = ("aulne", "bouleau", "graminees", "armoise", "olivier", "ambroisie")
COLONNES = ["semaine", "departement", "pollen_total"] + [f"pollen_{e}" for e in ESPECES]
JOURS_MIN = 4
TOLERANCE_NEGATIVE = -1e-3  # bruit numérique du modèle, ramené à 0
SEUIL_MANQUANT = 0.10  # au-delà : analyse de sensibilité seulement
ENTREE_RELATIVE = Path("pollen") / "cams_idf_journalier.csv"
CONTOURS_RELATIFS = Path("geo") / "departements-1000m.geojson"
SORTIE_NOM = "pollen_semaine.csv"
POIDS_NOM = "poids_pollen_departements.csv"
JOURNAL_NOM = "aggregate_pollen.log"


def agreger_spatial(journalier: pd.DataFrame, poids: pd.DataFrame) -> pd.DataFrame:
    """Moyenne pondérée par jour, espèce et département, poids renormalisés si mailles vides."""
    fusion = journalier.dropna(subset=["valeur"]).merge(poids, on=["lat", "lon"])
    fusion["produit"] = fusion["valeur"] * fusion["poids"]
    groupes = fusion.groupby(["departement", "espece", "date"], as_index=False)[
        ["produit", "poids"]
    ].sum()
    groupes["valeur"] = groupes["produit"] / groupes["poids"]
    return groupes[["departement", "espece", "date", "valeur"]]


def rejeter_negatifs(journalier: pd.DataFrame, journal: Journal) -> pd.DataFrame:
    """Concentrations négatives : bruit ramené à 0, valeurs franchement négatives en NaN."""
    journalier = journalier.copy()
    valeurs = journalier["valeur"]
    bruit = (valeurs < 0) & (valeurs >= TOLERANCE_NEGATIVE)
    rejet = valeurs < TOLERANCE_NEGATIVE
    if bruit.any():
        journal("INFO", "valeurs négatives infimes ramenées à 0", nombre=int(bruit.sum()))
        journalier.loc[bruit, "valeur"] = 0.0
    if rejet.any():
        journal(
            "WARNING",
            "concentrations négatives rejetées (remplacées par NaN)",
            nombre=int(rejet.sum()),
            exemples=journalier.loc[rejet].head(5)[["date", "espece", "valeur"]].to_dict("records"),
        )
        journalier.loc[rejet, "valeur"] = np.nan
    return journalier


def signaler_extremes(tableau: pd.DataFrame, colonne: str, cle: str, journal: Journal) -> None:
    """Journalise les valeurs au-delà du 99,9e centile de `colonne`, par groupe `cle`."""
    for groupe, valeurs in tableau.groupby(cle):
        valides = valeurs[colonne].dropna()
        if valides.empty:
            continue
        seuil = float(valides.quantile(0.999))
        extremes = valeurs[valeurs[colonne] > seuil]
        journal(
            "INFO",
            "valeurs au-delà du 99,9e centile",
            groupe=groupe,
            seuil=round(seuil, 3),
            nombre=len(extremes),
            valeurs=extremes.drop(columns=[cle]).head(20).round(3).to_dict("records"),
        )


def semaine_iso(jour: date) -> str:
    annee, numero, _ = jour.isocalendar()
    return f"{annee}-W{numero:02d}"


def lundi(semaine: str) -> date:
    return date.fromisocalendar(int(semaine[:4]), int(semaine[6:]), 1)


def agreger_semaine(
    quotidien: pd.DataFrame, departements: list[str], semaines: list[str]
) -> pd.DataFrame:
    """Moyenne par semaine ISO et espèce (NaN sous 4 jours), puis pollen_total."""
    q = quotidien.dropna(subset=["valeur"]).copy()
    q["semaine"] = [semaine_iso(date.fromisoformat(d)) for d in q["date"]]
    stats = q.groupby(["departement", "semaine", "espece"])["valeur"].agg(["mean", "count"])
    stats.loc[stats["count"] < JOURS_MIN, "mean"] = np.nan
    large = stats["mean"].unstack("espece")
    large.columns = [f"pollen_{e}" for e in large.columns]
    grille = pd.MultiIndex.from_product([departements, semaines], names=["departement", "semaine"])
    large = large.reindex(grille).reset_index()
    especes = [f"pollen_{e}" for e in ESPECES]
    for colonne in especes:
        if colonne not in large:
            large[colonne] = np.nan
    large["pollen_total"] = large[especes].sum(axis=1, min_count=len(especes))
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
    journal("INFO", "début de l'agrégation du pollen", entree=str(entree))
    for chemin in (entree, fichier_contours):
        if not chemin.is_file():
            journal(
                "ERROR",
                "fichier d'entrée introuvable : lancer src/ingestion/fetch_pollen.py",
                fichier=str(chemin),
            )
            return 1
    journalier = pd.read_csv(entree, dtype={"date": str, "espece": str})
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

    quotidien = agreger_spatial(rejeter_negatifs(journalier, journal), poids)
    signaler_extremes(quotidien, "valeur", "espece", journal)
    debut, fin = lundi(config["periode"]["debut"]), lundi(config["periode"]["fin"])
    semaines = sorted(
        {semaine_iso(debut + timedelta(days=i)) for i in range(0, (fin - debut).days + 1, 7)}
    )
    hebdo = agreger_semaine(quotidien, departements, semaines)
    signaler_extremes(
        hebdo[["departement", "semaine", "pollen_total"]], "pollen_total", "departement", journal
    )
    ecrire(racine / chemins["data_clean"] / SORTIE_NOM, en_csv(hebdo))

    part = float(hebdo["pollen_total"].isna().mean())
    disponibles = hebdo.dropna(subset=["pollen_total"])["semaine"]
    usage = (
        "modele_principal (PULMO-027)"
        if part < SEUIL_MANQUANT
        else "analyse_de_sensibilite (PULMO-031)"
    )
    journal(
        "INFO" if part < SEUIL_MANQUANT else "WARNING",
        "fin de l'agrégation du pollen",
        nb_lignes=len(hebdo),
        semaines=len(semaines),
        premiere_semaine_disponible=disponibles.min() if len(disponibles) else None,
        derniere_semaine_disponible=disponibles.max() if len(disponibles) else None,
        part_manquante_pollen_total=round(part, 4),
        usage=usage,
    )
    print(
        f"pollen_total manquant sur {semaines[0]} à {semaines[-1]} : {part:.1%} -> usage : {usage}"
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
