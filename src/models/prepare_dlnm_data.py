"""Export des données du modèle DLNM, un fichier par département (PULMO-025).

Entrée : data/merged/data_merged.csv (PULMO-016).
Sorties :
- data/dlnm/dept_<code>.csv pour les 8 départements, une ligne par semaine ISO de la période
  d'étude (config.yaml), triée et sans trou : une semaine absente est insérée avec des valeurs
  manquantes (NA) pour que les retards construits en R par dlnm::crossbasis restent alignés ;
- data/dlnm/README_dlnm_data.md : description des colonnes.
Journal : logs/prepare_dlnm_data.log (JSON Lines).

Les 15 colonnes : semaine, time (1 à n), taux_asthme, pm25_mean, no2_mean, o3_mean,
pollen_total, temperature_mean, humidity_mean, ira_lag0, vacances, ferie, periode_covid,
week_of_year, population. Les retards ne sont pas exportés : crossbasis les construit à partir
des séries. Aucune transformation n'est appliquée (log(taux_asthme + 1) est fait en R).
Format lisible directement par read.csv : NA pour les valeurs manquantes, TRUE et FALSE pour les
indicateurs.

Usage (à la racine du projet) : python src/models/prepare_dlnm_data.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/prepare_dlnm_data.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

COLONNES = [
    "semaine",
    "time",
    "taux_asthme",
    "pm25_mean",
    "no2_mean",
    "o3_mean",
    "pollen_total",
    "temperature_mean",
    "humidity_mean",
    "ira_lag0",
    "vacances",
    "ferie",
    "periode_covid",
    "week_of_year",
    "population",
]
INDICATEURS = ["vacances", "ferie", "periode_covid"]
SEUIL_MANQUANT = 0.05
ENTREE_RELATIVE = Path("merged") / "data_merged.csv"  # sous le dossier parent de data/clean
DOSSIER_RELATIF = Path("dlnm")
JOURNAL_NOM = "prepare_dlnm_data.log"

DESCRIPTION = [
    ("semaine", "Semaine ISO AAAA-Www (lundi au dimanche)", "—", "calendrier ISO 8601"),
    (
        "time",
        "Indice de la semaine, de 1 à n sans trou ; sert à la spline du temps",
        "—",
        "calculé",
    ),
    (
        "taux_asthme",
        "Taux de passages aux urgences pour asthme, tous âges (variable à expliquer)",
        "pour 100 000 passages",
        "Odissé, OSCOUR® (PULMO-007, PULMO-008)",
    ),
    ("pm25_mean", "Concentration moyenne hebdomadaire de PM2.5", "µg/m³", "CAMS (PULMO-009)"),
    ("no2_mean", "Concentration moyenne hebdomadaire de NO2", "µg/m³", "CAMS (PULMO-009)"),
    ("o3_mean", "Concentration moyenne hebdomadaire d'O3", "µg/m³", "CAMS (PULMO-009)"),
    (
        "pollen_total",
        "Somme des concentrations de 6 espèces de pollen ; NA avant 2023-W50 (archive CAMS)",
        "grains/m³",
        "CAMS, prévisions J0 (PULMO-077)",
    ),
    ("temperature_mean", "Température moyenne à 2 m", "°C", "ERA5 (PULMO-010)"),
    ("humidity_mean", "Humidité relative moyenne (formule de Magnus)", "%", "ERA5 (PULMO-010)"),
    (
        "ira_lag0",
        "Incidence des infections respiratoires aiguës en Île-de-France, même semaine",
        "cas pour 100 000 habitants",
        "Réseau Sentinelles (PULMO-011)",
    ),
    (
        "vacances",
        "Au moins un jour de vacances scolaires de la zone C dans la semaine",
        "TRUE / FALSE",
        "Éducation nationale (PULMO-012)",
    ),
    (
        "ferie",
        "Au moins un jour férié national dans la semaine",
        "TRUE / FALSE",
        "holidays (PULMO-013)",
    ),
    ("periode_covid", "Semaine des années ISO 2020 ou 2021", "TRUE / FALSE", "calculé (PULMO-015)"),
    ("week_of_year", "Numéro de la semaine ISO", "1 à 53", "calendrier ISO 8601"),
    ("population", "Population du département au 1er janvier", "habitants", "INSEE (PULMO-014)"),
]


class ErreurPreparation(Exception):
    """Entrée absente ou incomplète."""


def lundi(semaine: str) -> date:
    return date.fromisocalendar(int(semaine[:4]), int(semaine[6:]), 1)


def semaines_entre(debut: str, fin: str) -> list[str]:
    jour, dernier, noms = lundi(debut), lundi(fin), []
    while jour <= dernier:
        annee, numero, _ = jour.isocalendar()
        noms.append(f"{annee}-W{numero:02d}")
        jour += timedelta(days=7)
    return noms


def preparer(fusion: pd.DataFrame, departement: str, semaines: list[str]) -> pd.DataFrame:
    """Table DLNM d'un département : séquence complète des semaines, 15 colonnes."""
    sources = {"ira_lag0": "ira_incidence_regional"}
    requises = [sources.get(c, c) for c in COLONNES if c not in ("semaine", "time", "week_of_year")]
    manquantes = sorted(set(requises) - set(fusion.columns))
    if manquantes:
        raise ErreurPreparation(f"colonnes absentes de data_merged.csv : {manquantes}")
    dep = fusion[fusion["departement"] == departement]
    if dep["semaine"].duplicated().any():
        raise ErreurPreparation(f"semaine dupliquée pour le département {departement}")
    table = dep.set_index("semaine").reindex(semaines).rename_axis("semaine").reset_index()
    table["ira_lag0"] = table["ira_incidence_regional"]
    table["time"] = range(1, len(table) + 1)
    table["week_of_year"] = table["semaine"].str[6:].astype(int)
    for colonne in INDICATEURS:
        table[colonne] = table[colonne].map(
            {True: "TRUE", False: "FALSE", "True": "TRUE", "False": "FALSE"}
        )
    return table[COLONNES]


