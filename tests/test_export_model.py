"""Tests de l'export du modèle XGBoost final (PULMO-040)."""

import copy
import json
import pickle
import re
import time
from datetime import date
from pathlib import Path

import numpy as np
import pytest

from src.config.load_config import load_config
from src.models import export_model as em
from src.models import train_xgboost as tx
from tests.test_evaluate_xgboost import PARAMETRES, TEST, TRAIN, modele_entraine, preparer

GUIDE = Path(__file__).resolve().parents[1] / "docs" / "model_usage.md"


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


@pytest.fixture
def exporte(tmp_path, config):
    preparer(tmp_path)
    assert em.executer(config, racine=tmp_path) == 0
    return tmp_path / "models"


def test_sauvegarde_du_pickle(exporte):
    chemin = exporte / "xgboost_v1.pkl"
    assert chemin.is_file() and chemin.stat().st_size < 50 * 1024 * 1024
    modele = pickle.loads(chemin.read_bytes())
    original = pickle.loads((exporte / "xgboost_optimized_v1.pkl").read_bytes())
    variables = tx.liste_variables(list(TRAIN.columns))
    x = tx.matrice(TEST, variables)
    assert np.allclose(modele.predict(x), original.predict(x))


def test_schema_des_metadonnees(exporte):
    meta = json.loads((exporte / "xgboost_v1_metadata.json").read_text(encoding="utf-8"))
    em.verifier_schema(meta)
    assert meta["version"] == "v1" and meta["type_modele"] == "XGBRegressor"
    assert (
        re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["date"])
        and meta["date"] == date.today().isoformat()
    )
    assert len(meta["features"]) >= 50 and meta["nombre_features"] == len(meta["features"])
    assert "log(taux_asthme + 1)" in meta["cible"] and "exp" in meta["transformation_inverse"]
    for cle, valeur in PARAMETRES.items():
        assert meta["hyperparametres"][cle] == valeur
    assert "normalisation" in meta["pretraitement"]
    with pytest.raises(em.ErreurExport, match="champs absents"):
        em.verifier_schema({k: v for k, v in meta.items() if k != "cible"})
    with pytest.raises(em.ErreurExport, match="au moins 50"):
        em.verifier_schema({**meta, "features": meta["features"][:10]})
    with pytest.raises(em.ErreurExport, match="incomplètes"):
        em.verifier_schema({**meta, "metriques": {"entrainement": {"MAE": 1}, "test": {}}})


def test_chargement_en_moins_de_2_secondes(exporte):
    t0 = time.time()
    with (exporte / "xgboost_v1.pkl").open("rb") as fichier:
        pickle.load(fichier)
    assert time.time() - t0 < 2
    meta = json.loads((exporte / "xgboost_v1_metadata.json").read_text(encoding="utf-8"))
    assert meta["controle_rechargement"]["duree_secondes"] < 2


def test_prediction_apres_rechargement(exporte):
    variables = tx.liste_variables(list(TRAIN.columns))
    duree, taux = em.verifier_rechargement(exporte / "xgboost_v1.pkl", TEST, variables)
    assert duree < 2 and taux > 0
    modele, _ = modele_entraine()
    attendu = float(tx.inverse(modele.predict(tx.matrice(TEST.head(1), variables)))[0])
    assert taux == pytest.approx(attendu, rel=1e-6)


def test_metriques_entrainement_et_test(exporte):
    meta = json.loads((exporte / "xgboost_v1_metadata.json").read_text(encoding="utf-8"))
    modele, variables = modele_entraine()
    assert meta["metriques"]["test"] == pytest.approx(em.metriques_jeu(modele, TEST, variables))
    assert meta["metriques"]["entrainement"]["MAE"] < meta["metriques"]["test"]["MAE"] * 10


def test_guide_d_utilisation():
    texte = GUIDE.read_text(encoding="utf-8")
    assert len(texte.splitlines()) >= 40
    for motif in (
        "pickle.load",
        "taux_asthme_lag1",
        "week_of_year_sin",
        "np.exp(y_log[0]) - 1",
        "Interpréter",
    ):
        assert motif in texte
    code = re.search(r"## Exemple complet\s+```python\n(.*?)```", texte, re.DOTALL).group(1)
    compile(code, "model_usage.md", "exec")  # l'exemple est du Python valide


def test_erreurs(tmp_path, config):
    assert em.executer(config, racine=tmp_path) == 1
    preparer(tmp_path)
    meta_chemin = tmp_path / "models" / "xgboost_optimized_metadata.json"
    meta = json.loads(meta_chemin.read_text(encoding="utf-8"))
    meta_chemin.write_text(
        json.dumps({**meta, "features": meta["features"][:-1]}), encoding="utf-8"
    )
    assert em.executer(config, racine=tmp_path) == 1
    assert em.main(["--config", str(tmp_path / "absente.yaml")]) == 2
