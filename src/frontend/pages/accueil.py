"""Ébauche de la page d'accueil. Le contenu est au ticket PULMO-053."""

import streamlit as st


def render_page() -> None:
    st.header("Accueil")
    st.caption(
        f"Département {st.session_state.selected_departement}, "
        f"semaine {st.session_state.selected_week}."
    )
