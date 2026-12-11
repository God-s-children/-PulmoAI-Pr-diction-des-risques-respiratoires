"""Fusion des 9 tables nettoyées par département et par semaine ISO (PULMO-016).

Entrées (data/clean/) : oscour_clean, pollution_semaine, pollen_semaine, meteo_semaine,
sentinelles_semaine, vacances_semaine, feries_semaine, covid_semaine, population_semaine.

Méthode :
- clé : departement (chaîne de 2 caractères) et semaine (AAAA-Www), vérifiée unique dans
  chaque table avant la jointure ;
- jointure à gauche depuis oscour_clean (table principale) : toutes ses lignes sont gardées,
  dans le même nombre ;
- noms canoniques fixés ici pour tous les tickets suivants (taux_asthme, pm25_mean, no2_mean,
  o3_mean, pollen_total, temperature_mean, humidity_mean, ira_incidence_regional, vacances,
  ferie, periode_covid, population) ;
- aucune imputation : les valeurs manquantes restent vides et sont rapportées.

Sortie : data/merged/data_merged.csv, triée par departement puis semaine.
Rapport de couverture : logs/merge_report.log (JSON Lines) : part de lignes complètes par
département (hors pollen, puis avec pollen) et part de valeurs manquantes par colonne.

Usage (à la racine du projet) : python src/processing/merge_data.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/processing/merge_data.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

CLE = ["departement", "semaine"]
FORMAT_SEMAINE = r"\d{4}-W(0[1-9]|[1-4]\d|5[0-3])"
CANONIQUES = [
    "taux_asthme",
    "pm25_mean",
    "no2_mean",
    "o3_mean",
    "pollen_total",
    "temperature_mean",
    "humidity_mean",
    "ira_incidence_regional",
    "vacances",
    "ferie",
    "periode_covid",
    "population",
]
BOOLEENS = ("is_outlier", "is_masked", "is_imputed", "vacances", "ferie", "periode_covid")
SEUIL_COMPLETES = 0.90  # lignes complètes attendues hors pollen
SORTIE_RELATIVE = Path("merged") / "data_merged.csv"  # sous le dossier parent de data/clean
JOURNAL_NOM = "merge_report.log"


@dataclass(frozen=True)
class Table:
    """Table à joindre : fichier de data/clean et renommages de colonnes."""

    nom: str
    renommer: dict[str, str] = field(default_factory=dict)


PRINCIPALE = Table("oscour_clean", {"taux_passages_asthme_sau": "taux_asthme"})
SECONDAIRES = [
    Table("pollution_semaine"),
    Table("pollen_semaine"),
    Table("meteo_semaine"),
    Table("sentinelles_semaine", {"source": "source_ira"}),
    Table("vacances_semaine", {"zone": "zone_vacances"}),
    Table("feries_semaine"),
    Table("covid_semaine"),
    Table("population_semaine", {"annee": "annee_population"}),
]


class ErreurFusion(Exception):
    """Table absente, clé invalide ou dupliquée, colonne en conflit ou canonique manquante."""


def lire_table(dossier: Path, table: Table) -> pd.DataFrame:
    """Lit une table, normalise la clé et applique les renommages ; vérifie la clé."""
    chemin = dossier / f"{table.nom}.csv"
    if not chemin.is_file():
        raise ErreurFusion(f"table introuvable : {chemin}")
    df = pd.read_csv(chemin, dtype={"departement": str, "semaine": str})
    manquantes = [c for c in CLE if c not in df.columns]
    if manquantes:
        raise ErreurFusion(f"{table.nom} : colonnes de clé absentes {manquantes}")
    df["departement"] = df["departement"].str.strip().str.zfill(2)
    invalides = df.loc[~df["semaine"].str.fullmatch(FORMAT_SEMAINE, na=False), "semaine"]
    if len(invalides):
        raise ErreurFusion(
            f"{table.nom} : semaines au format invalide, ex. {invalides.head(3).tolist()}"
        )
    doublons = df[df.duplicated(CLE, keep=False)]
    if len(doublons):
        raise ErreurFusion(
            f"{table.nom} : clé (departement, semaine) dupliquée, "
            f"ex. {doublons[CLE].head(3).values.tolist()}"
        )
    for colonne in BOOLEENS:
        if colonne in df.columns and not pd.api.types.is_bool_dtype(df[colonne]):
            df[colonne] = df[colonne].map({"True": True, "False": False, True: True, False: False})
    return df.rename(columns=table.renommer)


def fusionner(principale: pd.DataFrame, secondaires: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Jointure à gauche successive depuis la table principale ; refuse les conflits de noms."""
    fusion = principale
    for nom, df in secondaires.items():
        conflits = sorted((set(df.columns) & set(fusion.columns)) - set(CLE))
        if conflits:
            raise ErreurFusion(f"{nom} : colonnes déjà présentes {conflits}")
        fusion = fusion.merge(df, on=CLE, how="left", validate="one_to_one")
    if len(fusion) != len(principale):
        raise ErreurFusion("la fusion a changé le nombre de lignes de oscour_clean")
    absentes = [c for c in CANONIQUES if c not in fusion.columns]
    if absentes:
        raise ErreurFusion(f"colonnes canoniques absentes : {absentes}")
    autres = [c for c in fusion.columns if c not in CLE + CANONIQUES]
    return fusion[CLE + CANONIQUES + autres].sort_values(CLE).reset_index(drop=True)


