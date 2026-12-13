"""Page d'accueil : description, avertissements, indicateurs et sources (PULMO-053)."""

from __future__ import annotations

import csv
from pathlib import Path

import duckdb
import streamlit as st

from src.frontend.lecture import PARCOURS, nom_departement
from src.services import DonneesIndisponibles

RACINE = Path(__file__).resolve().parents[3]
FICHIER_MAE = Path("models") / "xgboost_final_metrics.csv"
FICHIER_QUANTILES = Path("models") / "xgboost_quantiles_metrics.csv"
MODELE_MAE = "xgboost_optimized_v1"

DESCRIPTION = """
PulmoAI estime, pour chaque département d'Île-de-France et pour chaque semaine, le taux de passages aux urgences pour asthme. La région réunit un trafic dense, un chauffage urbain important et des épisodes de pollution dont l'intensité change d'une semaine à l'autre. Les particules fines, le dioxyde d'azote et l'ozone accompagnent, dans les travaux de Santé publique France comme dans la littérature, une hausse des symptômes respiratoires. Lire ces chiffres comme le risque d'une personne précise serait une erreur : le projet décrit un territoire et une semaine, pas un patient.

Les séries viennent de sources ouvertes et restent agrégées. Les taux d'asthme aux urgences sont ceux du réseau OSCOUR, publiés par Santé publique France sur la plateforme Odissé, exprimés pour 100 000 passages. Les concentrations de polluants viennent d'Atmo France. La température et l'humidité viennent de la réanalyse météorologique Copernicus ERA5. Le pollen et le calendrier scolaire complètent la semaine observée, de 2021 jusqu'à la dernière semaine publiée.

La prévision s'appuie sur un modèle d'apprentissage automatique, un gradient boosting XGBoost. Il relie les conditions de la semaine au taux observé, donne une valeur centrale et, avec une régression par quantiles, un intervalle qui rend l'incertitude visible. À côté de cette prévision, un modèle causal à retards distribués estime l'association entre une hausse de pollution et le taux, en laissant au délai entre l'exposition et les urgences le temps d'apparaître. Les deux modèles se complètent. L'un anticipe le niveau départemental de la semaine. L'autre aide à voir quels facteurs accompagnent les variations. Les pages suivantes ouvrent la carte du risque, l'évolution temporelle et la contribution des variables.
"""

AVERTISSEMENTS = """
- PulmoAI est un outil de recherche. Ce n'est pas un outil de diagnostic.
- Les chiffres sont agrégés par département et par semaine. Ils ne décrivent pas une personne.
- Ces résultats ne remplacent pas un avis médical.
- L'unité est un taux pour 100 000 passages, et non un effectif de patients. Les interpréter au niveau individuel exposerait à un biais écologique.
"""

BOUTONS = (
    ("Explorer carte risque", "Carte risque", "aller_carte"),
    ("Voir évolution temporelle", "Évolution temporelle", "aller_evolution"),
    ("Analyser explicabilité SHAP", "Explicabilité SHAP", "aller_explicabilite"),
)

PIED_DE_PAGE = """
<footer style="font-size: 0.8rem; line-height: 1.45;">
<p>Sources ouvertes :
<a href="https://odisse.santepubliquefrance.fr/explore/assets/asthme-passages-aux-urgences-et-actes-sos-medecins-dep/">Santé publique France</a>
(réseau OSCOUR),
<a href="https://www.atmo-france.org/">Atmo France</a>
(pollution de l'air),
<a href="https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels">Copernicus ERA5</a>
(météo).</p>
<p>Les données sont ouvertes. Le modèle est expérimental. Licence MIT.</p>
</footer>
"""


def aller_vers(page: str) -> None:
    """Mémorise la page demandée avant le prochain affichage du bouton radio."""
    st.session_state.page = page
    st.session_state.navigation = page


def _lire_csv(chemin: Path) -> list[dict[str, str]]:
    with chemin.open(encoding="utf-8", newline="") as fichier:
        return list(csv.DictReader(fichier))


def _fichier_metrique(racine: Path, relatif: Path) -> Path:
    """models/ en local, artifacts/ lorsque seul le dossier versionné est présent."""
    candidat = racine / relatif
    if candidat.is_file():
        return candidat
    return racine / "artifacts" / relatif.name


