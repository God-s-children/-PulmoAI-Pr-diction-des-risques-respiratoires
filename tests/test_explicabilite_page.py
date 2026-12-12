"""Tests de la page d'explicabilité SHAP (PULMO-056)."""

from pathlib import Path

import plotly.graph_objects as go
from streamlit.testing.v1 import AppTest

from src.frontend.pages import explicabilite
from src.frontend.state import get_artifacts
from src.services import models as depot

RACINE = Path(__file__).resolve().parents[1]
APP = RACINE / "src" / "frontend" / "app.py"
MEDIANES = {"pm25": 8.0, "no2": 12.0, "o3": 50.0, "temperature": 12.0, "humidity": 70.0}


def _contribution(feature, shap, valeur):
    return {"feature": feature, "shap_value": shap, "feature_value": valeur}


def _detail(departement=75):
    contributeurs = [
        _contribution("pm25_lag0", 0.25, 18.0),
        _contribution("no2_lag0", -0.10, 20.0),
        _contribution("o3_lag0", 0.05, 40.0),
        _contribution("temperature_lag0", 0.04, 15.0),
        _contribution("humidity_lag1", -0.03, 60.0),
        _contribution("pm25_lag1", 0.02, 9.0),
        _contribution("vacances", -0.02, 1.0),
        _contribution("dep_75", 0.01, 1.0),
        _contribution("ferie", 0.01, 0.0),
        _contribution("pollen_lag0", -0.01, 2.0),
    ]
    return {
        "departement": departement,
        "semaine": "2025-W10",
        "shap_values": {item["feature"]: item["shap_value"] for item in contributeurs},
        "expected_value": 6.0,
        "prediction": 6.22,
        "top_contributors": contributeurs,
    }


def _textes(fig) -> str:
    return " ".join(annotation.text or "" for annotation in fig.layout.annotations)


def _page(monkeypatch):
    get_artifacts.clear()
    explicabilite.explication_cachee.clear()
    monkeypatch.setattr(depot, "load_artifacts", lambda: object())
    monkeypatch.setattr(explicabilite, "semaines_disponibles", lambda: ["2025-W01", "2026-W49"])
    monkeypatch.setattr(explicabilite, "medianes_exposition", lambda: MEDIANES)
    monkeypatch.setattr(explicabilite, "explain", lambda *args, **kwargs: _detail(args[0]))
    monkeypatch.setattr(
        explicabilite,
        "valeurs_observees",
        lambda departement, semaine: {cle: 3.0 for cle, *_ in explicabilite.CHAMPS},
    )
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    at.sidebar.radio[0].set_value("Explicabilité SHAP").run()
    return at


def test_render_page_est_appelable(monkeypatch):
    at = _page(monkeypatch)
    assert not at.exception
    assert at.main.title[0].value == "Explicabilité prédictions - SHAP values"
    assert at.sidebar.selectbox[0].label == "Département"
    assert at.sidebar.selectbox[1].label == "Semaine"
    assert at.sidebar.checkbox[0].label == "Mode scénario"
    textes = [element.value for element in at.markdown]
    assert any("Interprétation vulgarisée" in texte for texte in textes)
    assert sum(explicabilite.RAPPEL in texte for texte in textes) >= 3
    assert any(bouton.label == "Comparer avec autre département" for bouton in at.button)


def test_service_simule_sans_http(monkeypatch):
    appels = []

    def explain(departement, semaine, overrides=None):
        appels.append((departement, semaine, overrides))
        return _detail(departement)

    monkeypatch.setattr(explicabilite, "explain", explain)
    explicabilite.explication_cachee.clear()
    detail = explicabilite.explication_cachee(75, "2025-W10", None)
    assert detail["expected_value"] == 6.0
    assert "top_contributors" in detail and "shap_values" in detail
    assert appels == [(75, "2025-W10", None)]
    source = Path(explicabilite.__file__).read_text(encoding="utf-8")
    assert "requests" not in source and "httpx" not in source and "aiohttp" not in source
    assert "@st.cache_data" in source
    assert "Calcul SHAP values..." in source
    assert "explain(" in source


def test_cascade():
    figure = explicabilite.graphique_cascade(_detail())
    assert isinstance(figure, go.Figure)
    trace = figure.data[0]
    assert trace.orientation == "h"
    assert trace.increasing.marker.color == explicabilite.ROUGE
    assert trace.decreasing.marker.color == explicabilite.BLEU
    assert list(trace.measure).count("relative") >= 10
    assert "Valeur de base" in list(trace.y)
    assert "Prédiction" in list(trace.y)
    assert any("PM2.5" in str(etiquette) for etiquette in trace.y)
    assert explicabilite.NOTE_ECHELLE in _textes(figure)
    assert figure.layout.xaxis.title.text == "Valeur SHAP"


def test_interpretations():
    phrases = explicabilite.phrases_vulgarisees(_detail(), MEDIANES)
    assert len(phrases) == 5
    assert sum(explicabilite.RAPPEL in phrase for phrase in phrases) >= 3
    assert "au-dessus de la médiane" in phrases[0]
    assert "PM2.5" in phrases[0]
    assert "vers le haut" in phrases[0]
    assert "vers le bas" in phrases[1]


def test_comparaison(monkeypatch):
    at = _page(monkeypatch)
    next(bouton for bouton in at.button if bouton.label == "Comparer avec autre département").click().run()
    assert not at.exception
    assert at.main.selectbox[0].label == "Autre département"
    textes = " ".join(element.value for element in at.markdown)
    assert "périurbain" in textes
    assert "urbain dense" in textes
    assert "PM2.5" in textes
    assert "ne prouvent pas un effet de la pollution" in textes
    gauche = _detail(75)
    droite = _detail(77)
    droite["shap_values"] = {**droite["shap_values"], "pm25_lag0": 0.01}
    commentaire = explicabilite.commentaire_comparaison(75, 77, gauche, droite)
    assert "0.250" in commentaire or "+0.250" in commentaire
    assert "77 Seine-et-Marne" in commentaire


def test_mode_scenario_affiche_les_saisies(monkeypatch):
    at = _page(monkeypatch)
    at.sidebar.checkbox[0].set_value(True).run()
    assert not at.exception
    libelles = [champ.label for champ in at.sidebar.number_input]
    assert libelles == ["PM2.5", "NO2", "O3", "Température", "Humidité"]


def test_donnees_indisponibles(monkeypatch):
    get_artifacts.clear()
    monkeypatch.setattr(depot, "load_artifacts", lambda: object())
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    at.sidebar.radio[0].set_value("Explicabilité SHAP").run()
    assert not at.exception
    assert at.main.title[0].value == "Explicabilité prédictions - SHAP values"
    assert at.error
    assert at.session_state.selected_departement == 75
    assert at.session_state.selected_week == "2025-W01"
