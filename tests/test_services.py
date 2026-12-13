"""Tests de la couche de services (PULMO-078)."""

import json
import math
import pickle
import re
import shutil
from datetime import date, timedelta
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest
import shap
import xgboost

from src.models.train_xgboost import liste_variables, matrice
from src.processing.feature_engineering import creer_variables
from src.services import DonneesIndisponibles, ParametreInvalide
from src.services import models as depot
from src.services.data import get_data, pythoniser, requete_lignes
from src.services.explain import explain
from src.services.features import prepare_features
from src.services.models import Artefacts, load_artifacts, mo_depuis_ru_maxrss, reinitialiser_cache
from src.services.prediction import predict, taux_depuis_log

RACINE = Path(__file__).resolve().parents[1]
BASE = RACINE / "data" / "pulmoai.duckdb"
FICHIER_FEATURES = RACINE / "data" / "features" / "features.csv"
MODELE = RACINE / "models" / "xgboost_v1.pkl"
LOCAUX = pytest.mark.skipif(
    not (BASE.is_file() and FICHIER_FEATURES.is_file() and MODELE.is_file()),
    reason="base, features.csv ou modèle absents",
)
DEPARTEMENTS = ["75", "77"]


def _brut() -> pd.DataFrame:
    """Douze semaines pour deux départements. Le pollen de 2024-W01 est vide."""
    lignes = []
    for dep in DEPARTEMENTS:
        for i in range(12):
            jour = date(2024, 1, 1) + timedelta(weeks=i)
            annee, numero, _ = jour.isocalendar()
            lignes.append(
                {
                    "departement": dep,
                    "semaine": f"{annee}-W{numero:02d}",
                    "jour": jour,
                    "taux_asthme": 200.0 if dep == "75" else 250.0,
                    "pm25_mean": 10.0,
                    "no2_mean": 20.0,
                    "o3_mean": 40.0,
                    "temperature_mean": 12.0,
                    "humidity_mean": 60.0,
                    "ira_incidence_regional": 100.0,
                    "pollen_total": np.nan if i == 0 else 5.0,
                    "vacances": False,
                    "ferie": False,
                    "periode_covid": False,
                }
            )
    return pd.DataFrame(lignes)


def _base(brut: pd.DataFrame) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.register("src", brut)
    con.execute(
        """
        CREATE TABLE features AS
        SELECT departement, jour AS semaine, semaine AS semaine_iso, taux_asthme,
               pm25_mean, no2_mean, o3_mean, temperature_mean, humidity_mean,
               ira_incidence_regional, ira_incidence_regional AS ira_lag0,
               pollen_total, vacances, ferie, periode_covid
        FROM src
        """
    )
    return con


def _modele(x: pd.DataFrame, y: pd.Series, alpha: float | None):
    params = {"n_estimators": 20, "max_depth": 3, "random_state": 0, "n_jobs": 1, "verbosity": 0}
    if alpha is None:
        params["objective"] = "reg:squarederror"
    else:
        params["objective"] = "reg:quantileerror"
        params["quantile_alpha"] = alpha
    modele = xgboost.XGBRegressor(**params)
    modele.fit(x, y)
    return modele


@pytest.fixture
def art(monkeypatch):
    brut = _brut()
    construit = creer_variables(brut.drop(columns="jour"))
    variables = liste_variables(list(construit.columns))
    x = matrice(construit, variables)
    y = np.log(construit["taux_asthme"] + 1)
    modele = _modele(x, y, None)
    artefact = Artefacts(
        modele=modele,
        quantiles={
            nom: _modele(x, y, alpha) for nom, alpha in (("q05", 0.05), ("q50", 0.5), ("q95", 0.95))
        },
        explicateur=shap.TreeExplainer(modele),
        variables=variables,
        connexion=_base(brut),
    )
    monkeypatch.setattr(depot, "load_artifacts", lambda racine=None: artefact)
    return artefact


def test_prepare_features_recalcule_les_retards(art):
    brut = _brut()
    attendu = creer_variables(brut.drop(columns="jour"))
    attendu = attendu[(attendu["departement"] == "75") & (attendu["semaine"] == "2024-W12")]
    obtenu = prepare_features("75", "2024-W12", None, art.connexion)
    assert list(obtenu.columns) == art.variables
    for colonne in art.variables:
        if colonne.startswith("dep_"):
            assert obtenu[colonne].iloc[0] == (1.0 if colonne == "dep_75" else 0.0)
        else:
            assert obtenu[colonne].iloc[0] == pytest.approx(float(attendu[colonne].iloc[0]), abs=1e-6)


def test_scenario_remplace_lexposition_courante(art):
    obtenu = prepare_features(75, "2024-W12", {"pm25": 80, "humidity": 40}, art.connexion)
    assert obtenu["pm25_lag0"].iloc[0] == pytest.approx(80)
    assert obtenu["pm25_ma2"].iloc[0] == pytest.approx(45)
    assert obtenu["humidity_lag0"].iloc[0] == pytest.approx(40)
    assert obtenu["pm25_lag1"].iloc[0] == pytest.approx(10)


