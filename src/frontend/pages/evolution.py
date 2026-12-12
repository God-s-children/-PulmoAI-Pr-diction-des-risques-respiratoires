"""Évolution temporelle des taux observés et prédits (PULMO-055)."""

from __future__ import annotations

from datetime import date

import duckdb
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.frontend.lecture import nom_departement
from src.services import DonneesIndisponibles, ParametreInvalide
from src.services import models as depot
from src.services.data import get_data
from src.services.features import lundi_semaine
from src.services.prediction import predict

DEPARTEMENTS = (75, 77, 78, 91, 92, 93, 94, 95)
DEBUT_TEST = date(2025, 1, 1)
FIN_ENTRAINEMENT = "2024-W52"
VARIABLES = ["taux_asthme", "pm25", "no2", "o3", "temperature"]
COLONNES = [
    "semaine",
    "taux_asthme",
    "taux_predit",
    "borne_basse",
    "borne_haute",
    "pm25",
    "no2",
    "o3",
    "temperature",
]
# Repères d'un pic hebdomadaire, en µg/m³ : au-dessus, une ligne marque le début du pic.
SEUILS_PIC = {"pm25": 25.0, "no2": 40.0, "o3": 120.0}
POLLUANTS = (("pm25", "PM2.5"), ("no2", "NO2"), ("o3", "O3"))
EVENEMENTS = (("2021-W11", "Confinement régional de mars 2021"),)
TEXTE_ENTRAINEMENT = "Période d'entraînement : prédictions dans l'échantillon"
REQUETE_SEMAINES = """
SELECT semaine_iso
FROM features
WHERE semaine_iso IS NOT NULL
GROUP BY semaine_iso
ORDER BY min(semaine)
"""


def semaine_iso(jour: date) -> str:
    """Date civile vers semaine ISO AAAA-Www."""
    annee, numero, _ = jour.isocalendar()
    return f"{annee}-W{numero:02d}"


def etiquette_departement(departement: int) -> str:
    return f"{departement} {nom_departement(departement)}"


def nom_csv(departement: int, debut: str, fin: str) -> str:
    return f"pulmoai_evolution_{departement}_{debut}_{fin}.csv"


def contenu_csv(table: pd.DataFrame) -> bytes:
    return table.to_csv(index=False).encode("utf-8")


def _connexion():
    try:
        return depot.load_artifacts().connexion
    except AttributeError as exc:
        raise DonneesIndisponibles("base indisponible") from exc


def semaines_disponibles() -> list[str]:
    """Semaines ISO de la base, de la plus ancienne à la plus récente."""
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


def _nombre(valeur) -> float | None:
    if valeur is None:
        return None
    try:
        if pd.isna(valeur):
            return None
    except TypeError:
        pass
    return float(valeur)


def semaines_pics(semaines: list[str], valeurs, seuil: float) -> list[str]:
    """Début de chaque épisode au-dessus du seuil, pour ne pas barrer toute la série."""
    pics = []
    for indice, semaine in enumerate(semaines):
        valeur = _nombre(valeurs[indice])
        if valeur is None or valeur <= seuil:
            continue
        precedent = _nombre(valeurs[indice - 1]) if indice else None
        if precedent is not None and precedent >= valeur:
            continue
        pics.append(semaine)
    return pics


def _lire_points(departement: int, debut: str, fin: str) -> list[dict]:
    points = []
    offset = 0
    total = 1
    while offset < total:
        page = get_data(
            departement,
            debut,
            fin,
            variables=VARIABLES,
            limit=1000,
            offset=offset,
        )
        lot = page["donnees"]
        if not lot:
            break
        points.extend(lot)
        total = int(page["total"])
        offset += len(lot)
    return points


@st.cache_data(show_spinner=False)
def serie_evolution(departement: int, debut: str, fin: str) -> pd.DataFrame:
    """Historique et prédiction sans scénario, une ligne par semaine."""
    lignes = []
    for point in _lire_points(departement, debut, fin):
        prevision = predict(int(point["departement"]), point["semaine"])
        intervalle = prevision["intervalle_prediction_90"]
        lignes.append(
            {
                "semaine": point["semaine"],
                "taux_asthme": point["taux_asthme"],
                "taux_predit": prevision["taux_predit"],
                "borne_basse": intervalle["lower"],
                "borne_haute": intervalle["upper"],
                "pm25": point["pm25"],
                "no2": point["no2"],
                "o3": point["o3"],
                "temperature": point["temperature"],
            }
        )
    if not lignes:
        return pd.DataFrame(columns=COLONNES)
    return pd.DataFrame(lignes, columns=COLONNES)


def _griser_entrainement(fig: go.Figure, semaines: list[str]) -> None:
    presentes = [semaine for semaine in semaines if semaine <= FIN_ENTRAINEMENT]
    if not presentes:
        return
    fig.add_vrect(
        x0=presentes[0],
        x1=presentes[-1],
        fillcolor="rgba(80,80,80,0.2)",
        line_width=0,
        annotation_text=TEXTE_ENTRAINEMENT,
        annotation_position="top left",
    )


