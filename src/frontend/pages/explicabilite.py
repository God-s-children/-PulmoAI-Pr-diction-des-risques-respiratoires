"""Explicabilité SHAP d'une prédiction départementale (PULMO-056)."""

from __future__ import annotations

import duckdb
import plotly.graph_objects as go
import streamlit as st

from src.frontend.lecture import nom_departement
from src.frontend.pages.evolution import etiquette_departement, semaines_disponibles
from src.services import DonneesIndisponibles, ParametreInvalide
from src.services import models as depot
from src.services.data import get_data
from src.services.explain import explain

DEPARTEMENTS = (75, 77, 78, 91, 92, 93, 94, 95)
CHAMPS = (
    ("pm25", "PM2.5", 0.0, None),
    ("no2", "NO2", 0.0, None),
    ("o3", "O3", 0.0, None),
    ("temperature", "Température", None, None),
    ("humidity", "Humidité", 0.0, 100.0),
)
EXPOSITIONS = {
    "pm25": ("PM2.5", "µg/m³"),
    "no2": ("NO2", "µg/m³"),
    "o3": ("O3", "µg/m³"),
    "temperature": ("la température", "°C"),
    "humidity": ("l'humidité", "%"),
    "ira": ("les infections respiratoires aiguës", "cas pour 100 000"),
    "pollen": ("le pollen", "grains/m³"),
    "taux_asthme": ("le taux d'asthme des semaines passées", "pour 100 000"),
}
POLLUANTS = (("pm25_lag0", "PM2.5"), ("no2_lag0", "NO2"), ("o3_lag0", "O3"))
CARACTERE = {
    75: "un territoire urbain dense",
    92: "un territoire urbain dense",
    93: "un territoire urbain dense",
    94: "un territoire urbain dense",
    77: "un territoire périurbain",
    78: "un territoire périurbain",
    91: "un territoire périurbain",
    95: "un territoire périurbain",
}
ROUGE = "#E74C3C"
BLEU = "#1f77b4"
NOTE_ECHELLE = "Les valeurs sont sur l'échelle log(taux + 1)."
RAPPEL = "Cette contribution décrit le modèle et ne prouve pas un effet de la pollution."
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


def medianes_exposition() -> dict[str, float]:
    """Médianes régionales, pour dire si une valeur est haute ou basse."""
    try:
        ligne = _connexion().execute(REQUETE_MEDIANES).fetchone()
    except DonneesIndisponibles:
        raise
    except duckdb.Error as exc:
        raise DonneesIndisponibles(f"médianes indisponibles : {exc}") from exc
    if ligne is None or ligne[0] is None:
        raise DonneesIndisponibles("médianes indisponibles")
    cles = ("pm25", "no2", "o3", "temperature", "humidity")
    return {cle: float(ligne[indice]) for indice, cle in enumerate(cles)}


def valeurs_observees(departement: int, semaine: str) -> dict[str, float]:
    """Valeurs de la semaine, point de départ des saisies de scénario."""
    lecture = get_data(
        departement,
        semaine,
        semaine,
        variables=["pm25", "no2", "o3", "temperature", "humidity"],
    )
    point = lecture["donnees"][0] if lecture["donnees"] else {}
    return {cle: float(point.get(cle) or 0.0) for cle, *_ in CHAMPS}


def _nombre(valeur) -> str:
    return f"{float(valeur):.1f}".replace(".", ",")


def _ampleur(valeur: float) -> str:
    return f"{abs(valeur):.3f}".replace(".", ",")


def decomposer(feature: str) -> tuple[str, str | None, str | None]:
    """Libellé, unité et clé de médiane d'une variable du modèle."""
    if feature.startswith("dep_"):
        code = int(feature.split("_", 1)[1])
        return f"l'indicateur du département {nom_departement(code)}", None, None
    fixes = {
        "vacances": "les vacances scolaires",
        "ferie": "un jour férié dans la semaine",
        "periode_covid": "la période Covid",
        "week_of_year_sin": "la saison",
        "week_of_year_cos": "la saison",
    }
    if feature in fixes:
        return fixes[feature], None, None
    base, precision = feature, ""
    if "_lag" in feature:
        base, retard = feature.rsplit("_lag", 1)
        if retard != "0":
            precision = f", {retard} semaine plus tôt" if retard == "1" else f", {retard} semaines plus tôt"
    elif "_ma" in feature:
        base, fenetre = feature.rsplit("_ma", 1)
        precision = f", moyenne sur {fenetre} semaines"
    nom, unite = EXPOSITIONS.get(base, (feature, None))
    return f"{nom}{precision}", unite, base if base in {"pm25", "no2", "o3", "temperature", "humidity"} else None


