"""Carte du taux d'asthme prédit par département d'Île-de-France (PULMO-054)."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import folium
import geopandas as gpd
import numpy as np
import streamlit as st
from branca.colormap import LinearColormap
from branca.element import Template
from matplotlib import colormaps
from matplotlib.colors import to_hex
from matplotlib.figure import Figure
from streamlit_folium import st_folium

from src.frontend.lecture import (
    NOMS,
    code_depuis_clic,
    niveau,
    nom_departement,
    phrase_lieu,
    phrase_sommet,
)
from src.services import DonneesIndisponibles
from src.services import models as depot
from src.services.data import get_data
from src.services.prediction import predict

RACINE = Path(__file__).resolve().parents[3]
GEOJSON = RACINE / "artifacts" / "idf_departements.geojson"
DEPARTEMENTS = (75, 77, 78, 91, 92, 93, 94, 95)
CENTRE = [48.85, 2.35]
ZOOM = 9
LEGENDE = "Taux asthme urgences pour 100 000 passages"
# Le modèle branca pose le libellé sur la barre (y=21, hauteur 40). On le
# descend sous l'échelle, dans un panneau blanc, pour que le texte ait un champ libre.
_MODELE_LEGENDE = Template(
    """
{% macro script(this, kwargs) %}
    var {{this.get_name()}} = {};
    {{this.get_name()}}.color = d3.scale.threshold()
              .domain({{this.color_domain}})
              .range({{this.color_range}});
    {{this.get_name()}}.x = d3.scale.linear()
              .domain([{{ this.color_domain[0] }}, {{ this.color_domain[-1] }}])
              .range([0, {{ this.width }} - 50]);
    {{this.get_name()}}.legend = L.control({position: 'topright'});
    {{this.get_name()}}.legend.onAdd = function (map) {
        var div = L.DomUtil.create('div', 'legend');
        div.style.background = '#ffffff';
        div.style.padding = '8px 12px 10px';
        div.style.borderRadius = '8px';
        div.style.boxShadow = '0 1px 4px rgba(0,0,0,0.18)';
        return div;
    };
    {{this.get_name()}}.legend.addTo({{this._parent.get_name()}});
    {{this.get_name()}}.xAxis = d3.svg.axis()
        .scale({{this.get_name()}}.x)
        .orient("top")
        .tickSize(1)
        .tickValues({{ this.tick_labels }});
    {{this.get_name()}}.svg = d3.select(".legend.leaflet-control").append("svg")
        .attr("id", 'legend')
        .attr("width", {{ this.width }})
        .attr("height", {{ this.height }});
    {{this.get_name()}}.g = {{this.get_name()}}.svg.append("g")
        .attr("class", "key")
        .attr("fill", {{ this.text_color | tojson }})
        .attr("transform", "translate(25,22)");
    {{this.get_name()}}.g.selectAll("rect")
        .data({{this.get_name()}}.color.range().map(function(d, i) {
          return {
            x0: i ? {{this.get_name()}}.x({{this.get_name()}}.color.domain()[i - 1]) : {{this.get_name()}}.x.range()[0],
            x1: i < {{this.get_name()}}.color.domain().length ? {{this.get_name()}}.x({{this.get_name()}}.color.domain()[i]) : {{this.get_name()}}.x.range()[1],
            z: d
          };
        }))
      .enter().append("rect")
        .attr("height", 12)
        .attr("x", function(d) { return d.x0; })
        .attr("width", function(d) { return d.x1 - d.x0; })
        .style("fill", function(d) { return d.z; });
    {{this.get_name()}}.g.call({{this.get_name()}}.xAxis).append("text")
        .attr("class", "caption")
        .attr("y", 32)
        .attr("fill", {{ this.text_color | tojson }})
        .style("font-size", "13px")
        .style("font-family", "Arial, sans-serif")
        .text({{ this.caption|tojson }});
{% endmacro %}
"""
)
POLLUTION = {"PM2.5": "pm25", "NO2": "no2", "O3": "o3"}
CURSEURS = (
    ("pm25", "PM2.5", 0.0, 80.0),
    ("no2", "NO2", 0.0, 100.0),
    ("o3", "O3", 0.0, 180.0),
    ("temperature", "Température", -10.0, 40.0),
    ("humidity", "Humidité", 0.0, 100.0),
)
REQUETE_SEMAINES = """
SELECT semaine_iso
FROM features
WHERE semaine_iso IS NOT NULL
GROUP BY semaine_iso
ORDER BY min(semaine)
"""
REQUETE_MEDIANES = """
SELECT
    median(pm25_mean),
    median(no2_mean),
    median(o3_mean),
    median(temperature_mean),
    median(humidity_mean)
