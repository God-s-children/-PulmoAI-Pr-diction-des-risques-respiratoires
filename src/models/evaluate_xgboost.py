"""Validation finale du XGBoost optimisé et analyse des résidus (PULMO-039).

Entrées : models/xgboost_optimized_v1.pkl et models/xgboost_optimized_metadata.json (PULMO-038),
data/models/train.csv et data/models/test.csv (PULMO-035). Le modèle n'est pas réentraîné.

Sorties :
- models/xgboost_final_metrics.csv : RMSE, MAE, R2 et MAPE sur le jeu de test, échelle du taux ;
- docs/figures/xgboost_obs_vs_pred.png et quatre graphiques de résidus
  docs/figures/xgboost_residuals_{histogramme,qq,predictions,acf}.png ;
- docs/xgboost_evaluation.md : métriques, contrôle du sur-apprentissage, tests de Shapiro et
  Wilk (normalité) et de Breusch et Pagan (hétéroscédasticité), autocorrélation par département ;
- journal logs/evaluate_xgboost.log.

Sur-apprentissage : la RMSE (échelle du taux) est calculée sur l'entraînement, sur les plis de
validation de PULMO-038 (même découpage par semaines, modèle réajusté sur chaque pli avec les
meilleurs paramètres) et sur le test. SUCCESS si RMSE test / RMSE validation croisée < 1,2,
WARNING sinon. Le rapport test / entraînement est rapporté à titre indicatif : il est
naturellement élevé pour des arbres de décision.

Usage (à la racine du projet) :
    python src/models/evaluate_xgboost.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from datetime import UTC, datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xgboost
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox, het_breuschpagan
from statsmodels.tools import add_constant

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/evaluate_xgboost.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.models import baselines as bl
from src.models import optimize_xgboost as ox
from src.models import train_xgboost as tx
from src.utils.journal import Journal

SEUIL_RAPPORT = 1.2
RETARDS_ACF = 10
JOURNAL_NOM = "evaluate_xgboost.log"
FIGURES = {
    "obs_vs_pred": "xgboost_obs_vs_pred.png",
    "histogramme": "xgboost_residuals_histogramme.png",
    "qq": "xgboost_residuals_qq.png",
    "predictions": "xgboost_residuals_predictions.png",
    "acf": "xgboost_residuals_acf.png",
}


class ErreurEvaluation(Exception):
    """Modèle ou données absents ou incohérents."""


def rmse(observe, predit) -> float:
    e = np.asarray(observe, dtype=float) - np.asarray(predit, dtype=float)
    return float(np.sqrt(np.mean(e**2)))


def rmse_validation_croisee(
    train: pd.DataFrame, variables: list[str], parametres: dict
) -> list[float]:
    """RMSE (échelle du taux) de chaque pli de PULMO-038, modèle réajusté sur le pli."""
    train = train[train[tx.CIBLE].notna()].reset_index(drop=True)
    x, y = tx.matrice(train, variables), tx.cible_log(train[tx.CIBLE])
    resultats = []
    for a, b in ox.decoupages_par_semaine(train):
        modele = xgboost.XGBRegressor(**{**ox.FIXES, **parametres})
        modele.fit(x.iloc[a], y.iloc[a])
        resultats.append(rmse(train[tx.CIBLE].iloc[b], tx.inverse(modele.predict(x.iloc[b]))))
    return resultats


def evaluer(
    modele, variables: list[str], parametres: dict, train: pd.DataFrame, test: pd.DataFrame
) -> dict:
    """Métriques de test, RMSE d'entraînement, de validation croisée et de test, résidus."""
    bl.verifier_colonnes(train, "train.csv")
    bl.verifier_colonnes(test, "test.csv")
    lignes = (
        test[tx.CIBLE].notna() & bl.matrice_glm(test).notna().all(axis=1) & (test[tx.CIBLE] > 0)
    )
    evaluees = test[lignes].reset_index(drop=True)
    predit = tx.inverse(modele.predict(tx.matrice(evaluees, variables)))
    observe = evaluees[tx.CIBLE].to_numpy()
    appris = train[train[tx.CIBLE].notna()]
    rmse_train = rmse(appris[tx.CIBLE], tx.inverse(modele.predict(tx.matrice(appris, variables))))
    plis = rmse_validation_croisee(train, variables, parametres)
    metriques = bl.metriques(observe, predit)
    rmse_cv = float(np.mean(plis))
    return {
        "metriques": metriques,
        "rmse_train": rmse_train,
        "rmse_plis": plis,
        "rmse_cv": rmse_cv,
        "rapport_test_cv": metriques["RMSE"] / rmse_cv,
        "rapport_test_train": metriques["RMSE"] / rmse_train,
        "observe": observe,
        "predit": predit,
        "residus": observe - predit,
        "departements": evaluees["departement"].astype(str).to_numpy(),
        "semaines": evaluees["semaine"].to_numpy(),
    }


