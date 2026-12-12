"""Tests du découpage chronologique entraînement / test (PULMO-035), sur des variables simulées."""

import copy
import json
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from src.config.load_config import load_config
from src.models import split_data as sd

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]


def semaines(debut: date, fin: date) -> list[str]:
    jours, courant = [], debut
    while courant <= fin:
        annee, numero, _ = courant.isocalendar()
        jours.append(f"{annee}-W{numero:02d}")
        courant += timedelta(weeks=1)
    return jours


# Comme data/features/features.csv : de 2021-W05 à 2026-W49 (les 4 premières semaines supprimées).
SEMAINES = semaines(date.fromisocalendar(2021, 5, 1), date.fromisocalendar(2026, 49, 1))


def table_variables(decalage_test: float = 0.0) -> pd.DataFrame:
    rng = np.random.default_rng(35)
    lignes = []
    for dep in DEPARTEMENTS:
        for semaine in SEMAINES:
            test = semaine >= "2025"
            lignes.append(
                {
                    "departement": dep,
                    "semaine": semaine,
                    "taux_asthme": 1400 + rng.normal(0, 300) + (decalage_test if test else 0),
                    "pm25_mean": 8 + rng.normal(0, 3),
                    "no2_mean": 14 + rng.normal(0, 5),
                    "o3_mean": 55 + rng.normal(0, 15),
                    "temperature_mean": 12 + rng.normal(0, 6),
                    "pm25_lag1": 8.0,
                }
            )
    return pd.DataFrame(lignes)


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine, table=None):
    chemin = racine / "data" / sd.ENTREE_RELATIVE
    chemin.parent.mkdir(parents=True)
    (table if table is not None else table_variables()).to_csv(chemin, index=False)


def lire_journal(racine):
    chemin = racine / "logs" / sd.JOURNAL_NOM
    return [json.loads(ligne) for ligne in chemin.read_text(encoding="utf-8").splitlines()]


def test_fichiers_crees_et_nombres_de_lignes(tmp_path, config):
    preparer(tmp_path)
    assert sd.executer(config, racine=tmp_path) == 0
    train = pd.read_csv(tmp_path / "data" / "models" / "train.csv", dtype={"semaine": str})
    test = pd.read_csv(tmp_path / "data" / "models" / "test.csv", dtype={"semaine": str})
    assert len(train) == 204 * 8 == 1632
    assert len(test) == (52 + 49) * 8 == 808
    assert train["semaine"].min() == "2021-W05" and train["semaine"].max() == "2024-W52"
    assert test["semaine"].min() == "2025-W01" and test["semaine"].max() == "2026-W49"


def test_part_entrainement_journalisee(tmp_path, config):
    preparer(tmp_path)
    sd.executer(config, racine=tmp_path)
    resume = next(e for e in lire_journal(tmp_path) if e["message"] == "découpage chronologique")
    assert resume["part_train"] == pytest.approx(1632 / (1632 + 808), abs=1e-4)
    assert sd.PART_MIN <= resume["part_train"] <= sd.PART_MAX
    assert resume["sans_fuite"] is True and resume["lignes_hors_jeux"] == 0


def test_absence_de_fuite_temporelle_par_dates(config):
    train, test = sd.decouper(table_variables(), "2024-W52", "2025-W01")
    assert max(train["semaine"].map(sd.lundi)) < min(test["semaine"].map(sd.lundi))
    # 2020 compte 53 semaines : 2020-W53 précède 2021-W01 en date
    assert sd.lundi("2020-W53") < sd.lundi("2021-W01")
    fuite = test.head(1).copy()
    with pytest.raises(sd.ErreurDecoupage, match="fuite"):
        sd.verifier_sans_fuite(pd.concat([train, fuite]), test)
    with pytest.raises(sd.ErreurDecoupage, match="strictement"):
        sd.decouper(table_variables(), "2025-W01", "2024-W52")


def test_colonnes_identiques(tmp_path, config):
    preparer(tmp_path)
    sd.executer(config, racine=tmp_path)
    train = pd.read_csv(tmp_path / "data" / "models" / "train.csv", nrows=1)
    test = pd.read_csv(tmp_path / "data" / "models" / "test.csv", nrows=1)
    assert list(train.columns) == list(test.columns) == list(table_variables().columns)


def test_statistiques_et_kolmogorov_smirnov(tmp_path, config):
    preparer(tmp_path, table_variables(decalage_test=800))
    assert sd.executer(config, racine=tmp_path) == 0
    journal = lire_journal(tmp_path)
    stats = {e["variable"]: e for e in journal if e["message"] == "statistiques par jeu"}
    assert set(stats) == set(sd.VARIABLES_SUIVIES)
    train, test = sd.decouper(table_variables(decalage_test=800), "2024-W52", "2025-W01")
    assert stats["pm25_mean"]["moyenne_train"] == pytest.approx(train["pm25_mean"].mean(), abs=1e-3)
    assert stats["no2_mean"]["ecart_type_test"] == pytest.approx(test["no2_mean"].std(), abs=1e-3)
    # le taux d'asthme décalé de 800 en test : distributions différentes, avertissement non bloquant
    assert stats["taux_asthme"]["ks_p"] < 0.05
    alertes = [e for e in journal if e["niveau"] == "WARNING"]
    assert any(e.get("variable") == "taux_asthme" for e in alertes)


def test_entree_absente_ou_incomplete(tmp_path, config):
    assert sd.executer(config, racine=tmp_path) == 1
    with pytest.raises(sd.ErreurDecoupage, match="colonnes absentes"):
        sd.decouper(table_variables().drop(columns="o3_mean"), "2024-W52", "2025-W01")
    with pytest.raises(sd.ErreurDecoupage, match="jeu vide"):
        sd.decouper(table_variables(), "2030-W01", "2030-W02")


def test_main_configuration_invalide(tmp_path):
    assert sd.main(["--config", str(tmp_path / "absente.yaml")]) == 2
