"""Tests de la carte interactive (PULMO-054)."""

import io
import re
from pathlib import Path

from PIL import Image
from streamlit.testing.v1 import AppTest

from src.frontend.pages import carte
from src.services import DonneesIndisponibles

RACINE = Path(__file__).resolve().parents[1]
SEMAINES = ["2025-W01", "2026-W49"]
MEDIANES = {"pm25": 10.0, "no2": 20.0, "o3": 40.0, "temperature": 12.0, "humidity": 70.0}
NOMS = {
    "75": "Paris",
    "77": "Seine-et-Marne",
    "78": "Yvelines",
    "91": "Essonne",
    "92": "Hauts-de-Seine",
    "93": "Seine-Saint-Denis",
    "94": "Val-de-Marne",
    "95": "Val-d'Oise",
}


class _Reponse:
    def __init__(self, lignes):
        self._lignes = lignes

    def fetchall(self):
        return self._lignes

    def fetchone(self):
        return self._lignes[0]


class _Connexion:
    def execute(self, requete):
        if "semaine_iso" in requete:
            return _Reponse([(semaine,) for semaine in SEMAINES])
        return _Reponse([(10.0, 20.0, 40.0, 12.0, 70.0)])


def _prediction(departement, bas=10.0, haut=40.0, taux=12.0):
    return {
        "departement": int(departement),
        "semaine": "2026-W49",
        "taux_predit": taux + int(departement) / 100,
        "intervalle_prediction_90": {"lower": bas, "upper": haut},
        "scenario": False,
    }


def _enregistrer(monkeypatch, appels):
    def faux_predict(departement, semaine, overrides=None):
        appels.append((int(departement), semaine, None if overrides is None else dict(overrides)))
        return _prediction(departement)

    monkeypatch.setattr(carte, "predict", faux_predict)
    monkeypatch.setattr(carte.depot, "load_artifacts", lambda: type("Art", (), {"connexion": _Connexion()})())
    carte.predictions_semaine.clear()


def _page(monkeypatch, appels):
    _enregistrer(monkeypatch, appels)

    def script():
        from src.frontend.pages.carte import render_page

        render_page()

    return AppTest.from_function(script, default_timeout=30).run()


def test_render_page_est_appelable(monkeypatch):
    at = _page(monkeypatch, [])
    assert not at.exception
    assert callable(carte.render_page)
    assert at.title[0].value == "Carte risque respiratoire Île-de-France"
    assert at.sidebar.selectbox[0].value == "2026-W49"
    radio = next(element for element in at.sidebar.radio if element.label == "Polluant focus")
    assert radio.options == ["PM2.5", "NO2", "O3"]
    assert at.session_state.selected_week == "2026-W49"
    assert at.session_state.selected_departement == 75
    textes = " ".join(element.value for element in list(at.markdown) + list(at.subheader))
    assert "Le modèle estime" in textes
    assert "Paris" in textes


def test_services_simules_et_cache(monkeypatch):
    appels = []
    _enregistrer(monkeypatch, appels)
    premiere = carte.predictions_semaine("2026-W49", None)
    seconde = carte.predictions_semaine("2026-W49", None)
    assert [departement for departement, _, _ in appels] == list(carte.DEPARTEMENTS)
    assert {overrides for _, _, overrides in appels} == {None}
    assert premiere == seconde
    assert len(appels) == 8
    source = Path(carte.__file__).read_text(encoding="utf-8")
    assert "@st.cache_data" in source
    assert re.search(r"requests\.|aiohttp|httpx", source) is None
    assert carte.semaines_disponibles() == SEMAINES
    assert carte.medianes_historiques()["pm25"] == 10.0