def phrase_contributeur(contribution: dict, medianes: dict[str, float]) -> str:
    """Une phrase pour un contributeur, avec le rappel non causal."""
    libelle, unite, cle = decomposer(contribution["feature"])
    valeur = contribution["feature_value"]
    shap = float(contribution["shap_value"])
    sens = "vers le haut" if shap >= 0 else "vers le bas"
    if valeur is not None and unite and cle in medianes:
        position = "au-dessus" if float(valeur) > float(medianes[cle]) else "au-dessous"
        return (
            f"Le niveau de {libelle} est de {_nombre(valeur)} {unite}, {position} de la médiane, "
            f"et pousse la prédiction {sens} de {_ampleur(shap)}. {RAPPEL}"
        )
    if valeur is None:
        return f"{libelle.capitalize()} pousse la prédiction {sens} de {_ampleur(shap)}. {RAPPEL}"
    return (
        f"{libelle.capitalize()} : la valeur est {_nombre(valeur)}, "
        f"et cela pousse la prédiction {sens} de {_ampleur(shap)}. {RAPPEL}"
    )


def phrases_vulgarisees(detail: dict, medianes: dict[str, float]) -> list[str]:
    return [phrase_contributeur(item, medianes) for item in detail["top_contributors"][:5]]


def _etiquette_barre(contribution: dict) -> str:
    libelle, _, _ = decomposer(contribution["feature"])
    valeur = contribution["feature_value"]
    if valeur is None:
        return libelle
    return f"{libelle} ({_nombre(valeur)})"


def graphique_cascade(detail: dict) -> go.Figure:
    """Cascade lisible : l'axe cadre le chemin de la base à la prédiction, pas le zéro."""
    top = list(detail["top_contributors"][:10])
    base = float(detail["expected_value"])
    prediction = float(detail["prediction"])
    reste = prediction - base - sum(float(item["shap_value"]) for item in top)
    etapes = list(top)
    if abs(reste) > 1e-4:
        etapes.append({"feature": "autres", "shap_value": reste, "feature_value": None})
    etiquettes = []
    longueurs = []
    departs = []
    couleurs = []
    cumul = base
    chemin = [base]
    for item in etapes:
        shap = float(item["shap_value"])
        if item["feature"] == "autres":
            etiquettes.append("Autres variables")
        else:
            etiquettes.append(_etiquette_barre(item))
        departs.append(cumul)
        longueurs.append(shap)
        couleurs.append(ROUGE if shap >= 0 else BLEU)
        cumul += shap
        chemin.append(cumul)
    chemin.append(prediction)
    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            orientation="h",
            y=etiquettes,
            x=longueurs,
            base=departs,
            marker_color=couleurs,
            showlegend=False,
            hovertemplate="%{y}<br>contribution %{x:.3f}<extra></extra>",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=[base, prediction],
            y=["Valeur de base", "Prédiction"],
            mode="markers+text",
            text=[f"{base:.2f}".replace(".", ","), f"{prediction:.2f}".replace(".", ",")],
            textposition="middle right",
            marker={"size": 14, "symbol": "line-ns", "color": "#0066CC", "line": {"width": 3}},
            showlegend=False,
            hovertemplate="%{y} : %{x:.3f}<extra></extra>",
        )
    )
    bas, haut = min(chemin), max(chemin)
    marge = max((haut - bas) * 0.2, 0.02)
    ordre = ["Valeur de base", *etiquettes, "Prédiction"]
    figure.update_layout(
        title="Contributions à la prédiction",
        xaxis_title="Valeur sur l'échelle log(taux + 1)",
        showlegend=False,
        height=520,
        margin={"l": 8, "r": 24, "t": 48, "b": 48},
    )
    figure.update_xaxes(range=[bas - marge, haut + marge], zeroline=False)
    figure.update_yaxes(automargin=True, categoryorder="array", categoryarray=list(reversed(ordre)))
    return figure


def commentaire_comparaison(dept_a: int, dept_b: int, expl_a: dict, expl_b: dict) -> str:
    """Écarts de contribution de la pollution entre deux départements."""
    morceaux = [
        (
            f"{etiquette_departement(dept_a)} est {CARACTERE[dept_a]}, "
            f"{etiquette_departement(dept_b)} est {CARACTERE[dept_b]}."
        )
    ]
    for cle, nom in POLLUANTS:
        gauche = expl_a["shap_values"].get(cle)
        droite = expl_b["shap_values"].get(cle)
        if gauche is None or droite is None:
            continue
        morceaux.append(
            f"La contribution de {nom} est {gauche:+.3f} pour le premier "
            f"et {droite:+.3f} pour le second, sur l'échelle log(taux + 1)."
        )
    morceaux.append("Ces écarts décrivent le modèle et ne prouvent pas un effet de la pollution.")
    return " ".join(morceaux)


