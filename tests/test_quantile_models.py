"""Tests des quantiles sur un petit modèle (PULMO-059), sans les modèles de production."""

import pickle
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost

from src.models import train_xgboost_quantiles as tq

FIXTURES = Path(__file__).parent / "fixtures"


def _entrees():
    return pd.read_csv(FIXTURES / "X_test_sample.csv")


def _trois_modeles(dossier: Path) -> dict:
    x = _entrees()
    y = np.log(400.0 + x["pm25_mean"].to_numpy())
    modeles = {}
    for nom, alpha in (("q05", 0.05), ("q50", 0.5), ("q95", 0.95)):
        modele = xgboost.XGBRegressor(
            n_estimators=10,
            max_depth=2,
            learning_rate=0.3,
            random_state=0,
            objective="reg:quantileerror",
            quantile_alpha=alpha,
        )
        modele.fit(x, y)
        chemin = dossier / f"{nom}.pkl"
        chemin.write_bytes(pickle.dumps(modele))
        with chemin.open("rb") as fichier:
            modeles[nom] = pickle.load(fichier)
    return modeles


def test_trois_quantiles_se_chargent(tmp_path):
    modeles = _trois_modeles(tmp_path)
    assert set(modeles) == {"q05", "q50", "q95"}
    for modele in modeles.values():
        assert modele.n_estimators == 10


def test_ordonner_meme_si_les_modeles_se_croisent():
    q05, q50, q95 = tq.ordonner_quantiles([3.0, 0.0], [1.0, 2.0], [2.0, 1.0])
    assert np.allclose(q05, [1.0, 0.0])
    assert np.allclose(q50, [2.0, 1.0])
    assert np.allclose(q95, [3.0, 2.0])
    assert (q05 <= q50).all() and (q50 <= q95).all()


def test_couverture_sur_un_exemple_connu():
    # 3 observations dans l'intervalle, 1 au-dessus : 75 %.
    assert tq.couverture([1.0, 2.0, 3.0, 10.0], [0.0, 0.0, 0.0, 0.0], [5.0, 5.0, 5.0, 5.0]) == 75.0


def test_csv_de_metadonnees_valide():
    predictions = pd.DataFrame(
        {
            "y_test": [1.0, 2.0, 3.0, 4.0],
            "y_pred_q05": [0.0, 1.0, 2.0, 3.0],
            "y_pred_q50": [1.0, 2.0, 3.0, 4.0],
            "y_pred_q95": [2.0, 3.0, 4.0, 5.0],
        }
    )
    table = tq.metriques(predictions)
    texte = table.to_csv(index=False)
    relu = pd.read_csv(StringIO(texte))
    assert list(relu.columns) == [
        "quantile",
        "MAE_test",
        "coverage_pct",
        "pinball_loss",
        "prediction_moyenne",
    ]
    assert list(relu["quantile"]) == [0.05, 0.5, 0.95]


def test_variables_extremes_predictions_finies(tmp_path):
    modeles = _trois_modeles(tmp_path)
    x = _entrees()
    x["pm25_mean"] = 1.0e6
    x["temperature_mean"] = -1.0e3
    for modele in modeles.values():
        pred = modele.predict(x)
        assert pred.shape == (100,) and np.isfinite(pred).all()


def test_calcul_idempotent(tmp_path):
    modeles = _trois_modeles(tmp_path)
    x = _entrees()
    premier = {nom: modele.predict(x) for nom, modele in modeles.items()}
    second = {nom: modele.predict(x) for nom, modele in modeles.items()}
    for nom, valeurs in premier.items():
        assert np.array_equal(valeurs, second[nom])
    une = tq.ordonner_quantiles(premier["q05"], premier["q50"], premier["q95"])
    deux = tq.ordonner_quantiles(premier["q05"], premier["q50"], premier["q95"])
    for gauche, droite in zip(une, deux, strict=True):
        assert np.array_equal(gauche, droite)


def test_ordonner_conserve_un_ordre_deja_valide():
    q05, q50, q95 = tq.ordonner_quantiles([1.0], [2.0], [3.0])
    assert np.allclose(np.concatenate([q05, q50, q95]), [1.0, 2.0, 3.0])
