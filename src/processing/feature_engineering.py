"""Variables dérivées pour les modèles : retards, variables cycliques, moyennes mobiles (PULMO-017).

Entrée : data/merged/data_merged.csv (PULMO-016). Sortie : data/features/features.csv, triée
par departement puis semaine, avec toutes les colonnes d'origine suivies des variables dérivées.
Description de chaque colonne : docs/features.md. Journal : logs/feature_engineering.log.

Règles :
- tous les calculs se font par département, sur l'axe des semaines ISO réelles : le retard k
  de la semaine t est la valeur de la semaine t - k du même département (vide si cette semaine
  manque), jamais la ligne précédente du fichier ;
- aucune variable ne dépend d'une semaine postérieure à t (retards >= 0, moyennes mobiles
  arrière sur la semaine courante et les précédentes) ;
- taux_asthme n'a que des retards strictement passés (1 à 4) : le retard 0 serait la cible ;
- les 4 premières semaines de chaque département, où les retards ne sont pas définis, sont
  supprimées et non imputées ; les autres valeurs manquantes (pollen) restent vides.

Usage (à la racine du projet) :
    python src/processing/feature_engineering.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/processing/feature_engineering.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

CLE = ["departement", "semaine"]
# nom court -> (colonne source, retards)
RETARDS = {
    "pm25": ("pm25_mean", range(5)),
    "no2": ("no2_mean", range(5)),
    "o3": ("o3_mean", range(5)),
    "temperature": ("temperature_mean", range(5)),
    "humidity": ("humidity_mean", range(5)),
    "ira": ("ira_incidence_regional", range(2)),
    "pollen": ("pollen_total", range(2)),
    "taux_asthme": ("taux_asthme", range(1, 5)),  # strictement passés
}
MOYENNES_MOBILES = {"pm25": "pm25_mean", "no2": "no2_mean", "o3": "o3_mean"}
FENETRES = (2, 4)
SEMAINES_PAR_AN = 52.18
SEMAINES_SUPPRIMEES = 4
ENTREE_RELATIVE = Path("merged") / "data_merged.csv"  # sous le dossier parent de data/clean
SORTIE_RELATIVE = Path("features") / "features.csv"
JOURNAL_NOM = "feature_engineering.log"


class ErreurVariables(Exception):
    """Entrée absente ou incomplète."""


def indice_semaine(semaine: str) -> int:
    """Numéro absolu de la semaine ISO (lundi en jours depuis l'an 1, divisé par 7)."""
    return date.fromisocalendar(int(semaine[:4]), int(semaine[6:]), 1).toordinal() // 7


def numero_semaine(semaine: str) -> int:
    return int(semaine[6:])


def decaler(df: pd.DataFrame, colonne: str, k: int) -> pd.Series:
    """Valeur de `colonne` à la semaine t - k du même département, alignée sur df."""
    source = df[["departement", "_t", colonne]].copy()
    source["_t"] = source["_t"] + k
    fusion = df[["departement", "_t"]].merge(source, on=["departement", "_t"], how="left")
    return pd.Series(fusion[colonne].to_numpy(), index=df.index, name=colonne)


def creer_variables(fusion: pd.DataFrame) -> pd.DataFrame:
    """Ajoute retards, variables cycliques et moyennes mobiles, puis retire les 4 premières
    semaines de chaque département."""
    manquantes = sorted(({s for s, _ in RETARDS.values()} | set(CLE)) - set(fusion.columns))
    if manquantes:
        raise ErreurVariables(f"colonnes absentes de data_merged.csv : {manquantes}")
    if fusion.duplicated(CLE).any():
        raise ErreurVariables("clé (departement, semaine) dupliquée dans data_merged.csv")
    df = fusion.sort_values(CLE).reset_index(drop=True)
    df["_t"] = df["semaine"].map(indice_semaine)
    nouvelles: dict[str, pd.Series] = {}
    for court, (source, retards) in RETARDS.items():
        for k in retards:
            nouvelles[f"{court}_lag{k}"] = decaler(df, source, k)
    semaine = df["semaine"].map(numero_semaine)
    nouvelles["week_of_year"] = semaine
    nouvelles["week_of_year_sin"] = np.sin(2 * math.pi * semaine / SEMAINES_PAR_AN)
    nouvelles["week_of_year_cos"] = np.cos(2 * math.pi * semaine / SEMAINES_PAR_AN)
    for court in MOYENNES_MOBILES:
        for fenetre in FENETRES:
            retards = pd.concat([nouvelles[f"{court}_lag{k}"] for k in range(fenetre)], axis=1)
            # moyenne arrière complète : vide si une des semaines de la fenêtre manque
            nouvelles[f"{court}_ma{fenetre}"] = retards.mean(axis=1, skipna=False)
    df = pd.concat([df, pd.DataFrame(nouvelles)], axis=1)
    premiere = df.groupby("departement")["_t"].transform("min")
    garde = df["_t"] >= premiere + SEMAINES_SUPPRIMEES
    return df[garde].drop(columns="_t").reset_index(drop=True)


def colonnes_derivees() -> list[str]:
    noms = [f"{c}_lag{k}" for c, (_, retards) in RETARDS.items() for k in retards]
    noms += ["week_of_year", "week_of_year_sin", "week_of_year_cos"]
    return noms + [f"{c}_ma{f}" for c in MOYENNES_MOBILES for f in FENETRES]


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    donnees = racine / Path(chemins["data_clean"]).parent
    entree, sortie = donnees / ENTREE_RELATIVE, donnees / SORTIE_RELATIVE
    journal("INFO", "début de la création des variables", entree=str(entree))
    if not entree.is_file():
        journal(
            "ERROR",
            "fichier introuvable : lancer src/processing/merge_data.py",
            fichier=str(entree),
        )
        print(f"Fichier introuvable : {entree}", file=sys.stderr)
        return 1
    fusion = pd.read_csv(entree, dtype={"departement": str, "semaine": str})
    try:
        variables = creer_variables(fusion)
    except ErreurVariables as exc:
        journal("ERROR", "création des variables impossible", erreur=str(exc))
        print(f"Création des variables impossible : {exc}", file=sys.stderr)
        return 1
    journal.nb_lignes_downloaded = len(fusion)
    ecrire(
        sortie,
        variables.to_csv(index=False, lineterminator="\n", float_format="%.6f").encode("utf-8"),
    )
    derivees = colonnes_derivees()
    manquant = (100 * variables[derivees].isna().mean()).round(2)
    journal(
        "INFO",
        "fin de la création des variables",
        lignes_entree=len(fusion),
        lignes_sortie=len(variables),
        lignes_supprimees=len(fusion) - len(variables),
        colonnes=variables.shape[1],
        variables_derivees=len(derivees),
        pct_manquant_derivees={c: float(v) for c, v in manquant.items() if v > 0},
    )
    print(
        f"{sortie.relative_to(racine)} : {len(variables)} lignes, {variables.shape[1]} colonnes "
        f"dont {len(derivees)} dérivées ({len(fusion) - len(variables)} lignes supprimées)"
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
