"""Tests de src/ingestion/generate_feries.py (PULMO-013)."""

import copy
import hashlib
from datetime import date

import pandas as pd
import pytest

from src.config.load_config import load_config
from src.ingestion import generate_feries as gf

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def test_generation_avec_holidays():
    feries = gf.jours_feries()
    assert list(feries.columns) == ["date", "nom_ferie", "semaine"]
    assert feries.date.str.match(r"^\d{4}-\d{2}-\d{2}$").all()
    assert {"2024-07-14", "2025-12-25", "2026-05-14"} <= set(feries.date)  # 14/7, Noël, Ascension
    assert feries.loc[feries.date == "2024-04-01", "nom_ferie"].iloc[0] == "Lundi de Pâques"


def test_onze_a_douze_feries_par_an():
    feries = gf.jours_feries()
    par_annee = feries.groupby(feries.date.str[:4]).size()
    assert sorted(par_annee.index) == [str(a) for a in range(2020, 2027)]
    assert par_annee.between(11, 12).all()
    assert 75 <= par_annee.sum() + 1 <= 85  # lignes du fichier, en-tête compris


def test_association_a_la_semaine_iso():
    assert gf.semaine_iso(date(2021, 1, 1)) == "2020-W53"  # vendredi de la semaine 53 de 2020
    assert gf.semaine_iso(date(2026, 12, 25)) == "2026-W52"
    feries = gf.jours_feries()
    noel = feries[feries.date == "2023-12-25"].iloc[0]
    assert noel.semaine == "2023-W52"


def test_format_booleen_et_regle(tmp_path, config):
    config["periode"] = {"debut": "2024-W17", "fin": "2024-W21"}
    assert gf.executer(config, racine=tmp_path) == 0
    df = pd.read_csv(tmp_path / "data/clean/feries_semaine.csv", dtype={"departement": str})
    assert df.ferie.dtype == bool and list(df.columns) == gf.COLONNES
    assert len(df) == 8 * 5 and sorted(df.departement.unique()) == DEPARTEMENTS
    avec = sorted(df[df.ferie].semaine.unique())
    # 2024 : 1er mai (W18), 8 mai et Ascension 9 mai (W19), lundi de Pentecôte 20 mai (W21)
    assert avec == ["2024-W18", "2024-W19", "2024-W21"]
    assert (df.groupby("semaine").ferie.nunique() == 1).all()


def test_fichier_brut_et_idempotence(tmp_path, config):
    empreintes = []
    for _ in range(2):
        gf.executer(config, racine=tmp_path)
        empreintes.append(
            tuple(
                hashlib.md5((tmp_path / f).read_bytes()).hexdigest()
                for f in ("data/raw/jours_feries.csv", "data/clean/feries_semaine.csv")
            )
        )
    assert empreintes[0] == empreintes[1]
    brut = pd.read_csv(tmp_path / "data/raw/jours_feries.csv")
    assert len(brut) == 77 and list(brut.columns[:2]) == ["date", "nom_ferie"]


def test_main(monkeypatch, tmp_path, capsys):
    assert gf.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(gf, "executer", lambda config: 0)
    assert gf.main([]) == 0


def test_noms_en_francais_quelle_que_soit_la_machine(monkeypatch):
    for variable in ("LANG", "LC_ALL", "LANGUAGE", "LC_MESSAGES"):
        monkeypatch.setenv(variable, "en_US.UTF-8")
    noms = set(gf.jours_feries().nom_ferie)
    assert {"Lundi de Pâques", "Fête nationale", "Noël"} <= noms
    assert "Easter Monday" not in noms
