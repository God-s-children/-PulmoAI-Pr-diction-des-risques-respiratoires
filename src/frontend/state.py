"""État de session partagé et chargement unique des modèles (PULMO-052)."""

from __future__ import annotations

import streamlit as st

from src.services import models as depot

DEPARTEMENT_DEFAUT = 75
SEMAINE_DEFAUT = "2025-W01"  # première semaine du jeu de test


def initialiser_session() -> None:
    """Département, semaine et page communs, sans écraser un choix déjà fait."""
    st.session_state.setdefault("selected_departement", DEPARTEMENT_DEFAUT)
    st.session_state.setdefault("selected_week", SEMAINE_DEFAUT)
    st.session_state.setdefault("page", "Accueil")
    st.session_state.setdefault("navigation", "Accueil")


@st.cache_resource
def get_artifacts():
    """Modèles, explicateur et connexion DuckDB, une fois pour tous les visiteurs."""
    return depot.load_artifacts()