def test_lecture_et_departement_suivi():
    from src.frontend.lecture import code_depuis_clic, niveau, phrase_lieu

    assert niveau(10, 100) == "plutôt calme"
    assert niveau(50, 100) == "intermédiaire"
    assert niveau(90, 100) == "chargé"
    assert code_depuis_clic({"last_object_clicked_tooltip": "Vous regardez Val-d'Oise"}) == 95
    assert code_depuis_clic({"last_object_clicked": {"properties": {"code": "92"}}}) == 92
    assert "plutôt calme" in phrase_lieu("12.0", "10.0", "40.0", "plutôt calme")
    style = carte.style_departement({"properties": {"code": "75", "taux_predit": 10}}, 20, "75")
    assert style["weight"] == 4
    assert style["color"] == "#0066CC"
    autre = carte.style_departement({"properties": {"code": "77", "taux_predit": 10}}, 20, "75")
    assert autre["weight"] == 1


def test_carte_generee():
    contours = carte.charger_geojson()
    assert (RACINE / "artifacts" / "idf_departements.geojson").is_file()
    predictions = [_prediction(departement) for departement in carte.DEPARTEMENTS]
    plafond = carte.plafond_couleur([ligne["taux_predit"] for ligne in predictions])
    collection = carte.assembler(predictions, contours, "PM2.5", {})
    folium_carte = carte.construire_carte(collection, plafond)
    assert folium_carte.location == [48.85, 2.35]
    assert folium_carte.options["zoom"] == 9
    html = folium_carte.get_root().render()
    source = Path(carte.__file__).read_text(encoding="utf-8")
    assert "RdYlGn_r" in source
    assert "folium.Map" in source
    assert carte.LEGENDE in html
    assert "#ffffff" in html
    assert '.attr("y", 32)' in html


def test_infobulles_huit_departements():
    contours = carte.charger_geojson()
    predictions = [_prediction(departement, bas=10.0, haut=40.0, taux=12.0) for departement in carte.DEPARTEMENTS]
    collection = carte.assembler(predictions, contours, "NO2", {"75": 18.0})
    html = carte.construire_carte(collection, 20.0).get_root().render()
    for nom in NOMS.values():
        assert nom in html or nom.replace("'", "\\u0027") in html
    assert "pour 100 000 passages" in html
    assert "borne basse 10.0" in html
    assert "borne haute 40.0" in html
    assert "NO2 : 18.0" in html
    assert "NO2 : —" in html or "NO2 : \\u2014" in html


def test_mode_scenario_transmet_les_valeurs(monkeypatch):
    appels = []
    at = _page(monkeypatch, appels)
    at.sidebar.checkbox[0].set_value(True).run()
    assert not at.exception
    assert at.warning[0].title == "Scénario"
    assert "scénario" in at.warning[0].value
    assert "conditions observées" in at.warning[0].value
    scenario = {cle: MEDIANES[cle] for cle, *_ in carte.CURSEURS}
    transmis = [overrides for _, _, overrides in appels if overrides is not None]
    assert transmis
    assert transmis[-1] == scenario
    assert {departement for departement, _, overrides in appels if overrides is not None} == set(carte.DEPARTEMENTS)


def test_export_png(monkeypatch):
    noms = []
    original = carte.st.download_button

    def espion(*args, **kwargs):
        noms.append(kwargs.get("file_name"))
        return original(*args, **kwargs)

    monkeypatch.setattr(carte.st, "download_button", espion)
    at = _page(monkeypatch, [])
    assert not at.exception
    bouton = at.download_button[0]
    assert bouton.label == "Télécharger carte PNG"
    assert noms == ["pulmoai_carte_2026-W49.png"]
    predictions = [_prediction(departement) for departement in carte.DEPARTEMENTS]
    collection = carte.assembler(predictions, carte.charger_geojson(), "O3", {})
    png = carte.exporter_png(collection, carte.plafond_couleur([ligne["taux_predit"] for ligne in predictions]))
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    with Image.open(io.BytesIO(png)) as image:
        image.verify()
        assert image.format == "PNG"


def test_donnees_indisponibles(monkeypatch):
    def echec():
        raise DonneesIndisponibles("base absente")

    monkeypatch.setattr(carte, "semaines_disponibles", echec)

    def script():
        from src.frontend.pages.carte import render_page

        render_page()

    at = AppTest.from_function(script).run()
    assert not at.exception
    assert at.error
    assert "base absente" in at.error[0].value
