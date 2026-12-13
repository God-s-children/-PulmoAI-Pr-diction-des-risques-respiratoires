"""Démarrage des quatre pages à partir des artefacts versionnés (PULMO-066)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

RACINE = Path(__file__).resolve().parents[1]
APP = RACINE / "src" / "frontend" / "app.py"
PAGES = ("Accueil", "Carte risque", "Évolution temporelle", "Explicabilité SHAP")


def test_quatre_pages_sans_reseau():
    application = AppTest.from_file(str(APP), default_timeout=90).run()
    assert not application.exception
    assert application.sidebar.radio[0].value == "Accueil"
    for nom in PAGES[1:]:
        application.sidebar.radio[0].set_value(nom).run()
        assert not application.exception, nom
