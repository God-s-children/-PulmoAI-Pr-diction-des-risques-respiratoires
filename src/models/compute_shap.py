"""Valeurs SHAP du modèle XGBoost exporté, avec shap.TreeExplainer (PULMO-041).

Entrées : models/xgboost_v1.pkl et models/xgboost_v1_metadata.json (PULMO-040),
data/models/test.csv (PULMO-035). Sorties :
- models/shap_explainer_v1.pkl : l'explicateur TreeExplainer sérialisé ;
- models/shap_values_test.npy : valeurs SHAP (lignes du test × variables), numpy.save ;
- models/shap_feature_names.json : noms des variables dans l'ordre des colonnes ;
- models/shap_expected_value.json : valeur de base (prédiction moyenne avant contribution) ;
- models/shap_rows_test.csv : département et semaine de chaque ligne expliquée ;
- journal logs/compute_shap.log.

Les valeurs SHAP sont sur l'échelle de la cible du modèle, log(taux + 1) : pour chaque ligne,
valeur de base + somme des valeurs SHAP = prédiction en logarithme (vérifié par le script).
Le calcul porte sur tout le jeu de test, sauf si une estimation faite sur 50 lignes prévoit plus
de 10 minutes : il porte alors sur un échantillon de 500 lignes tirées avec une graine fixe.

Usage (à la racine du projet) :
    python src/models/compute_shap.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import shap

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/compute_shap.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.models import baselines as bl
from src.models import train_xgboost as tx
from src.utils.journal import Journal

DUREE_MAX_SECONDES = 600
TAILLE_ECHANTILLON = 500
LIGNES_SONDE = 50
GRAINE = 42
TOLERANCE_ADDITIVITE = 1e-3
JOURNAL_NOM = "compute_shap.log"


class ErreurShap(Exception):
    """Modèle, métadonnées ou données absents, ou valeurs SHAP incohérentes."""


def verifier_valeurs(valeurs: np.ndarray) -> None:
    """Refuse des valeurs SHAP non finies : elles rendraient l'explication inutilisable."""
    if not np.isfinite(np.asarray(valeurs, dtype=float)).all():
        raise ErreurShap("valeurs SHAP non finies")


def contributeurs(noms: list[str], ligne: np.ndarray, n: int = 10) -> list[dict]:
    """Contributeurs triés par valeur SHAP absolue décroissante."""
    valeurs = np.asarray(ligne, dtype=float)
    ordre = np.argsort(-np.abs(valeurs), kind="stable")
    return [
        {"feature": noms[i], "shap_value": float(valeurs[i])} for i in ordre[:n]
    ]


def creer_explicateur(modele) -> tuple[shap.TreeExplainer, float]:
    explicateur = shap.TreeExplainer(modele)
    base = float(np.ravel(explicateur.expected_value)[0])
    return explicateur, base


def choisir_lignes(
    x: pd.DataFrame, explicateur, duree_max: float = DUREE_MAX_SECONDES
) -> tuple[pd.DataFrame, bool]:
    """Tout le jeu si le calcul estimé (sur 50 lignes) tient en `duree_max` secondes, sinon un
    échantillon de 500 lignes."""
    sonde = x.head(LIGNES_SONDE)
    t0 = time.perf_counter()
    explicateur.shap_values(sonde)
    estimation = (time.perf_counter() - t0) / max(len(sonde), 1) * len(x)
    if estimation <= duree_max or len(x) <= TAILLE_ECHANTILLON:
        return x, False
    return x.sample(n=TAILLE_ECHANTILLON, random_state=GRAINE).sort_index(), True


def calculer(
    modele, variables: list[str], test: pd.DataFrame, duree_max: float = DUREE_MAX_SECONDES
):
    """Explicateur, valeur de base, valeurs SHAP, lignes expliquées et indicateur d'échantillon."""
    lignes = test[test[tx.CIBLE].notna()].reset_index(drop=True)
    x = tx.matrice(lignes, variables)
    explicateur, base = creer_explicateur(modele)
    x_calcul, echantillon = choisir_lignes(x, explicateur, duree_max)
    valeurs = np.asarray(explicateur.shap_values(x_calcul), dtype=np.float32)
    verifier_valeurs(valeurs)
    if valeurs.shape != (len(x_calcul), len(variables)):
        raise ErreurShap(f"forme inattendue des valeurs SHAP : {valeurs.shape}")
    ecart = np.abs(base + valeurs.sum(axis=1) - modele.predict(x_calcul)).max()
    if ecart > TOLERANCE_ADDITIVITE:
        raise ErreurShap(
            f"valeur de base + somme des SHAP s'écarte de la prédiction de {ecart:.2e}"
        )
    expliquees = lignes.loc[x_calcul.index, ["departement", "semaine"]].reset_index(drop=True)
    return explicateur, base, valeurs, expliquees, echantillon, float(ecart)


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE, duree_max: float = DUREE_MAX_SECONDES) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    modeles = racine / chemins["models"]
    jeux = racine / Path(chemins["data_clean"]).parent / bl.JEUX_RELATIFS
    requis = [modeles / "xgboost_v1.pkl", modeles / "xgboost_v1_metadata.json", jeux / "test.csv"]
    absents = [str(c) for c in requis if not c.is_file()]
    if absents:
        journal("ERROR", "fichiers introuvables : lancer export_model.py", fichiers=absents)
        print(f"Fichiers introuvables : {absents}", file=sys.stderr)
        return 1
    modele = pickle.loads(requis[0].read_bytes())
    variables = json.loads(requis[1].read_text(encoding="utf-8"))["features"]
    test = pd.read_csv(requis[2], dtype={"departement": str, "semaine": str})
    debut = time.perf_counter()
    try:
        explicateur, base, valeurs, expliquees, echantillon, ecart = calculer(
            modele, variables, test, duree_max
        )
    except (ErreurShap, tx.ErreurXgboost) as exc:
        journal("ERROR", "calcul SHAP impossible", erreur=str(exc))
        print(f"Calcul SHAP impossible : {exc}", file=sys.stderr)
        return 1
    duree = time.perf_counter() - debut
    ecrire(modeles / "shap_explainer_v1.pkl", pickle.dumps(explicateur))
    temporaire = modeles / "shap_values_test.npy.tmp"
    with temporaire.open("wb") as fichier:
        np.save(fichier, valeurs)
    temporaire.replace(modeles / "shap_values_test.npy")
    ecrire(modeles / "shap_feature_names.json", json.dumps(variables, indent=2).encode("utf-8"))
    ecrire(
        modeles / "shap_expected_value.json",
        json.dumps(
            {
                "expected_value": base,
                "echelle": "log(taux_asthme + 1)",
                "taux_correspondant": float(np.exp(base) - 1),
            },
            indent=2,
        ).encode("utf-8"),
    )
    ecrire(
        modeles / "shap_rows_test.csv",
        expliquees.to_csv(index=False, lineterminator="\n").encode("utf-8"),
    )
    journal(
        "INFO",
        "valeurs SHAP calculées",
        lignes=valeurs.shape[0],
        variables=valeurs.shape[1],
        echantillon=echantillon,
        valeur_de_base=base,
        ecart_additivite=ecart,
        duree_secondes_calcul=round(duree, 2),
        version_shap=shap.__version__,
    )
    print(
        f"Valeurs SHAP : {valeurs.shape[0]} lignes × {valeurs.shape[1]} variables"
        f"{' (échantillon)' if echantillon else ''} en {duree:.1f} s ; valeur de base {base:.4f} "
        f"(taux {np.exp(base) - 1:.0f}) ; écart d'additivité {ecart:.1e}"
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