FROM features
"""


def _connexion():
    try:
        return depot.load_artifacts().connexion
    except AttributeError as exc:
        raise DonneesIndisponibles("base indisponible") from exc


def semaines_disponibles() -> list[str]:
    """Semaines ISO présentes dans la base, de la plus ancienne à la plus récente."""
    try:
        lignes = _connexion().execute(REQUETE_SEMAINES).fetchall()
    except DonneesIndisponibles:
        raise
    except duckdb.Error as exc:
        raise DonneesIndisponibles(f"semaines indisponibles : {exc}") from exc
    semaines = [str(ligne[0]) for ligne in lignes if ligne[0]]
    if not semaines:
        raise DonneesIndisponibles("aucune semaine dans la base")
    return semaines


def medianes_historiques() -> dict[str, float]:
    """Médianes de pollution et de météo, valeurs de départ des curseurs de scénario."""
    try:
        ligne = _connexion().execute(REQUETE_MEDIANES).fetchone()
    except DonneesIndisponibles:
        raise
    except duckdb.Error as exc:
        raise DonneesIndisponibles(f"médianes indisponibles : {exc}") from exc
    if ligne is None:
        raise DonneesIndisponibles("médianes indisponibles")
    cles = ("pm25", "no2", "o3", "temperature", "humidity")
    return {cle: float(valeur) if valeur is not None else 0.0 for cle, valeur in zip(cles, ligne, strict=True)}


@st.cache_data(show_spinner=False)
def predictions_semaine(semaine: str, overrides: dict | None) -> list[dict]:
    """Huit prédictions pour la semaine, avec ou sans scénario commun."""
    scenario = None if not overrides else {cle: float(valeur) for cle, valeur in overrides.items()}
    return [predict(departement, semaine, scenario) for departement in DEPARTEMENTS]


def plafond_couleur(taux: list[float]) -> float:
    """Borne haute de la palette : 95e percentile, au moins un peu au-dessus de zéro."""
    if not taux:
        return 1.0
    p95 = float(np.percentile(np.asarray(taux, dtype=float), 95))
    return p95 if p95 > 0 else max(max(taux), 1.0)


def _couleurs() -> list[str]:
    return [_hex(i / 10, 1.0) for i in range(11)]


def _hex(valeur: float, plafond: float) -> str:
    ratio = 0.0 if plafond <= 0 else min(max(valeur / plafond, 0.0), 1.0)
    return to_hex(colormaps["RdYlGn_r"](ratio))


def charger_geojson() -> dict:
    if not GEOJSON.is_file():
        raise DonneesIndisponibles(f"contour absent : {GEOJSON.name}")
    return json.loads(GEOJSON.read_text(encoding="utf-8"))


def _texte(nombre: float) -> str:
    return f"{nombre:.1f}"


def assembler(predictions: list[dict], contours: dict, polluant: str, valeurs: dict[str, float]) -> dict:
    """Ajoute à chaque département le taux, l'intervalle et le polluant suivi."""
    par_code = {f"{int(ligne['departement']):02d}": ligne for ligne in predictions}
    features = []
    for feature in contours["features"]:
        code = str(feature["properties"]["code"]).zfill(2)
        ligne = par_code[code]
        intervalle = ligne["intervalle_prediction_90"]
        proprietes = dict(feature["properties"])
        proprietes["taux_predit"] = float(ligne["taux_predit"])
        proprietes["infobulle_taux"] = f"{_texte(proprietes['taux_predit'])} pour 100 000 passages"
        proprietes["infobulle_intervalle"] = (
            f"borne basse {_texte(float(intervalle['lower']))}, "
            f"borne haute {_texte(float(intervalle['upper']))}"
        )
        mesure = valeurs.get(code)
        texte = "—" if mesure is None else _texte(float(mesure))
        proprietes["infobulle_polluant"] = f"{polluant} : {texte}"
        features.append({**feature, "properties": proprietes})
    return {"type": "FeatureCollection", "features": features}


