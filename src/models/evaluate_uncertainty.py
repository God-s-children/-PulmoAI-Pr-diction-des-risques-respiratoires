"""Évaluation des intervalles de prédiction et choix de la méthode du MVP (PULMO-045).

Le script ne réentraîne aucun modèle. Il lit les prédictions déjà produites sur le jeu de test :
- models/xgboost_quantiles_predictions_test.csv (PULMO-043, quantiles 5 % et 95 %) ;
- models/mapie_predictions_test.csv (PULMO-044, prédiction conforme à 90 %).

Pour chaque méthode il calcule la couverture, la largeur moyenne (borne haute moins borne basse)
et la largeur relative (cette différence divisée par le taux observé, puis moyennée). La
couverture est aussi calculée par département et par décile de la prédiction. Le graphique
docs/figures/uncertainty_calibration.png porte la ligne de référence à 0,90.

Règle de choix, appliquée aux écarts entre les deux méthodes :
- si l'écart de couverture est inférieur à 2 points et l'écart de largeur moyenne est
  inférieur à 10 % de la plus petite des deux largeurs, la régression par quantiles est
  retenue, parce qu'elle est plus simple ;
- sinon, la méthode qui a la meilleure couverture est retenue ;
- si les couvertures sont égales, la régression par quantiles est retenue.

Sorties :
- models/uncertainty_coverage.csv ;
- models/uncertainty_coverage_by_dept.csv (en-tête et une ligne par département) ;
- docs/figures/uncertainty_calibration.png ;
- docs/uncertainty_evaluation.md ;
- logs/uncertainty_method_choice.log.

Usage (à la racine du projet) :
    python src/models/evaluate_uncertainty.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/evaluate_uncertainty.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

JOURNAL_NOM = "uncertainty_method_choice.log"
FIGURE_NOM = "uncertainty_calibration.png"
RAPPORT_NOM = "uncertainty_evaluation.md"
COUVERTURE_CIBLE = 0.90
SEUIL_ECART_COUVERTURE = 2.0  # points de pourcentage
SEUIL_ECART_LARGEUR = 0.10
SEUIL_SOUS = 85.0
SEUIL_SUR = 95.0
N_DECILES = 10

COLONNES_QUANTILES = [
    "departement",
    "semaine",
    "y_test",
    "y_pred_q05",
    "y_pred_q50",
    "y_pred_q95",
]
COLONNES_CONFORMES = ["departement", "semaine", "y_test", "y_pred", "lower", "upper"]
BORNES = {
    "quantile_regression": ("q_lower", "q_upper", "q_centre"),
    "conformal_prediction": ("c_lower", "c_upper", "c_centre"),
}
NOMS = {
    "quantile_regression": "régression par quantiles",
    "conformal_prediction": "prédiction conforme",
}
REGLES = {
    "ecarts_sous_seuils": "écarts sous les seuils",
    "meilleure_couverture": "meilleure couverture",
    "couvertures_egales": "couvertures égales",
}
COULEURS = {"quantile_regression": "#1f77b4", "conformal_prediction": "#ff7f0e"}
COLONNES_DEPT = [
    "departement",
    "n",
    "coverage_quantile_pct",
    "coverage_conformal_pct",
    "width_mean_quantile",
    "width_mean_conformal",
    "width_relative_quantile",
    "width_relative_conformal",
    "alerte_quantile",
    "alerte_conformal",
]


class ErreurEvaluation(Exception):
    """Prédictions absentes, incohérentes, ou trop courtes pour les déciles."""


def fr(valeur: float, decimales: int = 1) -> str:
    return f"{valeur:,.{decimales}f}".replace(",", " ").replace(".", ",")


def couverture(y, lower, upper) -> float:
    """Part des observations comprises entre les deux bornes, en pour cent."""
    observe = np.asarray(y, dtype=float)
    if len(observe) == 0:
        raise ErreurEvaluation("aucune observation pour calculer la couverture")
    dedans = (observe >= np.asarray(lower, dtype=float)) & (
        observe <= np.asarray(upper, dtype=float)
    )
    return float(dedans.mean() * 100)


def largeurs(y, lower, upper) -> tuple[float, float]:
    """Largeur moyenne et largeur moyenne divisée par le taux observé."""
    observe = np.asarray(y, dtype=float)
    largeur = np.asarray(upper, dtype=float) - np.asarray(lower, dtype=float)
    if np.any(observe <= 0):
        raise ErreurEvaluation("taux observé nul ou négatif : largeur relative indéfinie")
    return float(largeur.mean()), float(np.mean(largeur / observe))


def alerte(couverture_pct: float) -> str:
    if couverture_pct < SEUIL_SOUS:
        return "sous-couverture"
    if couverture_pct > SEUIL_SUR:
        return "sur-couverture"
    return "aucune"


def choisir(couv_q: float, couv_c: float, larg_q: float, larg_c: float) -> dict:
    """Applique la règle du ticket. Les écarts sont calculés avant tout arrondi."""
    if min(larg_q, larg_c) <= 0:
        raise ErreurEvaluation("largeur moyenne nulle ou négative")
    ecart_couverture = abs(couv_q - couv_c)
    ecart_largeur = abs(larg_q - larg_c) / min(larg_q, larg_c)
    if ecart_couverture < SEUIL_ECART_COUVERTURE and ecart_largeur < SEUIL_ECART_LARGEUR:
        methode, regle = "quantile_regression", "ecarts_sous_seuils"
    elif couv_c > couv_q:
        methode, regle = "conformal_prediction", "meilleure_couverture"
    elif couv_q > couv_c:
        methode, regle = "quantile_regression", "meilleure_couverture"
    else:
        methode, regle = "quantile_regression", "couvertures_egales"
    return {
        "methode": methode,
        "regle": regle,
        "message": message_decision(methode, regle),
        "ecart_couverture_points": ecart_couverture,
        "ecart_largeur_relative": ecart_largeur,
    }


def message_decision(methode: str, regle: str) -> str:
    """La phrase contient le nom de la méthode puis le mot « retenu », pour le journal."""
    if regle == "ecarts_sous_seuils":
        return (
            "quantile_regression retenu : écart de couverture inférieur à 2 points "
            "et écart de largeur inférieur à 10 %"
        )
    if regle == "couvertures_egales":
        return "quantile_regression retenu : couvertures égales, méthode la plus simple"
    return f"{methode} retenu : meilleure couverture"


def _nombres(table: pd.DataFrame, colonnes: list[str], nom: str) -> pd.DataFrame:
    manquantes = [c for c in colonnes if c not in table.columns]
    if manquantes:
        raise ErreurEvaluation(f"colonnes manquantes dans {nom} : {manquantes}")
    sortie = table.loc[:, colonnes].copy()
    sortie["departement"] = sortie["departement"].astype(str)
    sortie["semaine"] = sortie["semaine"].astype(str)
    for col in colonnes:
        if col in ("departement", "semaine"):
            continue
        sortie[col] = pd.to_numeric(sortie[col], errors="coerce")
        if sortie[col].isna().any():
            raise ErreurEvaluation(f"valeurs non numériques dans {nom}, colonne {col}")
    if sortie.duplicated(["departement", "semaine"]).any():
        raise ErreurEvaluation(f"doublons département-semaine dans {nom}")
    return sortie


def assembler(quantiles: pd.DataFrame, conformes: pd.DataFrame, departements: list[str]) -> pd.DataFrame:
    """Aligne les deux fichiers sur (département, semaine) et contrôle le taux observé."""
    q = _nombres(quantiles, COLONNES_QUANTILES, "les prédictions par quantiles")
    c = _nombres(conformes, COLONNES_CONFORMES, "les prédictions conformes")
    fusion = q.merge(c, on=["departement", "semaine"], how="inner", suffixes=("_q", "_c"))
    if len(fusion) != len(q) or len(fusion) != len(c):
        raise ErreurEvaluation(
            f"lignes non communes : {len(q)} prédictions par quantiles, "
            f"{len(c)} prédictions conformes, {len(fusion)} en commun"
        )
    if not np.allclose(fusion["y_test_q"], fusion["y_test_c"]):
        raise ErreurEvaluation("le taux observé y_test diffère entre les deux fichiers")
    if (fusion["y_test_q"] <= 0).any():
        raise ErreurEvaluation("taux observé nul ou négatif")
    attendus = [str(d) for d in departements]
    if set(fusion["departement"]) != set(attendus):
        raise ErreurEvaluation(
            f"départements attendus {attendus}, obtenus {sorted(set(fusion['departement']))}"
        )
    return pd.DataFrame(
        {
            "departement": fusion["departement"],
            "semaine": fusion["semaine"],
            "y_test": fusion["y_test_q"].astype(float),
            "q_lower": fusion["y_pred_q05"].astype(float),
            "q_upper": fusion["y_pred_q95"].astype(float),
            "q_centre": fusion["y_pred_q50"].astype(float),
            "c_lower": fusion["lower"].astype(float),
            "c_upper": fusion["upper"].astype(float),
            "c_centre": fusion["y_pred"].astype(float),
        }
    )


def resume(alignee: pd.DataFrame) -> pd.DataFrame:
    lignes = []
    for methode, (bas, haut, _) in BORNES.items():
        couv = couverture(alignee["y_test"], alignee[bas], alignee[haut])
        moy, rel = largeurs(alignee["y_test"], alignee[bas], alignee[haut])
        lignes.append(
            {
                "method": methode,
                "coverage_pct": couv,
                "interval_width_mean": moy,
                "interval_width_relative": rel,
                "n_lignes": len(alignee),
            }
        )
    return pd.DataFrame(lignes)


def par_departement(alignee: pd.DataFrame, departements: list[str]) -> pd.DataFrame:
    lignes = []
    for dep in (str(d) for d in departements):
        groupe = alignee[alignee["departement"] == dep]
        if groupe.empty:
            raise ErreurEvaluation(f"département {dep} absent des prédictions")
        ligne: dict = {"departement": dep, "n": len(groupe)}
        for prefixe, methode in (
            ("quantile", "quantile_regression"),
            ("conformal", "conformal_prediction"),
        ):
            bas, haut, _ = BORNES[methode]
            couv = couverture(groupe["y_test"], groupe[bas], groupe[haut])
            moy, rel = largeurs(groupe["y_test"], groupe[bas], groupe[haut])
            ligne[f"coverage_{prefixe}_pct"] = couv
            ligne[f"width_mean_{prefixe}"] = moy
            ligne[f"width_relative_{prefixe}"] = rel
            ligne[f"alerte_{prefixe}"] = alerte(couv)
        lignes.append(ligne)
    return pd.DataFrame(lignes)[COLONNES_DEPT]


def deciles(alignee: pd.DataFrame, n: int = N_DECILES) -> pd.DataFrame:
    """Déciles d'effectifs égaux de la prédiction ponctuelle de chaque méthode."""
    if len(alignee) < n:
        raise ErreurEvaluation(f"{len(alignee)} lignes : au moins {n} sont nécessaires pour les déciles")
    lignes = []
    for methode, (bas, haut, centre) in BORNES.items():
        rangs = pd.qcut(alignee[centre].rank(method="first"), n, labels=False)
        for rang, groupe in alignee.groupby(rangs, sort=True):
            couv = couverture(groupe["y_test"], groupe[bas], groupe[haut])
            lignes.append(
                {
                    "method": methode,
                    "decile": int(rang) + 1,
                    "coverage": couv / 100,
                    "coverage_pct": couv,
                    "n": len(groupe),
                    "prediction_moyenne": float(groupe[centre].mean()),
                }
            )
    return pd.DataFrame(lignes)