def tests_residus(resultat: dict) -> dict:
    """Shapiro et Wilk, Breusch et Pagan (résidus contre prédictions), autocorrélation par
    département (retard 1 et Ljung et Box sur 10 retards)."""
    residus, predit = resultat["residus"], resultat["predit"]
    _, p_bp, _, _ = het_breuschpagan(residus, add_constant(predit))
    acf = {}
    for dep in sorted(set(resultat["departements"])):
        masque = resultat["departements"] == dep
        serie = pd.Series(residus[masque], index=resultat["semaines"][masque]).sort_index()
        lb = acorr_ljungbox(serie, lags=[min(RETARDS_ACF, len(serie) - 2)])
        acf[dep] = {
            "acf_1": float(serie.autocorr(1)),
            "ljung_box_p": float(lb["lb_pvalue"].iloc[0]),
        }
    return {
        "shapiro_p": float(stats.shapiro(residus).pvalue),
        "breusch_pagan_p": float(p_bp),
        "acf": acf,
    }


def tracer(resultat: dict, dossier: Path) -> list[Path]:
    """Graphique observé contre prédit et quatre graphiques de résidus."""
    dossier.mkdir(parents=True, exist_ok=True)
    obs, pred, res = resultat["observe"], resultat["predit"], resultat["residus"]
    chemins = []

    def enregistrer(fig, cle):
        chemin = dossier / FIGURES[cle]
        fig.savefig(chemin, dpi=110, bbox_inches="tight", metadata={"Software": None})
        plt.close(fig)
        chemins.append(chemin)

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.scatter(pred, obs, s=10, alpha=0.5, color="#1f77b4")
    bornes = [min(obs.min(), pred.min()), max(obs.max(), pred.max())]
    ax.plot(bornes, bornes, "k--", lw=1, label="y = x")
    ax.set(
        xlabel="Taux prédit (pour 100 000 passages)",
        ylabel="Taux observé (pour 100 000 passages)",
        title=f"XGBoost optimisé, jeu de test (R² = {resultat['metriques']['R2']:.3f})".replace(
            ".", ",", 1
        ),
    )
    ax.legend(loc="upper left")
    enregistrer(fig, "obs_vs_pred")

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.hist(res, bins=40, color="#1f77b4", edgecolor="white")
    ax.axvline(0, color="k", lw=1)
    ax.set(
        xlabel="Résidu observé - prédit (pour 100 000 passages)",
        ylabel="Nombre de semaines",
        title="Distribution des résidus, jeu de test",
    )
    enregistrer(fig, "histogramme")

    fig, ax = plt.subplots(figsize=(6, 6))
    stats.probplot(res, dist="norm", plot=ax)
    ax.set(
        title="Résidus contre quantiles de la loi normale",
        xlabel="Quantiles théoriques",
        ylabel="Quantiles observés",
    )
    enregistrer(fig, "qq")

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(pred, res, s=10, alpha=0.5, color="#1f77b4")
    ax.axhline(0, color="k", lw=1)
    ax.set(
        xlabel="Taux prédit (pour 100 000 passages)",
        ylabel="Résidu (pour 100 000 passages)",
        title="Résidus contre prédictions (hétéroscédasticité)",
    )
    enregistrer(fig, "predictions")

    departements = sorted(set(resultat["departements"]))
    lignes = int(np.ceil(len(departements) / 4))
    fig, axes = plt.subplots(
        lignes, 4, figsize=(14, 3.4 * lignes), squeeze=False, sharey=True, layout="constrained"
    )
    for ax, dep in zip(axes.ravel(), departements, strict=False):
        masque = resultat["departements"] == dep
        serie = pd.Series(res[masque], index=resultat["semaines"][masque]).sort_index()
        retards = range(1, min(RETARDS_ACF, len(serie) - 1) + 1)
        valeurs = [serie.autocorr(k) for k in retards]
        ax.bar(list(retards), valeurs, color="#1f77b4")
        limite = 1.96 / np.sqrt(len(serie))
        ax.axhline(limite, color="grey", ls="--", lw=0.8)
        ax.axhline(-limite, color="grey", ls="--", lw=0.8)
        ax.axhline(0, color="k", lw=0.8)
        ax.set_xticks(list(retards))
        ax.set_title(f"Département {dep}")
    for ax in axes.ravel()[len(departements) :]:
        ax.set_visible(False)
    for ax in axes[:, 0]:
        ax.set_ylabel("Autocorrélation des résidus")
    for ax in axes[-1, :]:
        ax.set_xlabel("Retard (semaines)")
    enregistrer(fig, "acf")
    return chemins


