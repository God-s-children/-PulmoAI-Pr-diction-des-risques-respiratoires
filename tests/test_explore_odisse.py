"""Tests hors ligne des fonctions d'analyse de scripts/explore_odisse.py (PULMO-006)."""

import math

import pytest

from scripts.explore_odisse import (
    champ_taux,
    champs_effectifs,
    en_nombre,
    resumer,
    shapiro_log,
    trouver_champ,
)

CHAMPS = ["dep", "semaine", "sursaud_cl_age_gene", "taux_passages_asthme_sau", "nb_pass_tot"]


def test_trouver_champ():
    assert trouver_champ(CHAMPS, ("departement", "dep")) == "dep"
    assert trouver_champ(["DEP"], ("dep",)) == "DEP"
    assert trouver_champ(CHAMPS, ("absent",)) is None


def test_champ_taux():
    assert champ_taux(CHAMPS) == "taux_passages_asthme_sau"
    assert champ_taux(["taux_sau_asthme"]) == "taux_sau_asthme"
    assert champ_taux(["dep"]) is None


def test_champs_effectifs():
    assert champs_effectifs(CHAMPS) == ["nb_pass_tot"]


@pytest.mark.parametrize(
    ("valeur", "attendu"),
    [("12.5", 12.5), (3, 3.0), (None, None), ("", None), ("abc", None), (float("nan"), None)],
)
def test_en_nombre(valeur, attendu):
    assert en_nombre(valeur) == attendu


def test_resumer():
    r = resumer([0.0, 500.0, 1000.0, 1500.0])
    assert r["n"] == 4 and r["mediane"] == 750.0 and r["part_zeros"] == 0.25
    assert resumer([]) == {"n": 0}


def test_shapiro_log():
    valeurs = [math.exp(x / 10) for x in range(1, 60)]
    r = shapiro_log(valeurs)
    assert r["n"] == 59 and 0 < r["W"] <= 1 and 0 <= r["p_value"] <= 1
    assert shapiro_log([1.0])["W"] is None