def figure(deciles_df: pd.DataFrame):
    """Courbes de couverture par décile et ligne horizontale à 0,90."""
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for methode in BORNES:
        groupe = deciles_df[deciles_df["method"] == methode].sort_values("decile")
        ax.plot(
            groupe["decile"],
            groupe["coverage"],
            marker="o",
            color=COULEURS[methode],
            label=NOMS[methode].capitalize(),
        )
    ax.axhline(COUVERTURE_CIBLE, color="black", ls="--", lw=1, label="0,90")
    ax.set_xticks(range(1, N_DECILES + 1))
    ax.set_xlim(0.5, N_DECILES + 0.5)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Décile de la prédiction (1 = taux prédits les plus faibles)")
    ax.set_ylabel("Couverture")
    ax.set_title("Calibration des intervalles à 90 %")
    ax.legend(loc="lower right")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    return fig


def enregistrer_figure(deciles_df: pd.DataFrame, chemin: Path) -> Path:
    fig = figure(deciles_df)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(chemin, dpi=150, bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)
    return chemin


def _liste(codes: list[str]) -> str:
    return ", ".join(codes) if codes else "aucun département"


def lecture_departements(deps: pd.DataFrame) -> list[str]:
    lignes = []
    for prefixe, nom in (("quantile", NOMS["quantile_regression"]), ("conformal", NOMS["conformal_prediction"])):
        sous = deps.loc[deps[f"alerte_{prefixe}"] == "sous-couverture", "departement"].tolist()
        sur = deps.loc[deps[f"alerte_{prefixe}"] == "sur-couverture", "departement"].tolist()
        lignes.append(
            f"{nom.capitalize()} : sous-couverture, moins de 85 %, pour {_liste(sous)} ; "
            f"sur-couverture, plus de 95 %, pour {_liste(sur)}."
        )
    return lignes