def lire_indicateurs(racine: Path) -> tuple[float, float] | None:
    """MAE de test et couverture de l'intervalle à 90 %, ou None si un fichier manque.

    Le fichier des quantiles donne la part des observations inférieures ou égales à
    chaque quantile. La couverture de l'intervalle entre 5 % et 95 % est la
    différence de ces deux parts.
    """
    final = _fichier_metrique(racine, FICHIER_MAE)
    quantiles = _fichier_metrique(racine, FICHIER_QUANTILES)
    if not final.is_file() or not quantiles.is_file():
        return None
    reference = next(ligne for ligne in _lire_csv(final) if ligne["modele"] == MODELE_MAE)
    parts = {
        round(float(ligne["quantile"]), 2): float(ligne["coverage_pct"])
        for ligne in _lire_csv(quantiles)
    }
    return float(reference["MAE"]), parts[0.95] - parts[0.05]


def _fr(nombre: float, decimales: int) -> str:
    return f"{nombre:.{decimales}f}".replace(".", ",")


def derniere_semaine(connexion) -> str | None:
    """Semaine ISO maximale de la table features, ou None si la base ne répond pas."""
    try:
        ligne = connexion.execute(
            "SELECT max(semaine_iso) FROM features WHERE semaine_iso IS NOT NULL"
        ).fetchone()
    except (AttributeError, duckdb.Error, TypeError, ValueError):
        return None
    if not ligne or ligne[0] is None:
        return None
    texte = str(ligne[0])
    if len(texte) != 8 or texte[4:6] != "-W":
        return None
    return texte


def _connexion_donnees():
    from src.frontend.state import get_artifacts

    return get_artifacts().connexion


def texte_donnees(connexion) -> str:
    """Annonce affichée à côté du département. Jamais une semaine écrite en dur."""
    if connexion is None:
        return "Données indisponibles"
    semaine = derniere_semaine(connexion)
    if semaine is None:
        return "Données indisponibles"
    return f"Données jusqu'à {semaine}"


def _mention_periode(connexion) -> str:
    """Le nombre historique reste ; la semaine vient de la base quand elle répond."""
    mention = "309 semaines publiées"
    if connexion is None:
        return mention
    semaine = derniere_semaine(connexion)
    if semaine is None:
        return mention
    return f"{mention} ({semaine})"


def render_page() -> None:
    st.title("PulmoAI")
    departement = st.session_state.selected_departement
    semaine = st.session_state.selected_week
    try:
        connexion = _connexion_donnees()
    except (DonneesIndisponibles, AttributeError, duckdb.Error, OSError, TypeError):
        connexion = None
    annonce = texte_donnees(connexion)
    st.caption(f"Département {departement}, semaine {semaine}. {annonce}.")
    with st.container(border=True):
        st.html('<span class="pulmo-souffle" aria-hidden="true"></span>')
        st.subheader(f"Vous êtes à {nom_departement(int(departement))}")
        if st.session_state.get("parcours_accueil") not in PARCOURS:
            st.session_state.parcours_accueil = "Le territoire"
        etape = st.segmented_control(
            "Parcours",
            list(PARCOURS),
            key="parcours_accueil",
            required=True,
            width="stretch",
        )
        st.markdown(PARCOURS[etape or "Le territoire"])
    st.markdown(DESCRIPTION)
    st.warning(AVERTISSEMENTS, title="Avertissements", icon=":material/warning:")
    st.subheader("Indicateurs")
    lus = lire_indicateurs(RACINE)
    if lus is None:
        mae, couverture = "—", "—"
        mention_mae = mention_couverture = "fichier de métriques absent"
    else:
        mae = _fr(lus[0], 1)
        couverture = f"{_fr(lus[1], 1)} %"
        mention_mae = "taux pour 100 000"
        mention_couverture = "intervalle entre les quantiles 5 % et 95 %"
    colonnes = st.columns(4)
    indicateurs = (
        ("Départements", "8", "Île-de-France"),
        ("Période", "2021-2026", _mention_periode(connexion)),
        ("Erreur absolue moyenne", mae, mention_mae),
        ("Couverture à 90 %", couverture, mention_couverture),
    )
    for colonne, (libelle, valeur, mention) in zip(colonnes, indicateurs, strict=True):
        colonne.metric(libelle, valeur, mention, delta_color="off", delta_arrow="off", border=True)
    st.subheader("Explorer")
    with st.container(horizontal=True):
        for libelle, page, cle in BOUTONS:
            st.button(libelle, key=cle, on_click=aller_vers, args=(page,), width="stretch")
    st.html(PIED_DE_PAGE)