def test_prediction_sur_la_derniere_semaine(art):
    semaine = str(
        art.connexion.execute(
            "SELECT max(semaine_iso) FROM features WHERE departement = '75'"
        ).fetchone()[0]
    )
    resultat = predict(75, semaine, artefacts=art)
    taux = resultat["taux_predit"]
    bornes = resultat["intervalle_prediction_90"]
    assert bornes["lower"] <= taux <= bornes["upper"]


def test_predict_bornes_et_idempotence(art):
    premier = predict(75, "2024-W12")
    second = predict("75", "2024-W12", {})
    assert 0 <= premier["taux_predit"] <= 5000
    intervalle = premier["intervalle_prediction_90"]
    assert intervalle["lower"] <= premier["taux_predit"] <= intervalle["upper"]
    assert premier["scenario"] is False
    assert second["scenario"] is False
    assert second["taux_predit"] == premier["taux_predit"]
    assert "T" in premier["timestamp_prediction"]
    scenario = predict(75, "2024-W12", {"no2": 0, "o3": 30, "temperature": -2})
    assert scenario["scenario"] is True
    assert scenario["departement"] == 75


def test_taux_negatif_ramene_a_zero():
    assert taux_depuis_log(-3) == 0
    assert taux_depuis_log(float("nan")) == 0
    assert taux_depuis_log(math.log(51)) == pytest.approx(50)


def test_historique_absent_ou_trop_court(art):
    with pytest.raises(DonneesIndisponibles):
        predict(75, "2030-W01")
    with pytest.raises(DonneesIndisponibles):
        prepare_features("75", "2024-W01", None, art.connexion)


def test_parametres_invalides(art):
    with pytest.raises(ParametreInvalide):
        predict(99, "2024-W12")
    with pytest.raises(ParametreInvalide):
        predict(75, "2024-W54")
    with pytest.raises(ParametreInvalide):
        predict(75, "semaine")
    with pytest.raises(ParametreInvalide):
        predict(True, "2024-W12")
    with pytest.raises(ParametreInvalide):
        predict(75, "2024-W12", {"pm25": -1})
    with pytest.raises(ParametreInvalide):
        predict(75, "2024-W12", {"humidity": 101})
    with pytest.raises(ParametreInvalide):
        predict(75, "2024-W12", {"inconnu": 1})
    with pytest.raises(ParametreInvalide):
        get_data(75, "2024-W12", "2024-W01", ["pm25"])
    with pytest.raises(ParametreInvalide):
        get_data(75, "2024-W01", "2024-W02", ["taux_asthme", "taux_asthme"])
    with pytest.raises(ParametreInvalide):
        get_data(75, "2024-W01", "2024-W02", ["pm25"], limit=5001)
    with pytest.raises(ParametreInvalide):
        get_data(75, "2024-W01", "2024-W02", ["pm25"], offset=-1)
    with pytest.raises(ParametreInvalide):
        get_data(75, "2024-W01", "2024-W02", ["pm25"], limit=True)


def test_get_data_filtre_pagination_et_correspondance(art):
    page = get_data(75, "2024-W01", "2024-W12", ["ira", "pm25", "pollen", "vacances"], limit=2, offset=2)
    assert page["total"] == 12
    assert page["limit"] == 2 and page["offset"] == 2
    assert [p["semaine"] for p in page["donnees"]] == ["2024-W03", "2024-W04"]
    assert page["donnees"][0]["departement"] == 75
    assert page["donnees"][0]["ira"] == pytest.approx(100)
    assert page["donnees"][0]["pm25"] == pytest.approx(10)
    assert page["donnees"][0]["vacances"] is False
    vide = get_data("75", "2024-W01", "2024-W01", ["pollen"])
    assert vide["donnees"][0]["pollen"] is None
    tout = get_data(None, "2024-W01", "2024-W12", ["taux_asthme"], limit=1000)
    assert tout["total"] == 24
    assert {p["departement"] for p in tout["donnees"]} == {75, 77}


def test_get_data_injection(art):
    class Espion:
        def __init__(self, con):
            self.con = con
            self.appels = []

        def execute(self, sql, params=None):
            self.appels.append((sql, list(params)))
            return self.con.execute(sql, params)

    espion = Espion(art.connexion)
    art.connexion = espion
    with pytest.raises(ParametreInvalide):
        get_data("75; DROP TABLE features", "2024-W01", "2024-W12", ["pm25"])
    with pytest.raises(ParametreInvalide):
        get_data(75, "2024-W01", "2024-W12", ["pm25; DROP TABLE features"])
    assert espion.appels == []
    page = get_data(75, "2024-W01", "2024-W03", ["pm25"], limit=10)
    assert page["total"] == 3
    assert requete_lignes(["pm25"], True).count("?") == 5
    for sql, params in espion.appels:
        assert "2024-W01" not in sql
        assert "DROP" not in sql
        assert "?" in sql
        assert any(isinstance(p, date) for p in params)
    assert get_data(75, "2024-W01", "2024-W12", ["taux_asthme"], limit=1)["total"] == 12