def part_manquante(table: pd.DataFrame) -> float:
    """Somme des NA divisée par lignes × colonnes, pollen exclu."""
    hors_pollen = table.drop(columns="pollen_total")
    return float(hors_pollen.isna().sum().sum() / (hors_pollen.shape[0] * hors_pollen.shape[1]))


def documentation(semaines: list[str], parts: dict[str, float], pollen: dict[str, float]) -> str:
    lignes = [
        "# Données du modèle DLNM",
        "",
        (
            "Fichiers produits par `src/models/prepare_dlnm_data.py` (ticket PULMO-025) à partir de "
            "`data/merged/data_merged.csv`. Ne pas modifier à la main : relancer le script."
        ),
        "",
        (
            f"- **Fichiers** : `dept_<code>.csv` pour les {len(parts)} départements "
            f"({', '.join(parts)})."
        ),
        (
            f"- **Période** : {semaines[0]} à {semaines[-1]}, {len(semaines)} semaines par département, "
            "triées et sans trou (une semaine absente de la source serait insérée avec des NA)."
        ),
        (
            "- **Format** : CSV, séparateur virgule, en-tête, `NA` pour les valeurs manquantes, `TRUE` et "
            '`FALSE` pour les indicateurs : `read.csv("data/dlnm/dept_75.csv")` suffit.'
        ),
        (
            "- **Retards** : non exportés. `dlnm::crossbasis` les construit à partir des séries "
            "(retards de 0 à `dlnm.lags_max` semaines, config.yaml) ; les `lags_max` premières semaines "
            "de chaque département n'ont donc pas de retards complets et sont écartées par le modèle."
        ),
        "",
        "## Colonnes",
        "",
        "| Colonne | Description | Unité | Source |",
        "|---|---|---|---|",
        *[f"| `{n}` | {d} | {u} | {s} |" for n, d, u, s in DESCRIPTION],
        "",
        "## Transformation recommandée",
        "",
        (
            "Le taux d'asthme est asymétrique à droite (asymétrie 0,91 ; PULMO-020). Modéliser "
            "**log(taux_asthme + 1)** avec une famille gaussienne, comme le prévoit `config.yaml` "
            "(`dlnm.family`). La constante 1 évite log(0) et reste négligeable devant la médiane du taux "
            "(environ 1 400 pour 100 000 passages). La transformation n'est pas appliquée dans les fichiers."
        ),
        "",
        "```r",
        'donnees <- read.csv("data/dlnm/dept_75.csv")',
        "donnees$y <- log(donnees$taux_asthme + 1)",
        "```",
        "",
        "## Valeurs manquantes",
        "",
        (
            "Part de valeurs manquantes hors pollen (somme des NA divisée par lignes × colonnes) et part de "
            "semaines sans pollen. Seuil d'avertissement : 5 % hors pollen."
        ),
        "",
        "| Département | Manquant hors pollen | Semaines sans pollen |",
        "|---|---|---|",
        *[
            f"| {d} | {100 * parts[d]:.2f} % | {100 * pollen[d]:.1f} % |".replace(".", ",")
            for d in parts
        ],
        "",
        (
            "Le pollen n'existe dans CAMS qu'à partir de 2023-W50 : il est réservé à l'analyse de "
            "sensibilité (PULMO-031, docs/decisions/source_pollen.md)."
        ),
        "",
    ]
    return "\n".join(lignes)


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    donnees = racine / Path(chemins["data_clean"]).parent
    entree, dossier = donnees / ENTREE_RELATIVE, donnees / DOSSIER_RELATIF
    journal("INFO", "début de la préparation des données DLNM", entree=str(entree))
    if not entree.is_file():
        journal(
            "ERROR",
            "fichier introuvable : lancer src/processing/merge_data.py",
            fichier=str(entree),
        )
        print(f"Fichier introuvable : {entree}", file=sys.stderr)
        return 1
    fusion = pd.read_csv(entree, dtype={"departement": str, "semaine": str})
    semaines = semaines_entre(config["periode"]["debut"], config["periode"]["fin"])
    parts, pollen = {}, {}
    try:
        for departement in config["departements"]:
            table = preparer(fusion, departement, semaines)
            inserees = int(table["taux_asthme"].isna().sum())
            parts[departement] = part_manquante(table)
            pollen[departement] = float(table["pollen_total"].isna().mean())
            ecrire(
                dossier / f"dept_{departement}.csv",
                table.to_csv(
                    index=False, lineterminator="\n", na_rep="NA", float_format="%.4f"
                ).encode("utf-8"),
            )
            journal(
                "INFO" if parts[departement] < SEUIL_MANQUANT else "WARNING",
                "département exporté"
                if parts[departement] < SEUIL_MANQUANT
                else "part de valeurs manquantes supérieure à 5 % (hors pollen)",
                departement=departement,
                lignes=len(table),
                semaines_sans_taux=inserees,
                part_manquante_hors_pollen=round(parts[departement], 4),
                part_sans_pollen=round(pollen[departement], 4),
            )
    except ErreurPreparation as exc:
        journal("ERROR", "préparation impossible", erreur=str(exc))
        print(f"Préparation impossible : {exc}", file=sys.stderr)
        return 1
    ecrire(dossier / "README_dlnm_data.md", documentation(semaines, parts, pollen).encode("utf-8"))
    journal.nb_lignes_downloaded = len(fusion)
    journal("INFO", "fin de la préparation", fichiers=len(parts), semaines=len(semaines))
    print(
        f"{len(parts)} fichiers data/dlnm/dept_*.csv, {len(semaines)} semaines chacun "
        f"({semaines[0]} à {semaines[-1]}), manquant hors pollen au plus {100 * max(parts.values()):.2f} %"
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
