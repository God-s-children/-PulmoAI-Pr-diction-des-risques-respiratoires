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
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.path import Path as Trace

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/processing/aggregate_pollution.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

POLLUANTS = ("pm25", "no2", "o3")
BORNES = {"pm25": (0.0, 150.0), "no2": (0.0, 200.0), "o3": (0.0, 180.0)}
COLONNES = (
    ["semaine", "departement"] + [f"{p}_mean" for p in POLLUANTS] + [f"{p}_std" for p in POLLUANTS]
)
JOURS_MIN = 4
COUVERTURE_MIN = 0.95
SOUS_POINTS = 10  # 10 × 10 points par maille pour estimer la part de surface
ENTREE_RELATIVE = Path("pollution") / "cams_idf_journalier.csv"
CONTOURS_RELATIFS = Path("geo") / "departements-1000m.geojson"
SORTIE_NOM = "pollution_semaine.csv"
POIDS_NOM = "poids_cams_departements.csv"
JOURNAL_NOM = "aggregate_pollution.log"


class ErreurAgregation(Exception):
    """Entrée absente ou inexploitable."""


def lire_contours(chemin: Path, departements: list[str]) -> dict[str, list[np.ndarray]]:
    """Anneaux extérieurs des polygones de chaque département, en (lon, lat)."""
    return lire_contours_dict(json.loads(chemin.read_text(encoding="utf-8")), departements)


def lire_contours_dict(donnees: dict, departements: list[str]) -> dict[str, list[np.ndarray]]:
    """Comme lire_contours, à partir du GeoJSON déjà chargé."""
    contours: dict[str, list[np.ndarray]] = {}
    for entite in donnees.get("features", []):
        code = str(entite.get("properties", {}).get("code", "")).zfill(2)
        if code not in departements:
            continue
        geometrie = entite["geometry"]
        polygones = (
            [geometrie["coordinates"]]
            if geometrie["type"] == "Polygon"
            else geometrie["coordinates"]
        )
        contours[code] = [np.asarray(polygone[0], dtype=float) for polygone in polygones]
    return contours


def pas_de_grille(valeurs: np.ndarray) -> float:
    uniques = np.unique(np.round(valeurs, 6))
    ecarts = np.diff(uniques)
    return float(np.min(ecarts)) if len(ecarts) else 0.1


def calculer_poids(
    mailles: pd.DataFrame, contours: dict[str, list[np.ndarray]], journal: Journal
) -> pd.DataFrame:
    """Poids (departement, lat, lon, poids, methode) par part de surface de chaque maille."""
    dlat, dlon = pas_de_grille(mailles["lat"].to_numpy()), pas_de_grille(mailles["lon"].to_numpy())
    decalages = (np.arange(SOUS_POINTS) + 0.5) / SOUS_POINTS - 0.5
    lignes = []
    for departement, anneaux in sorted(contours.items()):
        traces = [Trace(anneau) for anneau in anneaux]
        methode = "surface"
        poids_dep = []
        try:
            for lat, lon in mailles[["lat", "lon"]].itertuples(index=False):
                points = np.array(
                    [(lon + dx * dlon, lat + dy * dlat) for dy in decalages for dx in decalages]
                )
                dedans = np.zeros(len(points), dtype=bool)
                for trace in traces:
                    dedans |= trace.contains_points(points)
                part = dedans.mean()
                if part > 0:
                    # surface de la maille proportionnelle à cos(latitude)
                    poids_dep.append((lat, lon, part * math.cos(math.radians(lat))))
            if not poids_dep:
                raise ErreurAgregation("aucune maille n'intersecte le département")
        except (ErreurAgregation, ValueError, FloatingPointError) as exc:  # repli : moyenne simple
            methode = "moyenne_simple"
            centres = mailles[["lon", "lat"]].to_numpy()
            dedans = np.zeros(len(centres), dtype=bool)
            for trace in traces:
                dedans |= trace.contains_points(centres)
            if not dedans.any():
                centroide = np.concatenate(anneaux).mean(axis=0)
                dedans[np.argmin(((centres - centroide) ** 2).sum(axis=1))] = True
            poids_dep = [(lat, lon, 1.0) for lon, lat in centres[dedans]]
            journal(
                "WARNING",
                "pondération par surface impossible : repli sur la moyenne simple",
                departement=departement,
                erreur=str(exc),
                mailles=len(poids_dep),
            )
        total = sum(p for _, _, p in poids_dep)
        lignes += [(departement, lat, lon, p / total, methode) for lat, lon, p in poids_dep]
        journal(
            "INFO",
            "poids spatiaux calculés",
            departement=departement,
            methode=methode,
            mailles=len(poids_dep),
        )
    return pd.DataFrame(lignes, columns=["departement", "lat", "lon", "poids", "methode"])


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
