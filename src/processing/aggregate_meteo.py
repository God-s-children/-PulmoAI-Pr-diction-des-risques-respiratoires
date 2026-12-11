"""Humidité relative et agrégation départementale et hebdomadaire de la météo ERA5 (PULMO-010).

Entrées :
- data/raw/era5/t2m_<année>.nc et d2m_<année>.nc (horaires, kelvins), produits par
  src/ingestion/fetch_era5.py ;
- data/raw/geo/departements-1000m.geojson : contours des départements (Etalab).

Sortie : data/clean/meteo_semaine.csv, une ligne par département et semaine ISO, colonnes
semaine, departement, temperature_mean, temperature_std, humidity_mean, humidity_std.
Poids : data/interim/poids_era5_departements.csv. Journal : logs/aggregate_meteo.log.

Méthode :
1. humidité relative horaire de chaque point par la formule de Magnus,
   RH = 100 × exp(17,625 × Td / (243,04 + Td)) / exp(17,625 × T / (243,04 + T)), T et Td en
   °C, bornée à [0, 100] ;
2. moyenne des points pondérée par leur part de surface dans chaque département
   (src/processing/ponderation.py) ;
3. moyenne et écart type des valeurs horaires par semaine ISO, du lundi 00 h au dimanche
   23 h (heure UTC), NaN si moins de 96 heures disponibles (4 jours) ;
4. plages physiques contrôlées sur les valeurs horaires départementales
   (température de −10 à 40 °C, humidité de 10 à 100 %) : les écarts sont journalisés,
   pas supprimés, car un froid de −12 °C reste une valeur réelle.

Usage : python src/processing/aggregate_meteo.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/processing/aggregate_meteo.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.processing.ponderation import calculer_poids, lire_contours
from src.utils.journal import Journal

COLONNES = [
    "semaine",
    "departement",
    "temperature_mean",
    "temperature_std",
    "humidity_mean",
    "humidity_std",
]
PLAGES = {"temperature": (-10.0, 40.0), "humidity": (10.0, 100.0)}
HEURES_MIN = 96
DOSSIER_ERA5 = Path("era5")
CONTOURS_RELATIFS = Path("geo") / "departements-1000m.geojson"
SORTIE_NOM = "meteo_semaine.csv"
POIDS_NOM = "poids_era5_departements.csv"
JOURNAL_NOM = "aggregate_meteo.log"
KELVIN = 273.15


class ErreurMeteo(Exception):
    """Fichiers ERA5 absents ou incohérents."""


def humidite_relative(t_celsius: np.ndarray, td_celsius: np.ndarray) -> np.ndarray:
    """Humidité relative (%) par la formule de Magnus, bornée à [0, 100]."""
    rh = (
        100.0
        * np.exp(17.625 * td_celsius / (243.04 + td_celsius))
        / np.exp(17.625 * t_celsius / (243.04 + t_celsius))
    )
    return np.clip(rh, 0.0, 100.0)


def lire_era5(dossier: Path):
    """Concatène les fichiers annuels t2m et d2m en un seul jeu horaire."""
    import xarray as xr

    jeux = {}
    for court in ("t2m", "d2m"):
        fichiers = sorted(dossier.glob(f"{court}_*.nc"))
        if not fichiers:
            raise ErreurMeteo(f"aucun fichier {court}_*.nc dans {dossier}")
        morceaux = []
        for fichier in fichiers:
            with xr.open_dataset(fichier) as ds:
                morceaux.append(ds[court].load())
        jeux[court] = xr.concat(morceaux, dim="time").sortby("time")
    ds = xr.Dataset(jeux).dropna("time", how="all")
    if ds["t2m"].isnull().all() or ds["d2m"].isnull().all():
        raise ErreurMeteo("t2m ou d2m entièrement manquant")
    return ds


def series_departementales(ds, poids: pd.DataFrame, departements: list[str]) -> pd.DataFrame:
    """Température (°C) et humidité (%) horaires par département, pondérées par surface."""
    lats = np.round(ds["latitude"].values.astype(float), 2)
    lons = np.round(ds["longitude"].values.astype(float), 2)
    points = [(la, lo) for la in lats for lo in lons]
    index = {p: i for i, p in enumerate(points)}
    matrice = np.zeros((len(departements), len(points)))
    for ligne in poids.itertuples():
        matrice[departements.index(ligne.departement), index[(ligne.lat, ligne.lon)]] = ligne.poids
    t = ds["t2m"].transpose("time", "latitude", "longitude").values.reshape(len(ds["time"]), -1)
    td = ds["d2m"].transpose("time", "latitude", "longitude").values.reshape(len(ds["time"]), -1)
    t, td = t - KELVIN, td - KELVIN
    valeurs = {"temperature": t, "humidity": humidite_relative(t, td)}
    temps = pd.to_datetime(ds["time"].values)
    tableaux = []
    for nom, v in valeurs.items():
        present = ~np.isnan(v)
        numerateur = np.where(present, v, 0.0) @ matrice.T
        denominateur = present.astype(float) @ matrice.T
        with np.errstate(invalid="ignore", divide="ignore"):
            moyenne = np.where(denominateur > 0, numerateur / denominateur, np.nan)
        if nom == "humidity":  # supprime les écarts d'arrondi au-dessus de 100 %
            moyenne = np.clip(moyenne, 0.0, 100.0)
        tableau = pd.DataFrame(moyenne, columns=departements)
        tableau["time"] = temps
        tableaux.append(tableau.melt(id_vars="time", var_name="departement", value_name=nom))
    return tableaux[0].merge(tableaux[1], on=["time", "departement"])


def controler_plages(horaire: pd.DataFrame, journal: Journal) -> None:
    for nom, (bas, haut) in PLAGES.items():
        hors = horaire[(horaire[nom] < bas) | (horaire[nom] > haut)]
        journal(
            "WARNING" if len(hors) else "INFO",
            "contrôle des plages physiques (valeurs horaires départementales)",
            variable=nom,
            bornes=[bas, haut],
            hors_plage=len(hors),
            exemples=[
                {"departement": r.departement, "heure": str(r.time), "valeur": round(r[nom], 2)}
                for _, r in hors.head(10).iterrows()
            ],
        )


def semaine_iso(horodatage: pd.Timestamp) -> str:
    annee, numero, _ = horodatage.isocalendar()
    return f"{annee}-W{numero:02d}"


def agreger_semaine(
    horaire: pd.DataFrame, departements: list[str], semaines: list[str]
) -> pd.DataFrame:
    """Moyenne et écart type par semaine ISO (lundi 00 h – dimanche 23 h), NaN sous 96 h."""
    h = horaire.copy()
    iso = h["time"].dt.isocalendar()
    h["semaine"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    resultat = {}
    for nom in ("temperature", "humidity"):
        stats = h.groupby(["departement", "semaine"])[nom].agg(["mean", "std", "count"])
        stats.loc[stats["count"] < HEURES_MIN, ["mean", "std"]] = np.nan
        resultat[f"{nom}_mean"] = stats["mean"]
        resultat[f"{nom}_std"] = stats["std"]
    large = pd.DataFrame(resultat)
    grille = pd.MultiIndex.from_product([departements, semaines], names=["departement", "semaine"])
    large = large.reindex(grille).reset_index()
    return large[COLONNES].sort_values(["departement", "semaine"]).reset_index(drop=True)


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    departements = config["departements"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    dossier = racine / chemins["data_raw"] / DOSSIER_ERA5
    contours_fichier = racine / chemins["data_raw"] / CONTOURS_RELATIFS
    journal("INFO", "début de l'agrégation météo", dossier=str(dossier))
    try:
        if not contours_fichier.is_file():
            raise ErreurMeteo(f"contours introuvables : {contours_fichier}")
        ds = lire_era5(dossier)
    except ErreurMeteo as exc:
        journal(
            "ERROR", "entrée inexploitable : lancer src/ingestion/fetch_era5.py", erreur=str(exc)
        )
        return 1
    contours = lire_contours(contours_fichier, departements)
    manquants = sorted(set(departements) - set(contours))
    if manquants:
        journal("ERROR", "départements absents du fichier de contours", departements=manquants)
        return 1
    points = pd.DataFrame(
        [
            (round(float(la), 2), round(float(lo), 2))
            for la in ds["latitude"].values
            for lo in ds["longitude"].values
        ],
        columns=["lat", "lon"],
    )
    poids = calculer_poids(points, contours, journal)
    ecrire(
        racine / chemins["data_interim"] / POIDS_NOM,
        poids.to_csv(index=False, lineterminator="\n", float_format="%.6f").encode("utf-8"),
    )
    horaire = series_departementales(ds, poids, departements)
    journal.nb_lignes_downloaded = int(ds.sizes["time"])
    controler_plages(horaire, journal)

    debut = date.fromisocalendar(
        int(config["periode"]["debut"][:4]), int(config["periode"]["debut"][6:]), 1
    )
    fin_cfg = date.fromisocalendar(
        int(config["periode"]["fin"][:4]), int(config["periode"]["fin"][6:]), 7
    )
    fin = min(fin_cfg, horaire["time"].max().date())
    horaire = horaire[
        (horaire["time"] >= pd.Timestamp(debut))
        & (horaire["time"] < pd.Timestamp(fin + timedelta(days=1)))
    ]
    semaines = sorted(
        {
            semaine_iso(pd.Timestamp(debut + timedelta(days=i)))
            for i in range((fin - debut).days + 1)
        }
    )
    hebdo = agreger_semaine(horaire, departements, semaines)
    moyennes = ["temperature_mean", "humidity_mean"]
    part = float(hebdo[moyennes].isna().sum().sum() / (len(hebdo) * 2)) if len(hebdo) else 1.0
    hors_hebdo = int(
        (~hebdo["temperature_mean"].dropna().between(*PLAGES["temperature"])).sum()
        + (~hebdo["humidity_mean"].dropna().between(0, 100)).sum()
    )
    ecrire(
        racine / chemins["data_clean"] / SORTIE_NOM,
        hebdo.to_csv(index=False, lineterminator="\n", float_format="%.4f").encode("utf-8"),
    )
    journal(
        "INFO" if part < 0.02 and not hors_hebdo else "WARNING",
        "fin de l'agrégation météo",
        nb_lignes=len(hebdo),
        semaines=len(semaines),
        part_manquante=round(part, 6),
        moyennes_hebdomadaires_hors_plage=hors_hebdo,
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
