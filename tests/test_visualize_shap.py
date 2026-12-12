"""Tests des visualisations SHAP (PULMO-042), sur des valeurs calculées à partir d'un modèle simulé."""

import copy
import json

import numpy as np
import pytest
from PIL import Image

from src.config.load_config import load_config
from src.models import compute_shap as cs
from src.models import visualize_shap as vs
from tests.test_compute_shap import preparer


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


@pytest.fixture
def projet(tmp_path, config):
    preparer(tmp_path)
    assert cs.executer(config, racine=tmp_path) == 0
    return tmp_path


def resolution(chemin):
    with Image.open(chemin) as image:
        assert image.format == "PNG"
        return tuple(round(v) for v in image.info["dpi"])


def test_graphique_de_resume(projet, config):
    valeurs, x, _, _ = vs.charger(projet, config["chemins"])
    chemin = vs.tracer_resume(valeurs, x, projet / "figures")
    assert chemin.name == "shap_summary.png" and resolution(chemin) == (300, 300)


def test_cascades_sur_des_departements_et_semaines_varies(projet, config):
    valeurs, x, base, lignes = vs.charger(projet, config["chemins"])
    indices = vs.choisir_exemples(lignes)
    assert len(indices) == 5 and len(set(indices)) == 5
    assert lignes.loc[indices, "departement"].nunique() >= 4
    assert lignes.loc[indices, "semaine"].nunique() == 5
    chemins = vs.tracer_cascades(valeurs, x, base, lignes, projet / "figures")
    assert [c.name for c in chemins] == [f"shap_waterfall_{i}.png" for i in indices]
    assert all(resolution(c) == (300, 300) for c in chemins)


def test_dependances_colorees_par_la_temperature(projet, config):
    valeurs, x, _, _ = vs.charger(projet, config["chemins"])
    chemins = vs.tracer_dependances(valeurs, x, projet / "figures")
    noms = {c.name for c in chemins}
    assert noms == {f"shap_dependence_{v}.png" for v in vs.VARIABLES_DEPENDANCE}
    assert all(resolution(c) == (300, 300) for c in chemins)


def test_execution_complete_et_douze_graphiques(projet, config):
    assert vs.executer(config, racine=projet) == 0
    figures = sorted((projet / vs.FIGURES_RELATIVES).glob("shap_*.png"))
    assert len(figures) >= 12
    assert not list((projet / vs.FIGURES_RELATIVES).glob("*.tmp.png"))
    importance = (
        (projet / "models" / "shap_importance.csv").read_text(encoding="utf-8").splitlines()
    )
    assert importance[0] == "variable,moyenne_shap_absolue" and len(importance) > 20


def test_alignement_et_importance(projet, config):
    valeurs, x, _, lignes = vs.charger(projet, config["chemins"])
    assert len(x) == len(lignes) == valeurs.shape[0]
    rang = vs.importance(valeurs, list(x.columns))
    assert rang.is_monotonic_decreasing and rang.iloc[0] == pytest.approx(
        np.abs(valeurs).mean(axis=0).max()
    )


def test_erreurs(tmp_path, projet, config):
    assert vs.executer(config, racine=tmp_path / "vide") == 1
    noms = projet / "models" / "shap_feature_names.json"
    noms.write_text(json.dumps(json.loads(noms.read_text(encoding="utf-8"))[:-1]), encoding="utf-8")
    assert vs.executer(config, racine=projet) == 1
    assert vs.main(["--config", str(tmp_path / "absente.yaml")]) == 2


def test_guide_d_interpretation():
    guide = vs.RACINE / "docs" / "shap_interpretation.md"
    texte = guide.read_text(encoding="utf-8")
    assert len(texte.splitlines()) >= 50
    for notion in ["valeur SHAP", "résumé", "cascade", "dépendance", "interaction", "température"]:
        assert notion.lower() in texte.lower(), notion
    for figure in ["shap_summary.png", "shap_waterfall_", "shap_dependence_"]:
        assert figure in texte
