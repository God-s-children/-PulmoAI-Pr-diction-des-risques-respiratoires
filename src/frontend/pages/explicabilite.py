"""Ébauche de l'explicabilité SHAP. Le contenu est au ticket PULMO-056."""

import streamlit as st


def render_page() -> None:
    st.header("Explicabilité SHAP")
    st.caption(
        f"Département {st.session_state.selected_departement}, "
        f"semaine {st.session_state.selected_week}."
    )