def style_departement(feature: dict, plafond: float, actif: str | None) -> dict:
    """Contour bleu plus épais pour le département dans lequel on est entré."""
    code = str(feature["properties"]["code"]).zfill(2)
    choisi = actif is not None and code == actif
    return {
        "fillColor": _hex(float(feature["properties"]["taux_predit"]), plafond),
        "color": "#0066CC" if choisi else "#1f1f1f",
        "weight": 4 if choisi else 1,
        "fillOpacity": 0.9 if choisi else 0.75,
    }


def construire_carte(collection: dict, plafond: float, departement_actif: int | None = None) -> folium.Map:
    """Carte Folium centrée sur l'Île-de-France, du vert (bas) au rouge (haut)."""
    actif = None if departement_actif is None else f"{int(departement_actif):02d}"
    carte = folium.Map(location=CENTRE, zoom_start=ZOOM, tiles="OpenStreetMap")
    folium.GeoJson(
        collection,
        style_function=lambda feature: style_departement(feature, plafond, actif),
        tooltip=folium.GeoJsonTooltip(
            fields=["nom", "infobulle_taux", "infobulle_intervalle", "infobulle_polluant"],
            aliases=["Département", "Taux prédit", "Intervalle à 90 %", "Polluant focus"],
        ),
    ).add_to(carte)
    legende = LinearColormap(_couleurs(), vmin=0, vmax=plafond, caption=LEGENDE)
    legende.width = 460
    legende.height = 68
    legende._template = _MODELE_LEGENDE
    legende.add_to(carte)
    return carte


def exporter_png(collection: dict, plafond: float) -> bytes:
    """Image statique de la même palette, pour le téléchargement."""
    import io

    cadre = gpd.GeoDataFrame.from_features(collection["features"], crs="EPSG:4326")
    figure = Figure(figsize=(8, 8))
    axe = figure.add_subplot(1, 1, 1)
    cadre.plot(
        column="taux_predit",
        cmap="RdYlGn_r",
        vmin=0,
        vmax=plafond,
        legend=True,
        legend_kwds={"label": LEGENDE, "orientation": "horizontal"},
        ax=axe,
        edgecolor="#1f1f1f",
    )
    axe.set_axis_off()
    figure.tight_layout()
    tampon = io.BytesIO()
    figure.savefig(tampon, format="png", dpi=120)
    return tampon.getvalue()


def nom_png(semaine: str) -> str:
    return f"pulmoai_carte_{semaine}.png"


def relever_polluant(semaine: str, polluant: str, overrides: dict | None) -> dict[str, float]:
    cle = POLLUTION[polluant]
    if overrides is not None:
        return {f"{departement:02d}": float(overrides[cle]) for departement in DEPARTEMENTS}
    try:
        lecture = get_data(None, semaine, semaine, [cle], limit=8)
    except (DonneesIndisponibles, AttributeError, TypeError, duckdb.Error):
        return {}
    return {
        f"{int(point['departement']):02d}": float(point[cle])
        for point in lecture["donnees"]
        if point.get(cle) is not None
    }


def _sur_clic_carte() -> None:
    """Applique le département cliqué avant le prochain affichage des pastilles."""
    code = code_depuis_clic(st.session_state.get("carte_risque"))
    if code is not None:
        st.session_state.selected_departement = code


