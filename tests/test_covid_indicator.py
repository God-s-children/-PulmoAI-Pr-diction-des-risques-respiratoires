"""Tests de src/processing/create_covid_indicator.py (PULMO-015)."""

import copy
import hashlib

import pandas as pd
import pytest

from src.config.load_config import load_config
from src.processing import create_covid_indicator as ci


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def sortie(racine):
    return pd.read_csv(racine / "data/clean/covid_semaine.csv", dtype={"departement": str})


def test_logique_des_annees_iso():
    assert ci.est_covid("2020-W01") and ci.est_covid("2021-W52")
    assert ci.est_covid("2020-W53")  # du 28/12/2020 au 03/01/2021 : année ISO 2020
    assert not ci.est_covid("2022-W01") and not ci.est_covid("2019-W52")
    semaines = ci.semaines_entre("2021-W51", "2022-W02")
    assert [ci.est_covid(s) for s in semaines] == [True, True, False, False]


def test_presence_de_la_semaine_2020_w53(tmp_path, config):
    assert ci.executer(config, racine=tmp_path) == 0
    df = sortie(tmp_path)
    assert (df.semaine == "2020-W53").sum() == 8
    assert df.semaine.min() == "2020-W01"  # même si la période d'étude commence en 2021


def test_format_booleen(tmp_path, config):
    ci.executer(config, racine=tmp_path)
    df = sortie(tmp_path)
    assert df.periode_covid.dtype == bool and list(df.columns) == ci.COLONNES
    assert df.semaine.str.match(r"^\d{4}-W\d{2}$").all()


def test_840_lignes_vraies(tmp_path, config):
    ci.executer(config, racine=tmp_path)
    df = sortie(tmp_path)
    assert df.periode_covid.sum() == 840  # (53 + 52) semaines × 8 départements
    assert df[df.periode_covid].semaine.max() == "2021-W52"
    assert not df[df.semaine >= "2022-W01"].periode_covid.any()
    assert sorted(df.departement.unique()) == config["departements"]
    assert 2850 <= len(df) + 1 <= 2980  # lignes du fichier, en-tête compris


def test_idempotence(tmp_path, config):
    empreintes = []
    for _ in range(2):
        ci.executer(config, racine=tmp_path)
        empreintes.append(
            hashlib.md5((tmp_path / "data/clean/covid_semaine.csv").read_bytes()).hexdigest()
        )
    assert empreintes[0] == empreintes[1]


def test_periode_d_etude_anterieure_a_2020(tmp_path, config):
    config["periode"] = {"debut": "2019-W50", "fin": "2020-W02"}
    ci.executer(config, racine=tmp_path)
    df = sortie(tmp_path)
    assert df.semaine.min() == "2019-W50" and not df[df.semaine < "2020"].periode_covid.any()


def test_main(monkeypatch, tmp_path, capsys):
    assert ci.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(ci, "executer", lambda config: 0)
    assert ci.main([]) == 0
