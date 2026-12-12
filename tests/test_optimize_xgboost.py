"""Tests de l'optimisation des hyperparamètres de XGBoost (PULMO-038), sur des jeux simulés."""

import copy
import json
import pickle
from datetime import date

import numpy as np
import pytest

from src.config.load_config import load_config
from src.models import baselines as bl
from src.models import optimize_xgboost as ox
from tests.test_xgboost_baseline import DEPARTEMENTS, table

TRAIN = table(date(2021, 2, 1), 120, 1)
TEST = table(date(2025, 1, 6), 30, 2)
PETITE_GRILLE = {"n_estimators": [20, 40], "max_depth": [3], "learning_rate": [0.1]}


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine, train=TRAIN, test=TEST):
    dossier = racine / "data" / bl.JEUX_RELATIFS
    dossier.mkdir(parents=True)
    train.to_csv(dossier / "train.csv", index=False)
    test.to_csv(dossier / "test.csv", index=False)


def test_grille_du_ticket():
    assert ox.GRILLE == {
        "n_estimators": [50, 100, 200],
        "max_depth": [4, 6, 8],
        "learning_rate": [0.01, 0.05, 0.1],
        "subsample": [0.7, 0.8, 1.0],
        "colsample_bytree": [0.7, 0.8, 1.0],
    }
    assert int(np.prod([len(v) for v in ox.GRILLE.values()])) == 243


def test_decoupages_sur_les_semaines():
    # lignes triées par département : un TimeSeriesSplit sur les lignes découperait par département
    trie = TRAIN.sort_values(["departement", "semaine"]).reset_index(drop=True)
    decoupages = ox.decoupages_par_semaine(trie)
    assert len(decoupages) == 5
    for a, b in decoupages:
        semaines_a, semaines_b = set(trie.iloc[a]["semaine"]), set(trie.iloc[b]["semaine"])
        assert not semaines_a & semaines_b
        assert max(semaines_a) < min(semaines_b)
        # toutes les lignes d'une semaine restent ensemble : 8 départements par semaine
        assert len(b) == len(semaines_b) * len(DEPARTEMENTS)
        assert set(trie.iloc[b]["departement"]) == set(DEPARTEMENTS)


def test_controle_des_fuites():
    trie = TRAIN.reset_index(drop=True)
    a, b = ox.decoupages_par_semaine(trie)[0]
    borne = ox.verifier_decoupage(trie, a, b, DEPARTEMENTS)
    assert borne["train_fin"] < borne["validation_debut"]
    with pytest.raises(ox.ErreurFuite, match="entraînement jusqu"):
        ox.verifier_decoupage(trie, b, a, DEPARTEMENTS)
    with pytest.raises(ox.ErreurFuite):
        ox.verifier_decoupage(trie, np.concatenate([a, b[:1]]), b, DEPARTEMENTS)
    sans_93 = b[trie.iloc[b]["departement"].to_numpy() != "93"]
    with pytest.raises(ox.ErreurFuite, match="départements absents"):
        ox.verifier_decoupage(trie, a, sans_93, DEPARTEMENTS)
    with pytest.raises(ox.ErreurFuite, match="postérieur"):
        ox.verifier_test_posterieur(TEST, TRAIN)


def test_recherche_executee_et_amelioration(tmp_path):
    recherche, variables, bornes, mae_opt, mae_037, n = ox.optimiser(TRAIN, TEST, PETITE_GRILLE)
    assert len(recherche.cv_results_["params"]) == 2
    assert set(recherche.best_params_) == set(PETITE_GRILLE)
    assert recherche.best_score_ < 0  # neg_mean_absolute_error
    assert len(bornes) == 5 and n == len(TEST)
    assert ox.gain_pct(mae_037, mae_opt["MAE"]) == pytest.approx(
        100 * (mae_037 - mae_opt["MAE"]) / mae_037
    )
    assert ox.gain_pct(100.0, 95.0) == pytest.approx(5.0)
    with pytest.warns(UserWarning, match="smaller than n_iter"):
        aleatoire = ox.rechercher(
            ox.tx.matrice(TRAIN, variables),
            ox.tx.cible_log(TRAIN["taux_asthme"]),
            ox.decoupages_par_semaine(TRAIN),
            {"n_estimators": list(range(10, 70, 10))},
            aleatoire=True,
        )
    assert len(aleatoire.cv_results_["params"]) == 6  # au plus 50 tirages, ici 6 combinaisons


def test_fichiers_meilleurs_parametres_pkl_et_metadonnees(tmp_path, config):
    preparer(tmp_path)
    assert ox.executer(config, racine=tmp_path, grille=PETITE_GRILLE) == 0
    dossier = tmp_path / "models"
    params = json.loads((dossier / "xgboost_best_params.json").read_text(encoding="utf-8"))
    assert set(params) == set(PETITE_GRILLE)
    assert (dossier / "xgboost_optimized_v1.pkl").stat().st_size < 50 * 1024 * 1024
    modele = pickle.loads((dossier / "xgboost_optimized_v1.pkl").read_bytes())
    assert modele.get_params()["n_estimators"] == params["n_estimators"]
    meta = json.loads((dossier / "xgboost_optimized_metadata.json").read_text(encoding="utf-8"))
    for cle in (
        "meilleurs_parametres",
        "mae_validation_croisee_log",
        "mae_test",
        "improvement_pct",
    ):
        assert cle in meta
    assert meta["statut"] == ("SUCCESS" if meta["improvement_pct"] >= 5 else "WARNING")


def test_journal_des_decoupages(tmp_path, config):
    preparer(tmp_path)
    ox.executer(config, racine=tmp_path, grille=PETITE_GRILLE)
    lignes = (tmp_path / "logs" / ox.JOURNAL_DECOUPAGES).read_text(encoding="utf-8").splitlines()
    decoupages = [json.loads(ligne) for ligne in lignes]
    assert [d["decoupage"] for d in decoupages] == [1, 2, 3, 4, 5]
    for d in decoupages:
        assert d["train_debut"] <= d["train_fin"] < d["validation_debut"] <= d["validation_fin"]


def test_erreurs(tmp_path, config):
    assert ox.executer(config, racine=tmp_path) == 1
    preparer(tmp_path, train=TEST, test=TRAIN)  # test antérieur à l'entraînement
    assert ox.executer(config, racine=tmp_path, grille=PETITE_GRILLE) == 1
    autre = tmp_path / "autre"
    preparer(autre, train=TRAIN.drop(columns="humidity_mean"))
    assert ox.executer(config, racine=autre, grille=PETITE_GRILLE) == 1
    assert ox.main(["--config", str(tmp_path / "absente.yaml")]) == 2
