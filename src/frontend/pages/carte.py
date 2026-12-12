"""Ébauche de la carte du risque. Le contenu est au ticket PULMO-054."""

import streamlit as st


def render_page() -> None:
    st.header("Carte risque")
    st.caption(
        f"Département {st.session_state.selected_departement}, "
        f"semaine {st.session_state.selected_week}."
    )
