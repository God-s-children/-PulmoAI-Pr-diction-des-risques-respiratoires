"""Tests de la page d'accueil (PULMO-053, PULMO-142)."""

import re
from pathlib import Path

import duckdb
from streamlit.testing.v1 import AppTest

from src.frontend.pages import accueil
from src.frontend.state import get_artifacts
from src.services import models as depot

RACINE = Path(__file__).resolve().parents[1]
APP = RACINE / "src" / "frontend" / "app.py"


def _metriques(racine: Path, mae: str = "229.262505", bas: str = "6.188119", haut: str = "93.193069") -> None:
    dossier = racine / "models"
    dossier.mkdir(parents=True)
    (dossier / "xgboost_final_metrics.csv").write_text(
        f"modele,RMSE,MAE,R2,MAPE\nxgboost_optimized_v1,1,{mae},0.6,16\n",
        encoding="utf-8",
    )
    (dossier / "xgboost_quantiles_metrics.csv").write_text(
        "quantile,MAE_test,coverage_pct,pinball_loss,prediction_moyenne\n"
        f"0.05,1,{bas},1,1\n"
        "0.5,1,50,1,1\n"
        f"0.95,1,{haut},1,1\n",
        encoding="utf-8",
    )


def _page(monkeypatch, racine: Path):
    monkeypatch.setattr(accueil, "RACINE", racine)

    def script():
        import streamlit as st

        from src.frontend.pages.accueil import render_page

        st.session_state.selected_departement = 75
        st.session_state.selected_week = "2025-W01"
        render_page()

    return AppTest.from_function(script, default_timeout=30).run()


def test_render_page_est_appelable(tmp_path, monkeypatch):
    _metriques(tmp_path)
    at = _page(monkeypatch, tmp_path)
    assert not at.exception
    assert callable(accueil.render_page)
    assert at.title[0].value == "PulmoAI"
    mots = re.findall(r"\w+", accueil.DESCRIPTION, flags=re.UNICODE)
    assert len(mots) >= 150
    texte = accueil.DESCRIPTION.casefold()
    for extrait in ("île-de-france", "pollution", "respiratoire", "apprentissage", "causal"):
        assert extrait in texte


def test_avertissements_presents(tmp_path, monkeypatch):
    _metriques(tmp_path)
    at = _page(monkeypatch, tmp_path)
    assert not at.exception
    assert at.warning[0].title == "Avertissements"
    corps = at.warning[0].value.casefold()
    for extrait in ("diagnostic", "département", "avis médical", "biais écologique"):
        assert extrait in corps
    source = Path(accueil.__file__).read_text(encoding="utf-8")
    lignes = [
        ligne
        for ligne in source.splitlines()
        if re.search(r"avertissement|warning|diagnostic", ligne, flags=re.IGNORECASE)
    ]
    assert len(lignes) >= 3


def test_metriques_chargees(tmp_path, monkeypatch):
    _metriques(tmp_path, mae="10.5", bas="5", haut="92")
    lus = accueil.lire_indicateurs(tmp_path)
    assert lus is not None
    assert lus[0] == 10.5
    assert lus[1] == 87
    at = _page(monkeypatch, tmp_path)
    assert not at.exception
    assert len(at.metric) == 4
    par_libelle = {metrique.label: metrique for metrique in at.metric}
    assert par_libelle["Départements"].value == "8"
    assert par_libelle["Départements"].delta == "Île-de-France"
    assert par_libelle["Période"].value == "2021-2026"
    assert "309" in par_libelle["Période"].delta
    assert par_libelle["Erreur absolue moyenne"].value == "10,5"
    assert par_libelle["Erreur absolue moyenne"].delta == "taux pour 100 000"
    assert par_libelle["Couverture à 90 %"].value == "87,0 %"
    assert accueil.lire_indicateurs(tmp_path / "vide") is None
    vide = _page(monkeypatch, tmp_path / "vide")
    assert not vide.exception
    assert vide.metric[2].value == "—"
    assert vide.metric[2].delta == "fichier de métriques absent"


def test_sources_du_pied_de_page(tmp_path, monkeypatch):
    _metriques(tmp_path)
    at = _page(monkeypatch, tmp_path)
    assert not at.exception
    pied = accueil.PIED_DE_PAGE.casefold()
    for extrait in (
        "santé publique france",
        "oscour",
        "atmo france",
        "copernicus era5",
        "données sont ouvertes",
        "modèle est expérimental",
        "licence mit",
        "font-size",
        "odisse.santepubliquefrance.fr",
        "atmo-france.org",
        "cds.climate.copernicus.eu",
    ):
        assert extrait in pied
    assert any("Santé publique France" in bloc.body for bloc in at.html)
    assert "st.columns(4)" in Path(accueil.__file__).read_text(encoding="utf-8")


def _base_semaine(semaine: str):
    connexion = duckdb.connect()
    connexion.execute("CREATE TABLE features (semaine_iso VARCHAR)")
    connexion.execute("INSERT INTO features VALUES (?), (?)", [semaine, "2024-W01"])
    return connexion


def test_donnees_jusqu_a_la_semaine_de_la_base(tmp_path, monkeypatch):
    _metriques(tmp_path)
    monkeypatch.setattr(accueil, "_connexion_donnees", lambda: _base_semaine("2024-W12"))
    at = _page(monkeypatch, tmp_path)
    assert not at.exception
    assert at.session_state.selected_week == "2025-W01"
    annonces = [element.value for element in at.caption]
    assert "Données jusqu'à 2024-W12" in annonces[0]
    assert "2024-W12" not in Path(accueil.__file__).read_text(encoding="utf-8")
    assert at.metric[1].delta == "309 semaines publiées (2024-W12)"


def test_donnees_indisponibles_sans_date_ecrite(tmp_path, monkeypatch):
    _metriques(tmp_path)

    def absente():
        raise duckdb.Error("base fermée")

    monkeypatch.setattr(accueil, "_connexion_donnees", absente)
    at = _page(monkeypatch, tmp_path)
    assert not at.exception
    assert "Données indisponibles" in at.caption[0].value
    assert "W" not in at.caption[0].value.split("Données", maxsplit=1)[1]
    assert at.metric[1].delta == "309 semaines publiées"


def test_boutons_ouvrent_les_pages(tmp_path, monkeypatch):
    _metriques(tmp_path)
    monkeypatch.setattr(accueil, "RACINE", tmp_path)
    get_artifacts.clear()
    monkeypatch.setattr(depot, "load_artifacts", lambda: object())
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    assert at.session_state.page == "Accueil"
    attendu = {
        "Explorer carte risque": "Carte risque",
        "Voir évolution temporelle": "Évolution temporelle",
        "Analyser explicabilité SHAP": "Explicabilité SHAP",
    }
    libelles = [bouton.label for bouton in at.button]
    assert list(attendu) == libelles
    for libelle, page in attendu.items():
        next(bouton for bouton in at.button if bouton.label == libelle).click().run()
        assert not at.exception
        assert at.session_state.page == page
        assert at.session_state.navigation == page
        titres = {
            "Carte risque": "Carte risque respiratoire Île-de-France",
            "Évolution temporelle": "Évolution temporelle taux asthme et pollution",
            "Explicabilité SHAP": "Explicabilité prédictions - SHAP values",
        }
        if page in titres:
            assert at.main.title[0].value == titres[page]
        else:
            assert at.main.header[0].value == page
        at.sidebar.radio[0].set_value("Accueil").run()
