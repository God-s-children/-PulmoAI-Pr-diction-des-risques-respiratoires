"""Application Streamlit : navigation latérale et quatre pages (PULMO-052).

Lancement, depuis la racine du projet :
    streamlit run src/frontend/app.py
"""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # streamlit run place le dossier du script en tête de sys.path
    sys.path.insert(0, str(RACINE))

import streamlit as st

from src.frontend.pages.accueil import render_page as afficher_accueil
from src.frontend.pages.carte import render_page as afficher_carte
from src.frontend.pages.evolution import render_page as afficher_evolution
from src.frontend.pages.explicabilite import render_page as afficher_explicabilite
from src.frontend.state import get_artifacts, initialiser_session
from src.services import DonneesIndisponibles

LOGO = RACINE / "docs" / "logo_pulmoai.png"
STYLE = Path(__file__).resolve().parent / "style.css"
JOURNAL = logging.getLogger("pulmoai.app")
if not logging.getLogger().handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

PAGES = (
    ("Accueil", afficher_accueil),
    ("Carte risque", afficher_carte),
    ("Évolution temporelle", afficher_evolution),
    ("Explicabilité SHAP", afficher_explicabilite),
)


def main() -> None:
    st.set_page_config(page_title="PulmoAI", page_icon="🫁", layout="wide")
    st.markdown(f"<style>{STYLE.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
    initialiser_session()
    try:
        get_artifacts()
    except DonneesIndisponibles as exc:
        st.error(f"Modèles indisponibles : {exc}")
        st.stop()
    with st.sidebar:
        st.image(str(LOGO), width=200, alt="Logo PulmoAI")
        st.header("Navigation")
        # Pas d'index : la valeur vit dans la session, pour que les boutons de l'accueil
        # puissent la changer dans leur rappel, avant la création du bouton radio.
        choix = st.radio(
            "Page",
            [nom for nom, _ in PAGES],
            key="navigation",
            label_visibility="collapsed",
        )
    st.session_state.page = choix
    debut = time.perf_counter()
    try:
        dict(PAGES)[choix]()
    except Exception:
        JOURNAL.exception("page=%s", choix)
        raise
    JOURNAL.info("page=%s duree_ms=%.0f", choix, (time.perf_counter() - debut) * 1000)


if __name__ == "__main__":
    main()