def colonnes_pollen(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c.startswith("pollen_")]


def rapport(df: pd.DataFrame, secondaires: dict[str, pd.DataFrame], journal: Journal) -> float:
    """Écrit la couverture dans le journal ; renvoie la part de lignes complètes hors pollen."""
    sans_pollen = df.drop(columns=colonnes_pollen(df))
    completes = sans_pollen.notna().all(axis=1)
    completes_pollen = df.notna().all(axis=1)
    for nom, table in secondaires.items():
        cles = set(map(tuple, table[CLE].values))
        absentes = [k for k in map(tuple, df[CLE].values) if k not in cles]
        journal(
            "INFO" if not absentes else "WARNING",
            "lignes de oscour_clean sans correspondance",
            table=nom,
            nombre=len(absentes),
            exemples=[list(k) for k in absentes[:5]],
        )
    for departement, groupe in df.groupby("departement"):
        journal(
            "INFO",
            "lignes complètes par département",
            departement=departement,
            lignes=len(groupe),
            pct_completes_hors_pollen=round(100 * float(completes[groupe.index].mean()), 2),
            pct_completes_avec_pollen=round(100 * float(completes_pollen[groupe.index].mean()), 2),
        )
    manquantes = (100 * df.isna().mean()).round(2)
    journal(
        "INFO",
        "valeurs manquantes par colonne (%)",
        **{c: float(v) for c, v in manquantes.items() if c not in colonnes_pollen(df)},
    )
    pollen = df[colonnes_pollen(df)]
    disponibles = df.loc[pollen["pollen_total"].notna(), "semaine"]
    journal(
        "INFO",
        "couverture du pollen, rapportée à part (source PULMO-077)",
        pct_manquant={c: float(manquantes[c]) for c in pollen.columns},
        premiere_semaine=disponibles.min() if len(disponibles) else None,
        derniere_semaine=disponibles.max() if len(disponibles) else None,
    )
    part = float(completes.mean())
    journal(
        "INFO" if part >= SEUIL_COMPLETES else "WARNING",
        "fin de la fusion",
        nb_lignes=len(df),
        nb_colonnes=df.shape[1],
        pct_completes_hors_pollen=round(100 * part, 2),
        pct_completes_avec_pollen=round(100 * float(completes_pollen.mean()), 2),
        seuil_pct=100 * SEUIL_COMPLETES,
        imputation="aucune",
    )
    return part


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    dossier = racine / chemins["data_clean"]
    sortie = racine / Path(chemins["data_clean"]).parent / SORTIE_RELATIVE
    journal("INFO", "début de la fusion", dossier=str(dossier))
    try:
        principale = lire_table(dossier, PRINCIPALE)
        secondaires = {t.nom: lire_table(dossier, t) for t in SECONDAIRES}
        fusion = fusionner(principale, secondaires)
    except ErreurFusion as exc:
        journal("ERROR", "fusion impossible", erreur=str(exc))
        print(f"Fusion impossible : {exc}", file=sys.stderr)
        return 1
    journal.nb_lignes_downloaded = len(fusion)
    ecrire(
        sortie, fusion.to_csv(index=False, lineterminator="\n", float_format="%.4f").encode("utf-8")
    )
    part = rapport(fusion, secondaires, journal)
    print(
        f"{sortie.relative_to(racine)} : {len(fusion)} lignes, {fusion.shape[1]} colonnes, "
        f"{part:.1%} de lignes complètes hors pollen"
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