def test_explain_additivite(art):
    detail = explain(75, "2024-W12")
    assert len(detail["top_contributors"]) == 10
    absolus = [abs(c["shap_value"]) for c in detail["top_contributors"]]
    assert absolus == sorted(absolus, reverse=True)
    assert set(detail["shap_values"]) == set(art.variables)
    ecart = abs(sum(detail["shap_values"].values()) - (detail["prediction"] - detail["expected_value"]))
    assert ecart < 0.01
    with pytest.raises(ParametreInvalide):
        explain(99, "2024-W12")


def test_pythoniser_et_memoire():
    assert pythoniser(np.int64(3)) == 3
    assert pythoniser(np.float64("nan")) is None
    assert pythoniser(True) is True
    assert pythoniser(None) is None
    assert pythoniser(pd.NA) is None
    assert mo_depuis_ru_maxrss(1024, "linux") == 1
    assert mo_depuis_ru_maxrss(1024 * 1024, "darwin") == 1
    assert depot.memoire_residente_mo() > 0


def test_chargement_unique_et_fichiers(tmp_path, monkeypatch):
    reinitialiser_cache()
    appels = []
    sentinelle = object()

    def faux(racine):
        appels.append(racine)
        return sentinelle

    monkeypatch.setattr(depot, "_charger", faux)
    try:
        assert load_artifacts() is sentinelle
        assert load_artifacts() is sentinelle
        assert len(appels) == 1
    finally:
        reinitialiser_cache()
        monkeypatch.undo()

    vide = tmp_path / "vide"
    vide.mkdir()
    with pytest.raises(DonneesIndisponibles):
        load_artifacts(vide)

    racine = tmp_path / "projet"
    (racine / "config").mkdir(parents=True)
    shutil.copy(RACINE / "config" / "config.yaml", racine / "config" / "config.yaml")
    with pytest.raises(DonneesIndisponibles):
        load_artifacts(racine)

    dossier = racine / "artifacts"
    dossier.mkdir()
    base = dossier / "pulmoai.duckdb"
    con = duckdb.connect(str(base))
    con.execute("CREATE TABLE features (departement VARCHAR)")
    con.close()
    (dossier / "xgboost_v1_metadata.json").write_text(
        json.dumps({"features": ["pm25_lag0"]}), encoding="utf-8"
    )
    with pytest.raises(DonneesIndisponibles):
        load_artifacts(racine)
    for nom in (
        "xgboost_v1.pkl",
        "xgboost_q05_v1.pkl",
        "xgboost_q50_v1.pkl",
        "xgboost_q95_v1.pkl",
        "shap_explainer_v1.pkl",
    ):
        with (dossier / nom).open("wb") as fichier:
            pickle.dump({"nom": nom}, fichier)
    charge = load_artifacts(racine)
    try:
        assert charge.variables == ["pm25_lag0"]
        assert set(charge.quantiles) == {"q05", "q50", "q95"}
    finally:
        charge.connexion.close()


def test_pas_de_streamlit_ni_fastapi():
    for chemin in (RACINE / "src" / "services").glob("*.py"):
        assert re.search(r"import (streamlit|fastapi)", chemin.read_text(encoding="utf-8")) is None


@LOCAUX
def test_egalite_features_csv():
    reinitialiser_cache()
    art = load_artifacts()
    obtenu = prepare_features(75, "2025-W10", None, art.connexion)
    csv = pd.read_csv(FICHIER_FEATURES, dtype={"departement": str, "semaine": str})
    ligne = csv[(csv["departement"] == "75") & (csv["semaine"] == "2025-W10")]
    assert len(ligne) == 1
    assert list(obtenu.columns) == art.variables
    for colonne in art.variables:
        if colonne.startswith("dep_"):
            assert obtenu[colonne].iloc[0] == (1.0 if colonne == "dep_75" else 0.0)
            continue
        attendu = ligne[colonne].iloc[0]
        valeur = obtenu[colonne].iloc[0]
        if pd.isna(attendu):
            assert pd.isna(valeur)
        else:
            assert float(valeur) == pytest.approx(float(attendu), abs=1e-3, rel=1e-4)


@LOCAUX
def test_predict_et_explain_paris():
    reinitialiser_cache()
    resultat = predict(75, "2025-W10")
    assert 0 <= resultat["taux_predit"] <= 5000
    bornes = resultat["intervalle_prediction_90"]
    assert bornes["lower"] <= resultat["taux_predit"] <= bornes["upper"]
    assert resultat["scenario"] is False
    detail = explain(75, "2025-W10")
    ecart = abs(sum(detail["shap_values"].values()) - (detail["prediction"] - detail["expected_value"]))
    assert ecart < 0.01
    assert len(detail["top_contributors"]) == 10
