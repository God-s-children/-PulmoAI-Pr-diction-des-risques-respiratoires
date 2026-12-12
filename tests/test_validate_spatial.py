"""Tests de la validation croisée spatiale (PULMO-046), sur un petit panel simulé.

Les arbres sont volontairement courts. Aucun test n'impose la valeur des métriques réelles."""

import copy
import json
import pickle
from datetime import date

import pandas as pd
import pytest
import xgboost

from src.config.load_config import load_config
from src.models import optimize_xgboost as ox
from src.models import train_xgboost as tx
from src.models import validate_spatial as vs
from tests.test_xgboost_baseline import table

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
PARAMS = {
    "n_estimators": 5,
    "max_depth": 2,
    "learning_rate": 0.1,
    "subsample": 1.0,
    "colsample_bytree": 1.0,
}
TRAIN = table(date(2021, 2, 1), 24, 1)
TEST = table(date(2025, 1, 6), 8, 2)


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine, params=None):
    jeux = racine / "data" / "models"
    jeux.mkdir(parents=True)
    TRAIN.to_csv(jeux / "train.csv", index=False)
    TEST.to_csv(jeux / "test.csv", index=False)
    modeles = racine / "models"
    modeles.mkdir()
    (modeles / "xgboost_best_params.json").write_text(
        json.dumps(params if params is not None else PARAMS), encoding="utf-8"
    )
    variables = tx.liste_variables(list(TRAIN.columns))
    modele = xgboost.XGBRegressor(**{**ox.FIXES, **PARAMS})
    garder = TRAIN[tx.CIBLE].notna()
    modele.fit(tx.matrice(TRAIN.loc[garder], variables), tx.cible_log(TRAIN.loc[garder, tx.CIBLE]))
    (modeles / "xgboost_optimized_v1.pkl").write_bytes(pickle.dumps(modele))
    (modeles / "xgboost_optimized_metadata.json").write_text(
        json.dumps({"features": variables}), encoding="utf-8"
    )


def test_huit_decoupages_sans_semaine_de_test_dans_l_entrainement():
    vus = []
    for dept in DEPARTEMENTS:
        appris, evalue = vs.decouper(TRAIN, TEST, dept, spatial=False)
        vs.verifier_separation(appris, evalue)
        assert str(dept) not in set(appris["departement"].astype(str))
        assert set(evalue["departement"].astype(str)) == {dept}
        assert not (set(appris["semaine"]) & set(evalue["semaine"]))
        assert appris["semaine"].map(vs.sd.lundi).max() < evalue["semaine"].map(vs.sd.lundi).min()
        vus.append(dept)
    assert vus == DEPARTEMENTS
    melange = pd.concat([TRAIN, TEST], ignore_index=True)
    with pytest.raises(vs.ErreurValidation, match="semaines de test"):
        vs.verifier_separation(melange, TEST)


def test_protocole_spatial_partage_les_semaines_et_retire_les_indicatrices():
    for dept in ("75", "95"):
        appris, evalue = vs.decouper(TRAIN, TEST, dept, spatial=True)
        assert set(appris["semaine"]) & set(evalue["semaine"])
        assert len(evalue) > len(TEST[TEST["departement"] == dept])
    variables = vs.variables_sans_departement(list(TRAIN.columns))
    assert variables and not any(v.startswith("dep_") for v in variables)
    with pytest.raises(vs.ErreurValidation, match="vide"):
        vs.decouper(TRAIN, TEST, "99", spatial=False)


def test_calcul_des_metriques_sur_un_exemple_fixe():
    y = pd.Series([10.0, 20.0, 30.0])
    m = vs.bl.metriques(y, pd.Series([12.0, 18.0, 36.0]))
    assert m["MAE"] == pytest.approx((2 + 2 + 6) / 3)
    assert m["RMSE"] == pytest.approx(((4 + 4 + 36) / 3) ** 0.5)
    assert vs._ecart(110, 100) == pytest.approx(10)
    assert "10,0 %" in vs._phrase_ecart(10)
    assert "en dessous" in vs._phrase_ecart(5)
    assert "au-dessus" in vs._phrase_ecart(40)
    assert "inférieure" in vs._phrase_ecart(-3)
    assert "reste faible" in vs._lecture_ecart(0.5, 31)
    assert "écart est large" in vs._lecture_ecart(40, 10)
    with pytest.raises(vs.ErreurValidation):
        vs._ecart(1, 0)