def lecture_calibration(deciles_df: pd.DataFrame) -> list[str]:
    lignes = []
    for methode in BORNES:
        groupe = deciles_df[deciles_df["method"] == methode]
        ecart = (groupe["coverage"] - COUVERTURE_CIBLE).abs()
        pire = groupe.loc[ecart.idxmax()]
        hors = groupe[(groupe["coverage_pct"] < SEUIL_SOUS) | (groupe["coverage_pct"] > SEUIL_SUR)]
        lignes.append(
            f"Pour la {NOMS[methode]}, la couverture par décile va de "
            f"{fr(groupe['coverage_pct'].min())} % à {fr(groupe['coverage_pct'].max())} %."
        )
        if hors.empty:
            lignes.append("Aucun décile ne sort de la plage 85 % à 95 %.")
        else:
            nums = ", ".join(str(int(v)) for v in hors["decile"])
            lignes.append(f"Déciles hors de la plage 85 % à 95 % : {nums}.")
        lignes.append(
            f"Le décile le plus éloigné de 90 % est le décile {int(pire['decile'])} "
            f"({fr(pire['coverage_pct'])} %, prédiction moyenne {fr(pire['prediction_moyenne'], 0)})."
        )
    return lignes


def rapport(
    synthese: pd.DataFrame,
    deps: pd.DataFrame,
    deciles_df: pd.DataFrame,
    decision: dict,
    periode: tuple[str, str],
) -> str:
    index = synthese.set_index("method")
    q, c = index.loc["quantile_regression"], index.loc["conformal_prediction"]
    sous_seuil_couv = decision["ecart_couverture_points"] < SEUIL_ECART_COUVERTURE
    sous_seuil_larg = decision["ecart_largeur_relative"] < SEUIL_ECART_LARGEUR
    oui_non = {True: "oui", False: "non"}
    lignes = [
        "# Évaluation des intervalles de prédiction",
        "",
        (
            f"Produit par `python src/models/evaluate_uncertainty.py` le {datetime.now(UTC):%d/%m/%Y} "
            "(ticket PULMO-045). Ne pas modifier à la main."
        ),
        "",
        (
            "Ce rapport compare les deux intervalles à 90 % déjà calculés sur le jeu de test, "
            f"de {periode[0]} à {periode[1]}, soit {int(q['n_lignes'])} semaines-départements."
        ),
        "La régression par quantiles vient de PULMO-043 (bornes aux quantiles 5 % et 95 %).",
        "La prédiction conforme vient de PULMO-044 (MAPIE, niveau de confiance 0,90).",
        "Aucun modèle n'est réentraîné ici.",
        "",
        "Un intervalle utile contient environ 90 % des taux observés et reste étroit.",
        "La couverture est la part des observations situées entre la borne basse et la borne haute.",
        "La largeur moyenne est la moyenne de la différence entre ces deux bornes, sur l'échelle du taux.",
        (
            "La largeur relative est la moyenne de cette différence divisée par le taux observé "
            "de la même ligne."
        ),
        "",
        "## Couverture et largeur sur l'ensemble du jeu de test",
        "",
        "| Méthode | Couverture | Largeur moyenne | Largeur relative |",
        "|---|---|---|---|",
        (
            f"| Régression par quantiles | {fr(q['coverage_pct'])} % | {fr(q['interval_width_mean'], 0)} "
            f"| {fr(q['interval_width_relative'] * 100)} % |"
        ),
        (
            f"| Prédiction conforme | {fr(c['coverage_pct'])} % | {fr(c['interval_width_mean'], 0)} "
            f"| {fr(c['interval_width_relative'] * 100)} % |"
        ),
        "",
        (
            f"L'écart de couverture est de {fr(decision['ecart_couverture_points'], 2)} "
            "points de pourcentage."
        ),
        (
            "L'écart de largeur vaut la valeur absolue de la différence des largeurs moyennes, "
            f"divisée par la plus petite des deux : {fr(decision['ecart_largeur_relative'] * 100, 2)} %."
        ),
        (
            "Ces écarts sont calculés sans arrondi. L'affichage ci-dessus est arrondi, "
            "la règle de choix utilise les valeurs exactes."
        ),
        "",
        (
            "La largeur relative rapporte l'intervalle au taux observé. Elle décrit la précision "
            "ressentie, mais la règle des 10 % compare les deux largeurs moyennes entre elles."
        ),
        "",
        "## Couverture par département",
        "",
        (
            "Un département est en sous-couverture si sa couverture est strictement inférieure à 85 %, "
            "et en sur-couverture si elle est strictement supérieure à 95 %."
        ),
        "85 % et 95 % exactement ne sont pas signalés.",
        "",
        "| Département | n | Couverture quantiles | Couverture conforme | Alerte quantiles | Alerte conforme |",
        "|---|---|---|---|---|---|",
        *[
            (
                f"| {r.departement} | {int(r.n)} | {fr(r.coverage_quantile_pct)} % | "
                f"{fr(r.coverage_conformal_pct)} % | {r.alerte_quantile} | {r.alerte_conformal} |"
            )
            for r in deps.itertuples(index=False)
        ],
        "",
        *lecture_departements(deps),
        "",
        "## Calibration par déciles",
        "",
        (
            "Les lignes du jeu de test sont réparties en 10 déciles d'effectifs égaux, "
            "selon la prédiction ponctuelle de chaque méthode."
        ),
        "Le décile 1 rassemble les taux prédits les plus faibles, le décile 10 les plus élevés.",
        "Les égalités de prédiction sont départagées par l'ordre des lignes, pour garder 10 groupes.",
        "Si l'intervalle est bien calibré, chaque décile a une couverture proche de 90 %.",
        "Le graphique place cette référence à 0,90.",
        "",
        "![Calibration des intervalles](figures/uncertainty_calibration.png)",
        "",
        "| Méthode | Décile | n | Couverture | Prédiction moyenne |",
        "|---|---|---|---|---|",
        *[
            (
                f"| {NOMS[r.method]} | {int(r.decile)} | {int(r.n)} | {fr(r.coverage_pct)} % | "
                f"{fr(r.prediction_moyenne, 0)} |"
            )
            for r in deciles_df.itertuples(index=False)
        ],
        "",
        *lecture_calibration(deciles_df),
        "",
        "## Règle de choix et recommandation",
        "",
        "| Critère | Seuil | Écart observé | Sous le seuil |",
        "|---|---|---|---|",
        (
            f"| Couverture | 2 points | {fr(decision['ecart_couverture_points'], 2)} | "
            f"{oui_non[sous_seuil_couv]} |"
        ),
        (
            f"| Largeur moyenne | 10 % | {fr(decision['ecart_largeur_relative'] * 100, 2)} % | "
            f"{oui_non[sous_seuil_larg]} |"
        ),
        "",
        (
            "Si les deux écarts sont sous leur seuil, la régression par quantiles est retenue, "
            "parce qu'elle est plus simple : trois modèles XGBoost déjà entraînés, sans jeu de calibration."
        ),
        "Sinon, la méthode qui a la meilleure couverture est retenue.",
        "Si les deux couvertures sont égales, la régression par quantiles est retenue.",
        "",
        f"**Recommandation pour le MVP : {NOMS[decision['methode']]} ({decision['methode']} retenu).**",
        "",
        f"Règle appliquée : {REGLES[decision['regle']]}.",
        decision["message"],
        "",
        "## Limites",
        "",
        "La couverture calculée dans ce rapport est une couverture marginale, sur tout le jeu de test.",
        (
            "La couverture conditionnelle, à département fixé ou à niveau de prédiction fixé, "
            "peut s'en écarter : un intervalle correct en moyenne peut manquer les pics."
        ),
        (
            "Pour les prédictions futures, les semaines ne sont pas échangeables. "
            "La garantie théorique de la prédiction conforme ne tient donc qu'approximativement."
        ),
        (
            "L'évaluation utilise les expositions observées de la semaine prévue. "
            "En production, ces expositions seront elles-mêmes des prévisions, et l'erreur sera plus grande."
        ),
        "Les intervalles décrivent l'erreur du modèle de prévision. Ils ne mesurent pas un effet causal des polluants.",
        "La validation qui retire un département à la fois est hors de ce ticket (PULMO-046).",
        "",
        "Graphique produit par `src/models/evaluate_uncertainty.py`.",
        "",
    ]
    return "\n".join(lignes)


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def csv_bytes(table: pd.DataFrame) -> bytes:
    return table.to_csv(index=False, lineterminator="\n").encode("utf-8")


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    modeles = racine / chemins["models"]
    requis = [
        modeles / "xgboost_quantiles_predictions_test.csv",
        modeles / "mapie_predictions_test.csv",
    ]
    absents = [str(c) for c in requis if not c.is_file()]
    if absents:
        journal(
            "ERROR",
            "fichiers introuvables : lancer train_xgboost_quantiles.py et conformal_prediction.py",
            fichiers=absents,
        )
        print(f"Fichiers introuvables : {absents}", file=sys.stderr)
        return 1
    quantiles = pd.read_csv(requis[0], dtype={"departement": str, "semaine": str})
    conformes = pd.read_csv(requis[1], dtype={"departement": str, "semaine": str})
    try:
        alignee = assembler(quantiles, conformes, config["departements"])
        synthese = resume(alignee)
        deps = par_departement(alignee, config["departements"])
        groupes = deciles(alignee)
        index = synthese.set_index("method")
        q, c = index.loc["quantile_regression"], index.loc["conformal_prediction"]
        decision = choisir(
            float(q["coverage_pct"]),
            float(c["coverage_pct"]),
            float(q["interval_width_mean"]),
            float(c["interval_width_mean"]),
        )
    except ErreurEvaluation as exc:
        journal("ERROR", "évaluation des intervalles impossible", erreur=str(exc))
        print(f"Évaluation des intervalles impossible : {exc}", file=sys.stderr)
        return 1
    enregistrer_figure(groupes, racine / chemins["figures"] / FIGURE_NOM)
    periode = (alignee["semaine"].min(), alignee["semaine"].max())
    texte = rapport(synthese, deps, groupes, decision, periode)
    ecrire(racine / "docs" / RAPPORT_NOM, texte.encode("utf-8"))
    ecrire(modeles / "uncertainty_coverage.csv", csv_bytes(synthese))
    ecrire(modeles / "uncertainty_coverage_by_dept.csv", csv_bytes(deps))
    journal(
        "SUCCESS",
        decision["message"],
        methode_retenue=decision["methode"],
        regle=decision["regle"],
        ecart_couverture_points=round(decision["ecart_couverture_points"], 4),
        ecart_largeur_relative=round(decision["ecart_largeur_relative"], 4),
        coverage_quantile_pct=round(float(q["coverage_pct"]), 4),
        coverage_conformal_pct=round(float(c["coverage_pct"]), 4),
    )
    print(synthese.round(2).to_string(index=False))
    print(
        deps[
            [
                "departement",
                "coverage_quantile_pct",
                "coverage_conformal_pct",
                "alerte_quantile",
                "alerte_conformal",
            ]
        ]
        .round(1)
        .to_string(index=False)
    )
    print(decision["message"])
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
