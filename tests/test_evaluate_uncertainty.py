"""Tests de l'évaluation des intervalles (PULMO-045), sur des prédictions simulées.

Aucun test n'impose de seuil sur la couverture obtenue avec les données réelles."""

import copy
import json
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from PIL import Image

from src.config.load_config import load_config
from src.models import evaluate_uncertainty as eu

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def _jeu_explicite(n_par_dep, couverture_q, couverture_c, largeur_q, largeur_c):
    lignes = []
    i = 0
    for dep in DEPARTEMENTS:
        for k in range(n_par_dep):
            y = 800.0 + i * 5
            ligne = {
                "departement": dep,
                "semaine": f"2025-W{k + 1:02d}",
                "y_test": y,
                "q_centre": 400.0 + i * 7,
                "c_centre": 450.0 + i * 9,
            }
            for cle, part, largeur in (
                ("q", couverture_q, largeur_q),
                ("c", couverture_c, largeur_c),
            ):
                if n_par_dep == 0 or (k / n_par_dep) < part:
                    bas, haut = y - largeur / 2, y + largeur / 2
                else:
                    bas, haut = y + largeur, y + 2 * largeur
                ligne[f"{cle}_lower"] = bas
                ligne[f"{cle}_upper"] = haut
            lignes.append(ligne)
            i += 1
    return pd.DataFrame(lignes)


