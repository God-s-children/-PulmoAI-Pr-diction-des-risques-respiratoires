"""Tests du squelette Streamlit (PULMO-052)."""

import re
from pathlib import Path

from PIL import Image
from streamlit.testing.v1 import AppTest

from src.frontend.pages import accueil, carte, evolution, explicabilite
from src.frontend.state import DEPARTEMENT_DEFAUT, SEMAINE_DEFAUT, get_artifacts
from src.services import DonneesIndisponibles
from src.services import models as depot

RACINE = Path(__file__).resolve().parents[1]
APP = RACINE / "src" / "frontend" / "app.py"
LOGO = RACINE / "docs" / "logo_pulmoai.png"
PAGES = ("Accueil", "Carte risque", "Évolution temporelle", "Explicabilité SHAP")


def _application(monkeypatch, chargeur):
    get_artifacts.clear()
    monkeypatch.setattr(depot, "load_artifacts", chargeur)
    return AppTest.from_file(str(APP), default_timeout=30).run()


def test_app_et_pages_importables():
    from src.frontend import app

    assert callable(app.main)
    for module in (accueil, carte, evolution, explicabilite):
        assert callable(module.render_page)


def test_session_et_navigation(monkeypatch):
    at = _application(monkeypatch, lambda: object())
    assert not at.exception
    assert at.session_state.selected_departement == DEPARTEMENT_DEFAUT == 75
    assert at.session_state.selected_week == SEMAINE_DEFAUT == "2025-W01"
    assert at.sidebar.radio[0].options == list(PAGES)
    assert at.sidebar.radio[0].value == "Accueil"
    assert at.sidebar.header[0].value == "Navigation"
    assert at.main.title[0].value == "PulmoAI"
    assert at.session_state.page == "Accueil"
    at.session_state.selected_departement = 92
    for nom in PAGES[1:]:
        at.sidebar.radio[0].set_value(nom).run()
        assert not at.exception
        titres = {
            "Carte risque": "Carte risque respiratoire Île-de-France",
            "Évolution temporelle": "Évolution temporelle taux asthme et pollution",
            "Explicabilité SHAP": "Explicabilité prédictions - SHAP values",
        }
        if nom in titres:
            assert at.main.title[0].value == titres[nom]
        else:
            assert at.main.header[0].value == nom
        assert at.session_state.selected_departement == 92
        assert at.session_state.selected_week == "2025-W01"


def test_journal_page_sans_donnee_personnelle(monkeypatch, caplog):
    import logging

    caplog.set_level(logging.INFO, logger="pulmoai.app")
    at = _application(monkeypatch, lambda: object())
    assert not at.exception
    messages = [r.getMessage() for r in caplog.records if r.name == "pulmoai.app"]
    assert any(re.fullmatch(r"page=Accueil duree_ms=\d+", message) for message in messages)
    for message in messages:
        assert "departement" not in message
        assert "@" not in message


def test_cache_des_modeles(monkeypatch):
    appels = []
    modele = object()

    def chargeur():
        appels.append(1)
        return modele

    monkeypatch.setattr(depot, "load_artifacts", chargeur)
    get_artifacts.clear()
    assert get_artifacts() is get_artifacts() is modele
    assert appels == [1]


def test_logo_et_style():
    assert LOGO.is_file()
    with Image.open(LOGO) as image:
        assert image.size == (200, 200)
    style = (RACINE / "src" / "frontend" / "style.css").read_text(encoding="utf-8")
    source = APP.read_text(encoding="utf-8")
    assert "#0066CC" in style and "#FF6B35" in style and "Roboto" in style
    assert "unsafe_allow_html=True" in source
    assert "page_title=\"PulmoAI\"" in source or "page_title='PulmoAI'" in source


def test_pas_d_appel_http():
    for chemin in (RACINE / "src" / "frontend").rglob("*.py"):
        assert re.search(r"requests\.|aiohttp|httpx", chemin.read_text(encoding="utf-8")) is None


def test_modeles_indisponibles(monkeypatch):
    def echec():
        raise DonneesIndisponibles("base absente")

    at = _application(monkeypatch, echec)
    assert at.error
    assert "base absente" in at.error[0].value


def test_initialiser_ne_remplace_pas_un_choix(monkeypatch):
    def script():
        import streamlit as st

        from src.frontend.state import initialiser_session

        st.session_state.selected_departement = 93
        st.session_state.selected_week = "2025-W10"
        initialiser_session()
        st.write(f"{st.session_state.selected_departement} {st.session_state.selected_week}")

    at = AppTest.from_function(script).run()
    assert not at.exception
    assert at.markdown[0].value == "93 2025-W10"