def rapport(resultat: dict, diagnostics: dict, parametres: dict) -> str:
    fr = lambda x, d=1: f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    m = resultat["metriques"]
    statut = "SUCCESS" if resultat["rapport_test_cv"] < SEUIL_RAPPORT else "WARNING"
    acf = diagnostics["acf"]
    lignes = [
        "# Évaluation finale du modèle XGBoost optimisé",
        "",
        (
            f"Produit par `python src/models/evaluate_xgboost.py` le {datetime.now(UTC):%d/%m/%Y} (ticket PULMO-039). "
            "Ne pas modifier à la main."
        ),
        "",
        (
            f"Modèle : `models/xgboost_optimized_v1.pkl` (PULMO-038), paramètres `{parametres}`. "
            f"Jeu de test : {len(resultat['observe'])} semaines-départements, 2025-W01 à 2026-W49."
        ),
        "",
        "## Métriques finales sur le jeu de test",
        "",
        "| Métrique | Valeur |",
        "|---|---|",
        f"| MAE (pour 100 000 passages) | {fr(m['MAE'])} |",
        f"| RMSE (pour 100 000 passages) | {fr(m['RMSE'])} |",
        f"| R² | {fr(m['R2'], 3)} |",
        f"| MAPE | {fr(m['MAPE'])} % |",
        "",
        (
            f"En moyenne, la prévision s'écarte de {fr(m['MAE'], 0)} passages pour asthme pour 100 000 passages "
            f"du taux observé, pour un taux moyen de {fr(float(np.mean(resultat['observe'])), 0)} sur le test. "
            f"La RMSE ({fr(m['RMSE'], 0)}) est plus grande que la MAE : quelques semaines, en général des pics "
            "épidémiques, sont mal prévues et pèsent davantage."
        ),
        "",
        "## Sur-apprentissage",
        "",
        "| Jeu | RMSE (pour 100 000 passages) |",
        "|---|---|",
        f"| Entraînement (2021-W05 à 2024-W52) | {fr(resultat['rmse_train'])} |",
        f"| Validation croisée, moyenne des 5 plis | {fr(resultat['rmse_cv'])} |",
        *[f"| Pli {i} | {fr(v)} |" for i, v in enumerate(resultat["rmse_plis"], start=1)],
        f"| Test (2025-W01 à 2026-W49) | {fr(m['RMSE'])} |",
        "",
        (
            f"- Rapport test / validation croisée : **{fr(resultat['rapport_test_cv'], 2)}** "
            f"(seuil {fr(SEUIL_RAPPORT, 1)}) : **{statut}**."
        ),
        (
            f"- Rapport test / entraînement : {fr(resultat['rapport_test_train'], 2)}, à titre indicatif : des arbres "
            "de décision ajustent l'entraînement de près, ce rapport est naturellement élevé."
        ),
        "",
    ]
    if statut == "WARNING":
        lignes += [
            (
                "Le modèle se dégrade sur le test plus que la validation croisée ne le laissait prévoir. Causes "
                "possibles : la période de test a un taux moyen plus bas et des expositions différentes "
                "(PULMO-035), ou les plis de validation, plus courts, ne contiennent pas les mêmes épisodes "
                "épidémiques."
            ),
            "",
        ]
    lignes += [
        "## Diagnostic des résidus",
        "",
        "Résidu = taux observé - taux prédit, sur l'échelle du taux.",
        "",
        f"- **Normalité (test de Shapiro et Wilk)** : valeur p = {diagnostics['shapiro_p']:.3g}"
        + (
            " ; les résidus ne suivent pas une loi normale"
            if diagnostics["shapiro_p"] < 0.05
            else ""
        )
        + ". La forme de la distribution est visible sur l'histogramme et le graphique quantile contre quantile.",
        f"- **Hétéroscédasticité (test de Breusch et Pagan, résidus contre prédictions)** : valeur p = "
        f"{diagnostics['breusch_pagan_p']:.3g}"
        + (
            " ; la variance des erreurs change avec le niveau prédit, les intervalles de prévision "
            "doivent en tenir compte"
            if diagnostics["breusch_pagan_p"] < 0.05
            else ""
        )
        + ".",
        "- **Autocorrélation par département** (retard 1 et test de Ljung et Box sur 10 retards) :",
        "",
        "| Département | Autocorrélation au retard 1 | Ljung-Box p |",
        "|---|---|---|",
        *[f"| {d} | {fr(v['acf_1'], 2)} | {v['ljung_box_p']:.3g} |" for d, v in acf.items()],
        "",
        (
            "Une autocorrélation positive des résidus signifie que les erreurs d'une semaine se prolongent la "
            "semaine suivante : le modèle réagit avec retard aux changements de niveau, typiquement au début et "
            "à la fin des épidémies."
        ),
        "",
        "## Graphiques",
        "",
        "![Observé contre prédit](figures/xgboost_obs_vs_pred.png)",
        "",
        "![Histogramme des résidus](figures/xgboost_residuals_histogramme.png)",
        "",
        "![Quantiles des résidus](figures/xgboost_residuals_qq.png)",
        "",
        "![Résidus contre prédictions](figures/xgboost_residuals_predictions.png)",
        "",
        "![Autocorrélation des résidus](figures/xgboost_residuals_acf.png)",
        "",
        "Graphiques produits par `src/models/evaluate_xgboost.py`.",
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
    modeles = racine / chemins["models"]
    jeux = racine / Path(chemins["data_clean"]).parent / bl.JEUX_RELATIFS
    requis = [
        modeles / "xgboost_optimized_v1.pkl",
        modeles / "xgboost_optimized_metadata.json",
        jeux / "train.csv",
        jeux / "test.csv",
    ]
    absents = [str(c) for c in requis if not c.is_file()]
    if absents:
        journal(
            "ERROR",
            "fichiers introuvables : lancer split_data.py et optimize_xgboost.py",
            fichiers=absents,
        )
        print(f"Fichiers introuvables : {absents}", file=sys.stderr)
        return 1
    modele = pickle.loads(requis[0].read_bytes())
    meta = json.loads(requis[1].read_text(encoding="utf-8"))
    train, test = (pd.read_csv(c, dtype={"departement": str, "semaine": str}) for c in requis[2:])
    try:
        resultat = evaluer(modele, meta["features"], meta["meilleurs_parametres"], train, test)
    except (bl.ErreurReference, tx.ErreurXgboost) as exc:
        journal("ERROR", "évaluation impossible", erreur=str(exc))
        print(f"Évaluation impossible : {exc}", file=sys.stderr)
        return 1
    diagnostics = tests_residus(resultat)
    tracer(resultat, racine / chemins["figures"])
    m = resultat["metriques"]
    tableau = pd.DataFrame(
        [{"modele": "xgboost_optimized_v1", **{k: m[k] for k in ("RMSE", "MAE", "R2", "MAPE")}}]
    )
    ecrire(
        modeles / "xgboost_final_metrics.csv",
        tableau.to_csv(index=False, lineterminator="\n", float_format="%.6f").encode("utf-8"),
    )
    ecrire(
        racine / "docs" / "xgboost_evaluation.md",
        rapport(resultat, diagnostics, meta["meilleurs_parametres"]).encode("utf-8"),
    )
    statut = "SUCCESS" if resultat["rapport_test_cv"] < SEUIL_RAPPORT else "WARNING"
    journal(
        "INFO" if statut == "SUCCESS" else "WARNING",
        f"évaluation finale : {statut}",
        metriques=m,
        rmse_train=resultat["rmse_train"],
        rmse_cv=resultat["rmse_cv"],
        rmse_plis=resultat["rmse_plis"],
        rapport_test_cv=resultat["rapport_test_cv"],
        rapport_test_train=resultat["rapport_test_train"],
        shapiro_p=diagnostics["shapiro_p"],
        breusch_pagan_p=diagnostics["breusch_pagan_p"],
    )
    print(
        f"Test : MAE {m['MAE']:.1f}, RMSE {m['RMSE']:.1f}, R2 {m['R2']:.3f}, MAPE {m['MAPE']:.1f} % ; "
        f"RMSE entraînement {resultat['rmse_train']:.1f}, validation croisée {resultat['rmse_cv']:.1f} ; "
        f"test / validation croisée {resultat['rapport_test_cv']:.2f} -> {statut} ; "
        f"Shapiro p {diagnostics['shapiro_p']:.3g}, Breusch-Pagan p {diagnostics['breusch_pagan_p']:.3g}"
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