def graphique_taux(table: pd.DataFrame) -> go.Figure:
    """Observé, prédit et intervalle de prédiction à 90 %."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=table["semaine"],
            y=table["borne_basse"],
            mode="lines",
            line={"color": "lightblue", "width": 1},
            name="Quantile 5 %",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=table["semaine"],
            y=table["borne_haute"],
            mode="lines",
            line={"width": 0},
            fill="tonexty",
            fillcolor="rgba(0,100,200,0.2)",
            name="IP 90 %",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=table["semaine"],
            y=table["taux_asthme"],
            mode="lines+markers",
            name="Observé",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=table["semaine"],
            y=table["taux_predit"],
            mode="lines",
            name="Prédit XGBoost",
        )
    )
    fig.update_layout(
        title="Taux d'asthme observé et prédit",
        xaxis_title="Semaine",
        yaxis_title="Taux pour 100 000 passages",
    )
    _griser_entrainement(fig, table["semaine"].tolist())
    return fig


def graphique_pollution(table: pd.DataFrame) -> go.Figure:
    """PM2.5, NO2 et O3, avec le même axe de semaines."""
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.08)
    semaines = table["semaine"].tolist()
    for indice, (colonne, nom) in enumerate(POLLUANTS, start=1):
        fig.add_trace(
            go.Scatter(x=semaines, y=table[colonne], mode="lines", name=nom),
            row=indice,
            col=1,
        )
        fig.update_yaxes(title_text=f"{nom} (µg/m³)", row=indice, col=1)
        for semaine in semaines_pics(semaines, table[colonne].tolist(), SEUILS_PIC[colonne]):
            fig.add_vline(
                x=semaine,
                line_dash="dash",
                annotation_text=f"Pic de {nom}",
                row=indice,
                col=1,
            )
    fig.update_xaxes(title_text="Semaine", row=3, col=1)
    affichees = set(semaines)
    for semaine, texte in EVENEMENTS:
        if semaine not in affichees:
            continue
        fig.add_vline(x=semaine, line_dash="dash", annotation_text=texte)
    fig.update_layout(title="Pollution hebdomadaire", height=680, showlegend=False)
    return fig


def _choisir_departement() -> int:
    if st.session_state.get("selected_departement") not in DEPARTEMENTS:
        st.session_state.selected_departement = 75
    return st.sidebar.selectbox(
        "Département",
        DEPARTEMENTS,
        format_func=etiquette_departement,
        key="selected_departement",
        width="stretch",
    )


def _choisir_periode(semaines: list[str]) -> tuple[date, date]:
    premiere = lundi_semaine(semaines[0])
    derniere = lundi_semaine(semaines[-1])
    debut = DEBUT_TEST
    if debut < premiere or debut > derniere:
        debut = premiere
    jour_debut = st.sidebar.date_input(
        "Début",
        value=debut,
        min_value=premiere,
        max_value=derniere,
        key="debut_evolution",
        width="stretch",
    )
    jour_fin = st.sidebar.date_input(
        "Fin",
        value=derniere,
        min_value=premiere,
        max_value=derniere,
        key="fin_evolution",
        width="stretch",
    )
    return jour_debut, jour_fin


def render_page() -> None:
    st.title("Évolution temporelle taux asthme et pollution")
    try:
        semaines = semaines_disponibles()
    except DonneesIndisponibles as exc:
        st.error(str(exc))
        return
    departement = _choisir_departement()
    jour_debut, jour_fin = _choisir_periode(semaines)
    debut, fin = semaine_iso(jour_debut), semaine_iso(jour_fin)
    if debut > fin:
        st.error("Le début de la période est après la fin.")
        return
    try:
        with st.spinner("Chargement données et prédictions..."):
            table = serie_evolution(int(departement), debut, fin)
    except (DonneesIndisponibles, ParametreInvalide) as exc:
        st.error(str(exc))
        return
    if table.empty:
        st.warning("Aucune semaine sur cette période.")
        return
    st.caption(
        "Le trait observé et le trait prédit se comparent sur les mêmes semaines. "
        "La bande est l'intervalle de prédiction à 90 %."
    )
    st.plotly_chart(
        graphique_taux(table),
        width="stretch",
        alt="Taux d'asthme observé et prédit, avec l'intervalle à 90 %",
    )
    st.plotly_chart(
        graphique_pollution(table),
        width="stretch",
        alt="PM2.5, NO2 et O3 sur les semaines affichées",
    )
    st.download_button(
        "Télécharger données CSV",
        data=contenu_csv(table),
        file_name=nom_csv(int(departement), debut, fin),
        mime="text/csv",
        width="stretch",
    )