def _cle_scenario(overrides: dict | None) -> tuple | None:
    if not overrides:
        return None
    return tuple(sorted((cle, float(valeur)) for cle, valeur in overrides.items()))


@st.cache_data(show_spinner=False)
def explication_cachee(departement: int, semaine: str, scenario: tuple | None) -> dict:
    """explain mis en cache : le scénario est un tuple pour pouvoir être haché."""
    overrides = None if scenario is None else dict(scenario)
    return explain(departement, semaine, overrides)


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


def _choisir_semaine(semaines: list[str]) -> str:
    if st.session_state.get("selected_week") not in semaines:
        st.session_state.selected_week = semaines[-1]
    return st.sidebar.selectbox("Semaine", semaines, key="selected_week", width="stretch")


def _saisies(departement: int, semaine: str) -> dict[str, float]:
    observees = valeurs_observees(departement, semaine)
    signature = f"{departement}|{semaine}"
    if st.session_state.get("shap_source") != signature:
        st.session_state.shap_source = signature
        for cle, *_ in CHAMPS:
            st.session_state[f"shap_{cle}"] = float(observees.get(cle) or 0.0)
    valeurs = {}
    for cle, libelle, plancher, plafond in CHAMPS:
        kwargs = {"step": 0.1, "key": f"shap_{cle}", "width": "stretch"}
        if plancher is not None:
            kwargs["min_value"] = plancher
        if plafond is not None:
            kwargs["max_value"] = plafond
        valeurs[cle] = float(st.sidebar.number_input(libelle, **kwargs))
    return valeurs


def _ouvrir_comparaison() -> None:
    st.session_state.comparer_shap = True


def _afficher_comparaison(departement: int, semaine: str, scenario: tuple | None, detail: dict) -> None:
    options = [code for code in DEPARTEMENTS if code != int(departement)]
    defaut = 77 if int(departement) != 77 else 75
    if st.session_state.get("autre_departement") not in options:
        st.session_state.autre_departement = defaut
    autre = st.selectbox(
        "Autre département",
        options,
        format_func=etiquette_departement,
        key="autre_departement",
        width="stretch",
    )
    with st.spinner("Calcul SHAP values..."):
        second = explication_cachee(int(autre), semaine, scenario)
    gauche, droite = st.columns(2)
    with gauche:
        st.plotly_chart(
            graphique_cascade(detail),
            width="stretch",
            alt=f"Contributions SHAP pour {nom_departement(departement)}",
        )
    with droite:
        st.plotly_chart(
            graphique_cascade(second),
            width="stretch",
            alt=f"Contributions SHAP pour {nom_departement(int(autre))}",
        )
    st.markdown(commentaire_comparaison(int(departement), int(autre), detail, second))


def render_page() -> None:
    st.title("Explicabilité prédictions - SHAP values")
    try:
        semaines = semaines_disponibles()
        medianes = medianes_exposition()
    except DonneesIndisponibles as exc:
        st.error(str(exc))
        return
    departement = int(_choisir_departement())
    semaine = _choisir_semaine(semaines)
    scenario_actif = st.sidebar.checkbox("Mode scénario", key="mode_scenario")
    overrides = _saisies(departement, semaine) if scenario_actif else None
    scenario = _cle_scenario(overrides)
    try:
        with st.spinner("Calcul SHAP values..."):
            detail = explication_cachee(departement, semaine, scenario)
    except (DonneesIndisponibles, ParametreInvalide, ValueError) as exc:
        st.error(str(exc))
        return
    st.caption(NOTE_ECHELLE)
    st.plotly_chart(
        graphique_cascade(detail),
        width="stretch",
        alt="Dix contributions SHAP, de la valeur de base jusqu'à la prédiction",
    )
    st.markdown("## Interprétation vulgarisée")
    for ligne in phrases_vulgarisees(detail, medianes):
        st.markdown(ligne)
    st.button(
        "Comparer avec autre département",
        on_click=_ouvrir_comparaison,
        width="stretch",
    )
    if st.session_state.get("comparer_shap"):
        _afficher_comparaison(departement, semaine, scenario, detail)