def test_synthese_et_comparaison_des_trois_validations():
    par_pli = pd.DataFrame(
        [
            {"fold_dept": d, "protocole": proto, "MAE": 100.0 + i, "RMSE": 120.0, "R2": 0.5, "n_samples": 10}
            for proto in (vs.PROTO_ST, vs.PROTO_SP)
            for i, d in enumerate(DEPARTEMENTS)
        ]
    )
    synthese = vs.synthetiser(par_pli)
    assert synthese["protocole"].tolist() == [vs.PROTO_ST, vs.PROTO_SP]
    assert (synthese["n_decoupages"] == 8).all()
    assert synthese.loc[0, "MAE_moyenne"] == pytest.approx(103.5)
    assert synthese.loc[0, "MAE_ecart_type"] == pytest.approx(par_pli[par_pli.protocole == vs.PROTO_ST]["MAE"].std(ddof=1))
    temporel = pd.DataFrame(
        {"fold_dept": DEPARTEMENTS, "MAE": 80.0, "RMSE": 90.0, "R2": 0.7, "n_samples": 10}
    )
    comparatif = vs.comparer(temporel, synthese)
    assert comparatif["validation_type"].tolist() == [
        "temporelle",
        "spatio_temporelle",
        "spatiale",
    ]
    assert list(comparatif.columns) == ["validation_type", "MAE", "RMSE", "R2"]
    texte = vs.rapport(
        par_pli, synthese, comparatif, temporel, ("2024-W52", "2025-W01"), mae_pool=80.0
    )
    assert "| validation_type | MAE | RMSE | R2 |" in texte
    assert "optimiste" in texte and "recalibrage local" in texte
    assert "spatio_temporel" in texte and "75" in texte
    assert len(texte.splitlines()) > 40


def test_execution_complete(tmp_path, config):
    preparer(tmp_path)
    assert vs.executer(config, racine=tmp_path) == 0
    chemin = tmp_path / "models" / "spatial_cv_metrics_by_fold.csv"
    assert len(chemin.read_text(encoding="utf-8").splitlines()) == 17
    metriques = pd.read_csv(chemin, dtype={"fold_dept": str})
    assert (metriques.groupby("protocole").size() == 8).all()
    assert set(metriques["protocole"]) == {vs.PROTO_ST, vs.PROTO_SP}
    assert set(metriques["fold_dept"]) == set(DEPARTEMENTS)
    assert metriques[["MAE", "RMSE", "R2", "n_samples"]].notna().all().all()
    synthese = pd.read_csv(tmp_path / "models" / "spatial_cv_metrics_summary.csv")
    assert len(synthese) == 2 and synthese["n_decoupages"].tolist() == [8, 8]
    rapport = (tmp_path / "docs" / vs.RAPPORT_NOM).read_text(encoding="utf-8")
    assert "| validation_type | MAE | RMSE | R2 |" in rapport
    assert "temporelle" in rapport and "spatio_temporelle" in rapport and "spatiale" in rapport
    journal = (tmp_path / "logs" / vs.JOURNAL_NOM).read_text(encoding="utf-8")
    assert "SUCCESS" in journal


def test_erreurs(tmp_path, config):
    assert vs.executer(config, racine=tmp_path) == 1
    assert vs.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    preparer(tmp_path, params={**PARAMS, "gamma": 0})
    assert vs.executer(config, racine=tmp_path) == 1
    court = par_pli_court()
    with pytest.raises(vs.ErreurValidation, match="découpages"):
        vs.synthetiser(court)


def par_pli_court():
    return pd.DataFrame(
        [
            {
                "fold_dept": "75",
                "protocole": vs.PROTO_ST,
                "MAE": 1.0,
                "RMSE": 1.0,
                "R2": 0.0,
                "n_samples": 4,
            }
        ]
    )
