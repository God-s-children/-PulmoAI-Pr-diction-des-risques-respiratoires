"""Graphiques SHAP du modèle XGBoost : résumé global, cascades, dépendances (PULMO-042).

Entrées (PULMO-041) : models/shap_values_test.npy, models/shap_feature_names.json,
models/shap_expected_value.json, models/shap_rows_test.csv, et data/models/test.csv (PULMO-035).
Sorties, toutes en PNG à 300 points par pouce dans docs/figures/ :
- shap_summary.png : résumé en nuage de points des 20 variables les plus importantes ;
- shap_waterfall_{i}.png : 5 cascades pour 5 départements et 5 semaines variés (i = indice de ligne) ;
- shap_dependence_{variable}.png : 6 dépendances (PM2.5, NO2, O3 aux retards 0 et 1), colorées
  par temperature_lag0.
Sont aussi écrits models/shap_importance.csv (moyenne des valeurs SHAP absolues par variable)
et le journal logs/visualize_shap.log.

Usage (à la racine du projet) :
    python src/models/visualize_shap.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/visualize_shap.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.models import baselines as bl
from src.models import train_xgboost as tx
from src.utils.journal import Journal

DPI = 300
MAX_AFFICHAGE = 20
NB_CASCADES = 5
VARIABLES_DEPENDANCE = ["pm25_lag0", "no2_lag0", "o3_lag0", "pm25_lag1", "no2_lag1", "o3_lag1"]
INTERACTION = "temperature_lag0"
FIGURES_RELATIVES = Path("docs") / "figures"
JOURNAL_NOM = "visualize_shap.log"


class ErreurVisualisation(Exception):
    """Fichiers SHAP absents ou incohérents avec le jeu de test."""


def charger(racine: Path, chemins: dict) -> tuple[np.ndarray, pd.DataFrame, float, pd.DataFrame]:
    """Valeurs SHAP, matrice des variables alignée ligne à ligne, valeur de base, lignes."""
    modeles = racine / chemins["models"]
    jeux = racine / Path(chemins["data_clean"]).parent / bl.JEUX_RELATIFS
    requis = [
        modeles / "shap_values_test.npy",
        modeles / "shap_feature_names.json",
        modeles / "shap_expected_value.json",
        modeles / "shap_rows_test.csv",
        jeux / "test.csv",
    ]
    absents = [str(c) for c in requis if not c.is_file()]
    if absents:
        raise ErreurVisualisation(f"fichiers introuvables, lancer compute_shap.py : {absents}")
    valeurs = np.load(requis[0])
    noms = json.loads(requis[1].read_text(encoding="utf-8"))
    base = float(json.loads(requis[2].read_text(encoding="utf-8"))["expected_value"])
    lignes = pd.read_csv(requis[3], dtype=str)
    test = pd.read_csv(requis[4], dtype={"departement": str, "semaine": str})
    if valeurs.shape != (len(lignes), len(noms)):
        raise ErreurVisualisation(
            f"forme {valeurs.shape} incohérente avec {len(lignes)} lignes et {len(noms)} variables"
        )
    alignees = lignes.merge(test, on=["departement", "semaine"], how="left", validate="one_to_one")
    if alignees[tx.CIBLE].isna().any():
        raise ErreurVisualisation("des lignes expliquées sont absentes du jeu de test")
    x = tx.matrice(alignees, noms)
    return valeurs, x, base, lignes


def importance(valeurs: np.ndarray, noms: list[str]) -> pd.Series:
    return pd.Series(np.abs(valeurs).mean(axis=0), index=noms).sort_values(ascending=False)


def choisir_exemples(lignes: pd.DataFrame, nombre: int = NB_CASCADES) -> list[int]:
    """Un indice par département choisi à intervalles réguliers, à une semaine différente pour
    chacun (du début à la fin de la période de test), soit des saisons et des lieux variés."""
    departements = sorted(lignes["departement"].unique())
    choisis = [
        departements[round(k * (len(departements) - 1) / max(nombre - 1, 1))] for k in range(nombre)
    ]
    indices = []
    for k, dep in enumerate(dict.fromkeys(choisis)):
        sous = lignes[lignes["departement"] == dep].sort_values("semaine")
        position = round(k * (len(sous) - 1) / max(nombre - 1, 1))
        indices.append(int(sous.index[position]))
    reste = [i for i in lignes.index if i not in indices]
    while len(indices) < min(nombre, len(lignes)):  # moins de départements que de cascades
        indices.append(int(reste.pop(len(reste) // 2)))
    return indices


def enregistrer(figure, chemin: Path) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_name(chemin.stem + ".tmp.png")
    figure.savefig(temporaire, dpi=DPI, bbox_inches="tight")
    plt.close(figure)
    temporaire.replace(chemin)


def tracer_resume(valeurs: np.ndarray, x: pd.DataFrame, dossier: Path) -> Path:
    shap.summary_plot(valeurs, x, plot_type="dot", max_display=MAX_AFFICHAGE, show=False)
    figure = plt.gcf()
    figure.suptitle("Valeurs SHAP sur le jeu de test (échelle log(taux + 1))", fontsize=11, y=1.02)
    chemin = dossier / "shap_summary.png"
    enregistrer(figure, chemin)
    return chemin


def tracer_cascades(
    valeurs: np.ndarray, x: pd.DataFrame, base: float, lignes: pd.DataFrame, dossier: Path
) -> list[Path]:
    chemins = []
    for i in choisir_exemples(lignes):
        explication = shap.Explanation(
            values=valeurs[i],
            base_values=base,
            data=x.iloc[i].to_numpy(),
            feature_names=list(x.columns),
        )
        shap.waterfall_plot(explication, max_display=12, show=False)
        figure = plt.gcf()
        prediction = base + float(valeurs[i].sum())
        figure.suptitle(
            f"Département {lignes.at[i, 'departement']}, semaine {lignes.at[i, 'semaine']} : "
            f"f(x) = {prediction:.3f}, soit un taux prédit de {np.exp(prediction) - 1:.0f}",
            fontsize=10,
        )
        chemin = dossier / f"shap_waterfall_{i}.png"
        enregistrer(figure, chemin)
        chemins.append(chemin)
    return chemins


def tracer_dependances(valeurs: np.ndarray, x: pd.DataFrame, dossier: Path) -> list[Path]:
    absentes = [v for v in [*VARIABLES_DEPENDANCE, INTERACTION] if v not in x.columns]
    if absentes:
        raise ErreurVisualisation(f"variables absentes des valeurs SHAP : {absentes}")
    chemins = []
    for variable in VARIABLES_DEPENDANCE:
        shap.dependence_plot(variable, valeurs, x, interaction_index=INTERACTION, show=False)
        figure = plt.gcf()
        figure.axes[0].set_title(
            f"Dépendance SHAP de {variable}, couleur : {INTERACTION}", fontsize=10
        )
        chemin = dossier / f"shap_dependence_{variable}.png"
        enregistrer(figure, chemin)
        chemins.append(chemin)
    return chemins


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    debut = time.perf_counter()
    try:
        valeurs, x, base, lignes = charger(racine, chemins)
        dossier = racine / FIGURES_RELATIVES
        figures = [tracer_resume(valeurs, x, dossier)]
        figures += tracer_cascades(valeurs, x, base, lignes, dossier)
        figures += tracer_dependances(valeurs, x, dossier)
    except (ErreurVisualisation, tx.ErreurXgboost) as exc:
        journal("ERROR", "visualisations SHAP impossibles", erreur=str(exc))
        print(f"Visualisations SHAP impossibles : {exc}", file=sys.stderr)
        return 1
    rang = importance(valeurs, list(x.columns))
    sortie = racine / chemins["models"] / "shap_importance.csv"
    temporaire = sortie.with_suffix(".csv.tmp")
    rang.rename_axis("variable").rename("moyenne_shap_absolue").to_csv(
        temporaire, lineterminator="\n"
    )
    temporaire.replace(sortie)
    duree = time.perf_counter() - debut
    journal(
        "INFO",
        "visualisations SHAP enregistrées",
        figures=[str(f.relative_to(racine)) for f in figures],
        variables_principales=rang.head(5).round(4).to_dict(),
        duree_secondes=round(duree, 1),
    )
    print(f"{len(figures)} graphiques SHAP à {DPI} ppp dans {FIGURES_RELATIVES} en {duree:.1f} s")
    print("Variables les plus importantes (moyenne des |SHAP|) :")
    for variable, valeur in rang.head(5).items():
        print(f"  {variable:<20} {valeur:.4f}")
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
