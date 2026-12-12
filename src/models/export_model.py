"""Export du modèle XGBoost final et de ses métadonnées (PULMO-040).

Entrées : models/xgboost_optimized_v1.pkl et models/xgboost_optimized_metadata.json (PULMO-038,
modèle validé par PULMO-039), data/models/train.csv et data/models/test.csv (PULMO-035).
Sorties : models/xgboost_v1.pkl (pickle.dump) et models/xgboost_v1_metadata.json (version,
date, type, hyperparamètres, métriques d'entraînement et de test, variables, cible,
prétraitement). Le script recharge ensuite le pickle, mesure le temps de chargement avec
time.time() (moins de 2 secondes exigées) et vérifie une prédiction sur une ligne du test.
Guide d'utilisation : docs/model_usage.md.

Usage (à la racine du projet) :
    python src/models/export_model.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/export_model.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.models import baselines as bl
from src.models import train_xgboost as tx
from src.utils.journal import Journal

VERSION = "v1"
DUREE_MAX_CHARGEMENT = 2.0
TAILLE_MAX = 50 * 1024 * 1024
JOURNAL_NOM = "export_model.log"
CHAMPS_OBLIGATOIRES = [
    "version",
    "date",
    "type_modele",
    "hyperparametres",
    "metriques",
    "features",
    "cible",
    "transformation_inverse",
    "pretraitement",
]


class ErreurExport(Exception):
    """Modèle, métadonnées ou données absents ou incohérents."""


def metriques_jeu(modele, table: pd.DataFrame, variables: list[str]) -> dict[str, float]:
    """MAE, RMSE et R2 sur l'échelle du taux, sur les lignes où le taux est renseigné."""
    lignes = table[table[tx.CIBLE].notna() & (table[tx.CIBLE] > 0)]
    m = bl.metriques(lignes[tx.CIBLE], tx.inverse(modele.predict(tx.matrice(lignes, variables))))
    return {k: m[k] for k in ("MAE", "RMSE", "R2")}


def construire_metadonnees(
    modele, meta_optimise: dict, train: pd.DataFrame, test: pd.DataFrame
) -> dict:
    variables = meta_optimise["features"]
    if getattr(modele, "n_features_in_", len(variables)) != len(variables):
        raise ErreurExport("le modèle et ses métadonnées n'ont pas le même nombre de variables")
    return {
        "version": VERSION,
        "date": date.today().isoformat(),
        "type_modele": "XGBRegressor",
        "bibliotheque": f"xgboost {xgboost.__version__}",
        "origine": "models/xgboost_optimized_v1.pkl (PULMO-038, validé par PULMO-039)",
        "hyperparametres": {
            k: v
            for k, v in modele.get_params().items()
            if k in meta_optimise["meilleurs_parametres"] or k in ("random_state", "objective")
        },
        "metriques": {
            "entrainement": metriques_jeu(modele, train, variables),
            "test": metriques_jeu(modele, test, variables),
            "unite": "taux de passages aux urgences pour asthme pour 100 000 passages",
        },
        "periodes": {
            "entrainement": f"{train['semaine'].min()} à {train['semaine'].max()}",
            "test": f"{test['semaine'].min()} à {test['semaine'].max()}",
        },
        "features": variables,
        "nombre_features": len(variables),
        "cible": "log(taux_asthme + 1), taux de la semaine t pour 100 000 passages, horizon d'une semaine",
        "transformation_inverse": "taux = exp(prediction) - 1",
        "pretraitement": {
            "normalisation": "aucune (pas de StandardScaler : les arbres de décision n'en ont pas besoin)",
            "departement": "indicatrices dep_75 à dep_95 (1.0 pour le département de la ligne, 0.0 sinon)",
            "valeurs_manquantes": "laissées en NaN, gérées nativement par XGBoost (pollen avant 2023-W50)",
            "booleens": "vacances, ferie, periode_covid convertis en 0.0 / 1.0",
            "retards": "calculés sur les semaines ISO réelles de chaque département (PULMO-017)",
            "ordre_colonnes": "celui de la liste features",
        },
        "documentation": "docs/model_usage.md ; tâche : docs/ml_tache_prevision.md",
    }


