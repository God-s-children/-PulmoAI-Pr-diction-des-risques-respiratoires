"""Décisions de la mise à jour hebdomadaire, sans réseau ni entraînement."""

from pathlib import Path

import pytest

from scripts import actualiser


def test_decider():
    assert actualiser.decider("2026-W49", "2026-W49", True) == "rien"
    assert actualiser.decider("2026-W49", "2026-W48", True) == "rien"
    assert actualiser.decider("2026-W49", "2026-W50", False) == "sans_cle"
    assert actualiser.decider("2026-W49", "2027-W01", True) == "lancer"


def test_la_fin_du_depot_est_remplacable():
    texte = actualiser.CONFIG.read_text(encoding="utf-8")
    nouveau = actualiser.remplacer_fin(texte, "2026-W50")
    assert "fin: 2026-W50" in nouveau
    assert nouveau.count("fin:") == 1


def test_remplacer_fin():
    texte = "periode:\n  debut: 2021-W01\n  fin: 2026-W49\n"
    assert actualiser.remplacer_fin(texte, "2026-W50") == (
        "periode:\n  debut: 2021-W01\n  fin: 2026-W50\n"
    )
    with pytest.raises(ValueError):
        actualiser.remplacer_fin("sans periode\n", "2026-W50")


def test_seuil_de_mae():
    assert actualiser.accepter(229.3, 240.0)
    assert not actualiser.accepter(229.3, 270.0)
    assert not actualiser.accepter(229.3, None)
    assert actualiser.accepter(None, 10.0)


def test_lire_mae(tmp_path: Path):
    chemin = tmp_path / "m.csv"
    chemin.write_text(
        "modele,RMSE,MAE,R2,MAPE\nxgboost_optimized_v1,1,12.5,0.5,3\n",
        encoding="utf-8",
    )
    assert actualiser.lire_mae(chemin) == 12.5
    assert actualiser.lire_mae(tmp_path / "absent.csv") is None


def test_derniere_publiee():
    class Reponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"results": [{"semaine": "2026-S50"}]}

    class Session:
        def get(self, url, params=None, timeout=None):
            assert "records" in url
            assert params["limit"] == 1
            return Reponse()

    assert actualiser.derniere_publiee(Session(), "https://odisse.exemple/api") == "2026-W50"


def test_sans_cle_ne_touche_pas_les_fichiers(tmp_path: Path):
    config = tmp_path / "config.yaml"
    original = "periode:\n  debut: 2021-W01\n  fin: 2026-W49\n"
    config.write_text(original, encoding="utf-8")
    artefact = tmp_path / "xgboost_v1.pkl"
    artefact.write_bytes(b"pkl-stable")
    decision = actualiser.decider("2026-W49", "2026-W50", False)
    texte = actualiser.message(decision, "2026-W49", "2026-W50")
    if decision == "lancer":
        actualiser.ecrire_fin(config, original, "2026-W50")
    assert decision == "sans_cle"
    assert "clé Copernicus absente" in texte
    assert config.read_text(encoding="utf-8") == original
    assert artefact.read_bytes() == b"pkl-stable"


def test_refus_restaure_la_configuration(tmp_path: Path):
    config = tmp_path / "config.yaml"
    original = "periode:\n  debut: 2021-W01\n  fin: 2026-W49\n"
    config.write_text(original, encoding="utf-8")
    artefact = tmp_path / "xgboost_v1.pkl"
    artefact.write_bytes(b"pkl-stable")
    actualiser.ecrire_fin(config, original, "2026-W50")
    assert "2026-W50" in config.read_text(encoding="utf-8")
    verdict = actualiser.conclure(config, original, 229.3, 270.0)
    assert verdict == "refus"
    assert config.read_text(encoding="utf-8") == original
    assert artefact.read_bytes() == b"pkl-stable"


def test_acceptation_conserve_la_nouvelle_fin(tmp_path: Path):
    config = tmp_path / "config.yaml"
    original = "periode:\n  debut: 2021-W01\n  fin: 2026-W49\n"
    config.write_text(original, encoding="utf-8")
    actualiser.ecrire_fin(config, original, "2026-W50")
    assert actualiser.conclure(config, original, 229.3, 240.0) == "publier"
    assert config.read_text(encoding="utf-8").endswith("fin: 2026-W50\n")


def test_cle_lue_sans_etre_dans_le_depot(monkeypatch, tmp_path: Path):
    monkeypatch.delenv("CDSAPI_KEY", raising=False)
    monkeypatch.setattr(actualiser.Path, "home", lambda: tmp_path)
    assert actualiser.cle_disponible() is False
    monkeypatch.setenv("CDSAPI_KEY", "   ")
    assert actualiser.cle_disponible() is False
    monkeypatch.delenv("CDSAPI_KEY")
    (tmp_path / ".cdsapirc").write_text(
        "url: https://exemple\nkey: valeur-de-test\n",
        encoding="utf-8",
    )
    assert actualiser.cle_disponible() is True


def test_build_apres_le_seuil():
    source = Path(actualiser.__file__).read_text(encoding="utf-8")
    corps = source.split("def main", maxsplit=1)[1]
    assert corps.index("conclure(") < corps.index("build_artifacts.py")


def test_entrainement_apres_les_series():
    scripts = [script for script, _ in actualiser.ETAPES]
    assert scripts.index("src/processing/feature_engineering.py") < scripts.index(
        "src/models/optimize_xgboost.py"
    )
    assert scripts.index("src/models/evaluate_xgboost.py") < scripts.index(
        "src/models/export_model.py"
    )
    assert "src/db/import_data.py" in scripts
    assert all("build_artifacts" not in script for script in scripts)
