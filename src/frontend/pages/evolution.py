"""Ébauche de l'évolution temporelle. Le contenu est au ticket PULMO-055."""

import streamlit as st


def render_page() -> None:
    st.header("Évolution temporelle")
    st.caption(
        f"Département {st.session_state.selected_departement}, "
        f"semaine {st.session_state.selected_week}."
    )
