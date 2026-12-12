"""Tests de la page d'évolution temporelle (PULMO-055)."""

from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from streamlit.testing.v1 import AppTest

from src.frontend.pages import evolution
from src.frontend.state import get_artifacts
from src.services import models as depot

RACINE = Path(__file__).resolve().parents[1]
APP = RACINE / "src" / "frontend" / "app.py"
VARIABLES = ["taux_asthme", "pm25", "no2", "o3", "temperature"]


def _point(semaine, pm25=8.0, no2=12.0, o3=50.0, taux=100.0):
    return {
        "semaine": semaine,
        "departement": 75,
        "taux_asthme": taux,
        "pm25": pm25,
        "no2": no2,
        "o3": o3,
        "temperature": 6.0,
    }


def _prevision(departement, semaine, overrides=None):
    assert overrides is None
    return {
        "departement": departement,
        "semaine": semaine,
        "taux_predit": 105.0,
        "intervalle_prediction_90": {"lower": 80.0, "upper": 140.0},
        "scenario": False,
    }


def _lecture(points):
    def get_data(departement, start_week, end_week, variables=None, limit=1000, offset=0):
        assert variables == VARIABLES
        lot = points[offset : offset + limit]
        return {"donnees": lot, "total": len(points), "limit": limit, "offset": offset}

    return get_data


def _table(points):
    evolution.serie_evolution.clear()
    return evolution.serie_evolution(75, points[0]["semaine"], points[-1]["semaine"])


def _textes(fig) -> str:
    return " ".join(annotation.text or "" for annotation in fig.layout.annotations)


def _page(monkeypatch, points, semaines):
    get_artifacts.clear()
    evolution.serie_evolution.clear()
    monkeypatch.setattr(depot, "load_artifacts", lambda: object())
    monkeypatch.setattr(evolution, "semaines_disponibles", lambda: semaines)
    monkeypatch.setattr(evolution, "get_data", _lecture(points))
    monkeypatch.setattr(evolution, "predict", _prevision)
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    at.sidebar.radio[0].set_value("Évolution temporelle").run()
    return at


def test_render_page_est_appelable(monkeypatch):
    points = [_point("2025-W01"), _point("2025-W02", pm25=30.0), _point("2025-W03")]
    noms = []
    original = evolution.st.download_button

    def espion(*args, **kwargs):
        noms.append(kwargs.get("file_name"))
        return original(*args, **kwargs)

    monkeypatch.setattr(evolution.st, "download_button", espion)
    at = _page(monkeypatch, points, ["2025-W01", "2026-W49"])
    assert not at.exception
    assert at.main.title[0].value == "Évolution temporelle taux asthme et pollution"
    assert at.sidebar.selectbox[0].label == "Département"
    assert list(at.sidebar.selectbox[0].options) == [
        evolution.etiquette_departement(code) for code in evolution.DEPARTEMENTS
    ]
    assert [champ.label for champ in at.sidebar.date_input] == ["Début", "Fin"]
    textes = [element.value for element in (*at.main.markdown, *at.main.caption)]
    assert any("intervalle de prédiction à 90 %" in texte for texte in textes)
    assert at.download_button[0].label == "Télécharger données CSV"
    assert noms == ["pulmoai_evolution_75_2025-W01_2026-W49.csv"]


def test_couche_services_simulee(monkeypatch):
    points = [_point("2025-W10")]
    monkeypatch.setattr(evolution, "get_data", _lecture(points))
    monkeypatch.setattr(evolution, "predict", _prevision)
    evolution.serie_evolution.clear()
    table = evolution.serie_evolution(75, "2025-W10", "2025-W10")
    assert list(table["semaine"]) == ["2025-W10"]
    assert table.loc[0, "taux_predit"] == 105.0
    assert table.loc[0, "borne_basse"] == 80.0
    source = Path(evolution.__file__).read_text(encoding="utf-8")
    assert "requests" not in source and "httpx" not in source and "aiohttp" not in source
    assert "@st.cache_data" in source
    assert "Chargement données et prédictions..." in source
    assert "plotly.graph_objects" in source