def verifier_rechargement(
    chemin: Path, test: pd.DataFrame, variables: list[str]
) -> tuple[float, float]:
    """Recharge le pickle, mesure la durée avec time.time() et prédit une ligne du test."""
    t0 = time.time()
    with chemin.open("rb") as fichier:
        modele = pickle.load(fichier)
    duree = time.time() - t0
    if duree >= DUREE_MAX_CHARGEMENT:
        raise ErreurExport(f"chargement trop lent : {duree:.2f} s")
    ligne = test[test[tx.CIBLE].notna()].head(1)
    taux = float(tx.inverse(modele.predict(tx.matrice(ligne, variables)))[0])
    if not np.isfinite(taux) or taux <= 0:
        raise ErreurExport(f"prédiction invalide après rechargement : {taux}")
    return duree, taux


def verifier_schema(meta: dict) -> None:
    manquants = [c for c in CHAMPS_OBLIGATOIRES if c not in meta]
    if manquants:
        raise ErreurExport(f"champs absents des métadonnées : {manquants}")
    if len(meta["features"]) < 50:
        raise ErreurExport(f"{len(meta['features'])} variables, au moins 50 attendues")
    for jeu in ("entrainement", "test"):
        if set(meta["metriques"][jeu]) != {"MAE", "RMSE", "R2"}:
            raise ErreurExport(f"métriques incomplètes pour le jeu {jeu}")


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
        journal("ERROR", "fichiers introuvables : lancer optimize_xgboost.py", fichiers=absents)
        print(f"Fichiers introuvables : {absents}", file=sys.stderr)
        return 1
    modele = pickle.loads(requis[0].read_bytes())
    meta_optimise = json.loads(requis[1].read_text(encoding="utf-8"))
    train, test = (pd.read_csv(c, dtype={"departement": str, "semaine": str}) for c in requis[2:])
    sortie_pkl = modeles / f"xgboost_{VERSION}.pkl"
    try:
        meta = construire_metadonnees(modele, meta_optimise, train, test)
        verifier_schema(meta)
        temporaire = sortie_pkl.with_suffix(".pkl.tmp")
        with temporaire.open("wb") as fichier:
            pickle.dump(modele, fichier)
        temporaire.replace(sortie_pkl)
        if sortie_pkl.stat().st_size >= TAILLE_MAX:
            raise ErreurExport(f"pickle trop lourd : {sortie_pkl.stat().st_size} octets")
        duree, taux = verifier_rechargement(sortie_pkl, test, meta["features"])
    except (ErreurExport, tx.ErreurXgboost) as exc:
        journal("ERROR", "export impossible", erreur=str(exc))
        print(f"Export impossible : {exc}", file=sys.stderr)
        return 1
    meta["controle_rechargement"] = {
        "duree_secondes": round(duree, 4),
        "prediction_premiere_ligne_test": taux,
    }
    ecrire(
        modeles / f"xgboost_{VERSION}_metadata.json",
        json.dumps(meta, ensure_ascii=False, indent=2).encode("utf-8"),
    )
    journal(
        "INFO",
        "modèle exporté",
        taille_octets=sortie_pkl.stat().st_size,
        duree_chargement=round(duree, 4),
        nombre_features=meta["nombre_features"],
        metriques=meta["metriques"],
    )
    print(
        f"{sortie_pkl.relative_to(racine)} : {sortie_pkl.stat().st_size / 1024:.0f} Ko, chargé en "
        f"{duree:.3f} s ; {meta['nombre_features']} variables ; MAE test {meta['metriques']['test']['MAE']:.1f} ; "
        f"prédiction de contrôle {taux:.1f} pour 100 000 passages"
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