def fichiers(alignee: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    quantiles = pd.DataFrame(
        {
            "departement": alignee["departement"],
            "semaine": alignee["semaine"],
            "y_test": alignee["y_test"],
            "y_pred_q05": alignee["q_lower"],
            "y_pred_q50": alignee["q_centre"],
            "y_pred_q95": alignee["q_upper"],
        }
    )
    conformes = pd.DataFrame(
        {
            "departement": alignee["departement"],
            "semaine": alignee["semaine"],
            "y_test": alignee["y_test"],
            "y_pred": alignee["c_centre"],
            "lower": alignee["c_lower"],
            "upper": alignee["c_upper"],
        }
    )
    return quantiles, conformes


def ecrire_csv(racine, quantiles, conformes):
    modeles = racine / "models"
    modeles.mkdir(parents=True, exist_ok=True)
    quantiles.to_csv(modeles / "xgboost_quantiles_predictions_test.csv", index=False)
    conformes.to_csv(modeles / "mapie_predictions_test.csv", index=False)


def test_calcul_de_la_couverture_et_des_largeurs():
    y = np.array([10.0, 20.0, 30.0, 40.0])
    lower = [0.0, 20.0, 31.0, 0.0]
    upper = [15.0, 25.0, 35.0, 30.0]
    assert eu.couverture(y, lower, upper) == pytest.approx(50.0)
    moy, rel = eu.largeurs(y, lower, upper)
    assert moy == pytest.approx(13.5)
    assert rel == pytest.approx(np.mean([15 / 10, 5 / 20, 4 / 30, 30 / 40]))
    assert eu.alerte(84.9) == "sous-couverture"
    assert eu.alerte(85.0) == "aucune" and eu.alerte(95.0) == "aucune"
    assert eu.alerte(95.1) == "sur-couverture"
    with pytest.raises(eu.ErreurEvaluation, match="nul"):
        eu.largeurs([0.0, 10.0], [0.0, 0.0], [1.0, 1.0])
    with pytest.raises(eu.ErreurEvaluation, match="aucune"):
        eu.couverture([], [], [])


def test_couverture_par_departement_et_alertes():
    table = _jeu_explicite(2, 1.0, 1.0, 100.0, 100.0)
    # Département 77 : quantiles jamais couvrants, conforme une ligne sur deux.
    masque = table["departement"] == "77"
    table.loc[masque, "q_lower"] = table.loc[masque, "y_test"] + 50
    table.loc[masque, "q_upper"] = table.loc[masque, "y_test"] + 80
    hors = table.index[masque][1]
    table.loc[hors, "c_lower"] = table.loc[hors, "y_test"] + 50
    table.loc[hors, "c_upper"] = table.loc[hors, "y_test"] + 80
    deps = eu.par_departement(table, DEPARTEMENTS)
    assert list(deps["departement"]) == DEPARTEMENTS
    ligne_75 = deps.set_index("departement").loc["75"]
    ligne_77 = deps.set_index("departement").loc["77"]
    assert ligne_75["coverage_quantile_pct"] == pytest.approx(100.0)
    assert ligne_75["alerte_quantile"] == "sur-couverture"
    assert ligne_75["alerte_conformal"] == "sur-couverture"
    assert ligne_77["coverage_quantile_pct"] == pytest.approx(0.0)
    assert ligne_77["alerte_quantile"] == "sous-couverture"
    assert ligne_77["coverage_conformal_pct"] == pytest.approx(50.0)
    assert ligne_77["alerte_conformal"] == "sous-couverture"
    assert "77" in eu.lecture_departements(deps)[0]


def test_regle_de_choix_de_la_methode():
    proche = eu.choisir(90.0, 91.0, 100.0, 95.0)
    assert proche["regle"] == "ecarts_sous_seuils" and proche["methode"] == "quantile_regression"
    assert "quantile_regression retenu" in proche["message"]
    # 2 points exactement : le seuil est strict, on compare les couvertures.
    pile = eu.choisir(90.0, 92.0, 100.0, 99.0)
    assert pile["regle"] == "meilleure_couverture" and pile["methode"] == "conformal_prediction"
    # 10 % exactement de largeur, couvertures proches : le seuil est strict.
    large = eu.choisir(90.0, 91.5, 110.0, 100.0)
    assert large["methode"] == "conformal_prediction"
    assert large["ecart_largeur_relative"] == pytest.approx(0.10)
    quantiles = eu.choisir(94.0, 88.0, 100.0, 50.0)
    assert quantiles["methode"] == "quantile_regression" and quantiles["regle"] == "meilleure_couverture"
    egales = eu.choisir(90.0, 90.0, 100.0, 50.0)
    assert egales["regle"] == "couvertures_egales" and "retenu" in egales["message"]
    with pytest.raises(eu.ErreurEvaluation, match="largeur"):
        eu.choisir(90.0, 90.0, 0.0, 10.0)


def test_graphique_de_calibration(tmp_path):
    table = _jeu_explicite(20, 0.9, 0.8, 200.0, 180.0)
    groupes = eu.deciles(table)
    assert groupes.groupby("method").size().tolist() == [10, 10]
    assert set(groupes["decile"]) == set(range(1, 11))
    fig = eu.figure(groupes)
    try:
        ax = fig.axes[0]
        references = [ln for ln in ax.get_lines() if ln.get_linestyle() == "--"]
        assert len(references) == 1 and np.allclose(references[0].get_ydata(), 0.90)
        series = [ln for ln in ax.get_lines() if len(ln.get_ydata()) == 10]
        assert len(series) == 2
        assert np.allclose(ax.get_xticks(), range(1, 11))
        assert "0,90" in [t.get_text() for t in ax.get_legend().get_texts()]
    finally:
        plt.close(fig)
    chemin = eu.enregistrer_figure(groupes, tmp_path / eu.FIGURE_NOM)
    with Image.open(chemin) as image:
        assert image.format == "PNG" and image.size[0] > 100


def test_rapport_tableaux_calibration_et_limites():
    table = _jeu_explicite(20, 0.9, 0.9, 200.0, 190.0)
    synthese = eu.resume(table)
    deps = eu.par_departement(table, DEPARTEMENTS)
    groupes = eu.deciles(table)
    q = synthese.set_index("method").loc["quantile_regression"]
    c = synthese.set_index("method").loc["conformal_prediction"]
    decision = eu.choisir(
        float(q["coverage_pct"]),
        float(c["coverage_pct"]),
        float(q["interval_width_mean"]),
        float(c["interval_width_mean"]),
    )
    texte = eu.rapport(synthese, deps, groupes, decision, ("2025-W01", "2025-W20"))
    assert len(texte.splitlines()) >= 60
    assert "| Régression par quantiles |" in texte and "| Prédiction conforme |" in texte
    assert "Calibration" in texte and "0,90" in texte
    assert "couverture conditionnelle" in texte and "prédictions futures" in texte
    assert f"{decision['methode']} retenu" in texte
    groupes_ok = groupes.copy()
    groupes_ok["coverage"] = 0.90
    groupes_ok["coverage_pct"] = 90.0
    assert "Aucun décile" in "\n".join(eu.lecture_calibration(groupes_ok))
    groupes_bas = groupes.copy()
    groupes_bas["coverage_pct"] = 50.0
    assert "Déciles hors" in "\n".join(eu.lecture_calibration(groupes_bas))


def test_execution_complete(tmp_path, config):
    alignee = _jeu_explicite(15, 0.9, 0.85, 200.0, 210.0)
    quantiles, conformes = fichiers(alignee)
    ecrire_csv(tmp_path, quantiles, conformes)
    assert eu.executer(config, racine=tmp_path) == 0
    synthese = pd.read_csv(tmp_path / "models" / "uncertainty_coverage.csv")
    assert synthese["method"].tolist() == ["quantile_regression", "conformal_prediction"]
    attendu = eu.couverture(alignee["y_test"], alignee["q_lower"], alignee["q_upper"])
    assert synthese.loc[0, "coverage_pct"] == pytest.approx(attendu)
    dept = (tmp_path / "models" / "uncertainty_coverage_by_dept.csv").read_text(encoding="utf-8")
    assert len(dept.splitlines()) == 9
    rapport = (tmp_path / "docs" / eu.RAPPORT_NOM).read_text(encoding="utf-8")
    assert len(rapport.splitlines()) >= 60
    assert (tmp_path / "docs" / "figures" / eu.FIGURE_NOM).is_file()
    journal = (tmp_path / "logs" / eu.JOURNAL_NOM).read_text(encoding="utf-8")
    assert re.search(r"(quantile|conformal).*retenu", journal)
    decision = json.loads(journal.splitlines()[-1])
    assert decision["niveau"] == "SUCCESS" and "retenu" in decision["message"]


def test_erreurs(tmp_path, config):
    assert eu.executer(config, racine=tmp_path) == 1
    assert "ERROR" in (tmp_path / "logs" / eu.JOURNAL_NOM).read_text(encoding="utf-8")
    assert eu.main(["--config", str(tmp_path / "absente.yaml")]) == 2

    alignee = _jeu_explicite(2, 1.0, 1.0, 100.0, 100.0)
    quantiles, conformes = fichiers(alignee)
    with pytest.raises(eu.ErreurEvaluation, match="colonnes"):
        eu.assembler(quantiles.drop(columns=["y_pred_q95"]), conformes, DEPARTEMENTS)
    with pytest.raises(eu.ErreurEvaluation, match="doublons"):
        eu.assembler(pd.concat([quantiles, quantiles.head(1)]), conformes, DEPARTEMENTS)
    with pytest.raises(eu.ErreurEvaluation, match="communes"):
        eu.assembler(quantiles, conformes.iloc[:-1], DEPARTEMENTS)
    divergentes = conformes.copy()
    divergentes["y_test"] = divergentes["y_test"] + 1
    with pytest.raises(eu.ErreurEvaluation, match="y_test"):
        eu.assembler(quantiles, divergentes, DEPARTEMENTS)
    nulles = quantiles.copy()
    nulles["y_test"] = 0
    conformes_nulles = conformes.copy()
    conformes_nulles["y_test"] = 0
    with pytest.raises(eu.ErreurEvaluation, match="nul"):
        eu.assembler(nulles, conformes_nulles, DEPARTEMENTS)
    masque = quantiles["departement"] != "95"
    with pytest.raises(eu.ErreurEvaluation, match="départements"):
        eu.assembler(quantiles[masque], conformes[masque], DEPARTEMENTS)
    with pytest.raises(eu.ErreurEvaluation, match="déciles"):
        eu.deciles(alignee.head(9))
    with pytest.raises(eu.ErreurEvaluation, match="absent"):
        eu.par_departement(alignee[alignee["departement"] != "95"], DEPARTEMENTS)
    illisible = quantiles.copy()
    illisible["y_pred_q50"] = "abc"
    with pytest.raises(eu.ErreurEvaluation, match="non numériques"):
        eu.assembler(illisible, conformes, DEPARTEMENTS)

    ecrire_csv(tmp_path, quantiles.drop(columns=["y_pred_q05"]), conformes)
    assert eu.executer(config, racine=tmp_path) == 1