def test_graphique_principal():
    table = pd.DataFrame(
        [
            {
                "semaine": "2025-W01",
                "taux_asthme": 100.0,
                "taux_predit": 105.0,
                "borne_basse": 80.0,
                "borne_haute": 140.0,
                "pm25": 8.0,
                "no2": 12.0,
                "o3": 50.0,
                "temperature": 6.0,
            }
        ]
    )
    fig = evolution.graphique_taux(table)
    assert isinstance(fig, go.Figure)
    par_nom = {trace.name: trace for trace in fig.data}
    assert par_nom["Observé"].mode == "lines+markers"
    assert par_nom["Prédit XGBoost"].name == "Prédit XGBoost"
    assert par_nom["Quantile 5 %"].showlegend is False
    assert par_nom["Quantile 5 %"].line.color == "lightblue"
    assert par_nom["IP 90 %"].fill == "tonexty"
    assert par_nom["IP 90 %"].fillcolor == "rgba(0,100,200,0.2)"
    assert fig.layout.title.text == "Taux d'asthme observé et prédit"
    assert fig.layout.xaxis.title.text == "Semaine"
    assert fig.layout.yaxis.title.text == "Taux pour 100 000 passages"


def test_zone_entrainement(monkeypatch):
    monkeypatch.setattr(evolution, "get_data", _lecture([
        _point("2024-W51"),
        _point("2024-W52"),
        _point("2025-W01"),
    ]))
    monkeypatch.setattr(evolution, "predict", _prevision)
    fig = evolution.graphique_taux(_table([
        _point("2024-W51"),
        _point("2024-W52"),
        _point("2025-W01"),
    ]))
    assert evolution.TEXTE_ENTRAINEMENT in _textes(fig)
    assert fig.layout.shapes

    monkeypatch.setattr(evolution, "get_data", _lecture([_point("2025-W01"), _point("2025-W02")]))
    fig_test = evolution.graphique_taux(_table([_point("2025-W01"), _point("2025-W02")]))
    assert evolution.TEXTE_ENTRAINEMENT not in _textes(fig_test)
    assert not list(fig_test.layout.shapes)


def test_annotations_confinement_et_pics(monkeypatch):
    confinement = [
        _point("2021-W10", pm25=8.0),
        _point("2021-W11", pm25=8.0),
        _point("2021-W12", pm25=8.0),
    ]
    monkeypatch.setattr(evolution, "get_data", _lecture(confinement))
    monkeypatch.setattr(evolution, "predict", _prevision)
    fig = evolution.graphique_pollution(_table(confinement))
    assert "Confinement régional de mars 2021" in _textes(fig)
    assert fig.layout.xaxis.matches == fig.layout.xaxis2.matches == "x3"

    pic = [_point("2025-W01", pm25=8.0), _point("2025-W02", pm25=30.0), _point("2025-W03", pm25=9.0)]
    monkeypatch.setattr(evolution, "get_data", _lecture(pic))
    fig_pic = evolution.graphique_pollution(_table(pic))
    assert "Pic de PM2.5" in _textes(fig_pic)
    assert "Confinement régional de mars 2021" not in _textes(fig_pic)


def test_export_csv(monkeypatch):
    points = [_point("2025-W01"), _point("2025-W02")]
    monkeypatch.setattr(evolution, "get_data", _lecture(points))
    monkeypatch.setattr(evolution, "predict", _prevision)
    table = _table(points)
    texte = evolution.contenu_csv(table).decode("utf-8")
    assert "semaine" in texte and "taux_asthme" in texte and "taux_predit" in texte
    assert "2025-W01" in texte and "pm25" in texte
    assert evolution.nom_csv(75, "2025-W01", "2025-W02") == "pulmoai_evolution_75_2025-W01_2025-W02.csv"


def test_semaine_iso_et_etiquette():
    assert evolution.semaine_iso(date(2025, 1, 1)) == "2025-W01"
    assert evolution.etiquette_departement(77) == "77 Seine-et-Marne"
    assert evolution.semaines_pics(["2025-W01", "2025-W02"], [10.0, 50.0], 40.0) == ["2025-W02"]


def test_donnees_indisponibles(monkeypatch):
    get_artifacts.clear()
    monkeypatch.setattr(depot, "load_artifacts", lambda: object())
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    at.sidebar.radio[0].set_value("Évolution temporelle").run()
    assert not at.exception
    assert at.main.title[0].value == "Évolution temporelle taux asthme et pollution"
    assert at.error
    assert at.session_state.selected_departement == 75