def _entrer_departement() -> int:
    if st.session_state.get("selected_departement") not in NOMS:
        st.session_state.selected_departement = 75
    return int(
        st.pills(
            "Entrer dans un département",
            options=list(DEPARTEMENTS),
            format_func=nom_departement,
            key="selected_departement",
            required=True,
            width="stretch",
        )
    )


def _scene(lignes: list[dict], departement: int, semaine: str, plafond: float) -> None:
    ligne = next(item for item in lignes if int(item["departement"]) == int(departement))
    taux = float(ligne["taux_predit"])
    bas = float(ligne["intervalle_prediction_90"]["lower"])
    haut = float(ligne["intervalle_prediction_90"]["upper"])
    sommet = max(lignes, key=lambda item: float(item["taux_predit"]))
    with st.container(border=True):
        st.html('<span class="pulmo-souffle" aria-hidden="true"></span>')
        st.subheader(f"{nom_departement(departement)}, semaine {semaine}")
        st.markdown(
            phrase_lieu(_texte(taux), _texte(bas), _texte(haut), niveau(taux, plafond))
        )
        st.caption(
            phrase_sommet(
                nom_departement(int(sommet["departement"])),
                _texte(float(sommet["taux_predit"])),
                int(sommet["departement"]) == int(departement),
            )
        )


def _choisir_semaine(semaines: list[str]) -> str:
    if st.session_state.get("semaine_carte") not in semaines:
        st.session_state.semaine_carte = semaines[-1]
    return st.sidebar.selectbox("Semaine", semaines, key="semaine_carte")


def _curseurs(medianes: dict[str, float]) -> dict[str, float]:
    valeurs = {}
    for cle, libelle, plancher, plafond in CURSEURS:
        depart = round(float(medianes.get(cle, 0.0)), 1)
        bas = min(plancher, depart)
        haut = max(plafond, depart)
        st.session_state.setdefault(f"scenario_{cle}", depart)
        valeurs[cle] = st.sidebar.slider(libelle, min_value=bas, max_value=haut, step=0.1, key=f"scenario_{cle}")
    return valeurs


def render_page() -> None:
    st.title("Carte risque respiratoire Île-de-France")
    try:
        semaines = semaines_disponibles()
        medianes = medianes_historiques()
        contours = charger_geojson()
    except DonneesIndisponibles as exc:
        st.error(f"Carte indisponible : {exc}")
        return
    semaine = _choisir_semaine(semaines)
    st.session_state.selected_week = semaine
    polluant = st.sidebar.radio("Polluant focus", list(POLLUTION))
    scenario = st.sidebar.checkbox("Mode scénario", key="mode_scenario")
    overrides = _curseurs(medianes) if scenario else None
    if overrides is not None:
        st.warning(
            "Cette carte montre un scénario : les mêmes valeurs de pollution et de météo "
            "sont appliquées à tous les départements, et non les conditions observées.",
            title="Scénario",
        )
    with st.spinner("Calcul des prédictions..."):
        lignes = predictions_semaine(semaine, overrides)
    plafond = plafond_couleur([float(ligne["taux_predit"]) for ligne in lignes])
    departement = _entrer_departement()
    _scene(lignes, departement, semaine, plafond)
    collection = assembler(lignes, contours, polluant, relever_polluant(semaine, polluant, overrides))
    st.caption("Le vert indique les taux prédits les plus bas, le rouge les plus élevés.")
    st_folium(
        construire_carte(collection, plafond, departement),
        key="carte_risque",
        height=560,
        use_container_width=True,
        returned_objects=["last_object_clicked", "last_object_clicked_tooltip"],
        return_on_hover=False,
        on_change=_sur_clic_carte,
    )
    st.download_button(
        "Télécharger carte PNG",
        data=exporter_png(collection, plafond),
        file_name=nom_png(semaine),
        mime="image/png",
    )
