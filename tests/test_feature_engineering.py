"""Tests des variables dérivées (PULMO-017), sur une table fusionnée simulée.

Ce fichier est complété par le ticket PULMO-058.
"""

import copy
import hashlib
import json
import math
import re
import shutil
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.config.load_config import load_config
from src.processing import feature_engineering as fe

DEPARTEMENTS = ["75", "93"]
NB_SEMAINES = 12  # 2021-W01 à 2021-W12
DOC = Path(__file__).resolve().parents[1] / "docs" / "features.md"


def semaine(i: int) -> str:
    annee, numero, _ = (date(2021, 1, 4) + timedelta(weeks=i)).isocalendar()
    return f"{annee}-W{numero:02d}"


def table_fusionnee(nb_semaines=NB_SEMAINES):
    lignes = []
    for d, dep in enumerate(DEPARTEMENTS):
        for i in range(nb_semaines):
            base = 1000 * (d + 1) + i  # valeur distincte par département et semaine
            lignes.append(
                {
                    "departement": dep,
                    "semaine": semaine(i),
                    "taux_asthme": base + 0.5,
                    "pm25_mean": base + 0.1,
                    "no2_mean": base + 0.2,
                    "o3_mean": base + 0.3,
                    "pollen_total": np.nan if i < 6 else base + 0.4,
                    "temperature_mean": base + 0.6,
                    "humidity_mean": base + 0.7,
                    "ira_incidence_regional": base + 0.8,
                    "vacances": i == 3,
                    "ferie": False,
                    "periode_covid": True,
                    "population": 1e6,
                }
            )
    return pd.DataFrame(lignes).sample(frac=1, random_state=0)  # ordre mélangé


def valeur(df, dep, i, colonne):
    return df.loc[(df.departement == dep) & (df.semaine == semaine(i)), colonne].item()


SOURCE = table_fusionnee()


@pytest.fixture
def variables():
    return fe.creer_variables(table_fusionnee())


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine, table=None):
    chemin = racine / "data" / fe.ENTREE_RELATIVE
    chemin.parent.mkdir(parents=True)
    (table if table is not None else table_fusionnee()).to_csv(chemin, index=False)


def test_retards_pollution(variables):
    pollution = [f"{p}_lag{k}" for p in ("pm25", "no2", "o3") for k in range(5)]
    assert len(pollution) == 15 and set(pollution) <= set(variables.columns)
    for dep in DEPARTEMENTS:
        for k in range(5):
            assert valeur(variables, dep, 8, f"pm25_lag{k}") == valeur(
                SOURCE, dep, 8 - k, "pm25_mean"
            )
            assert valeur(variables, dep, 9, f"o3_lag{k}") == pytest.approx(
                1000 * (DEPARTEMENTS.index(dep) + 1) + 9 - k + 0.3
            )


def test_retards_meteo_ira_pollen(variables):
    meteo = [f"{m}_lag{k}" for m in ("temperature", "humidity") for k in range(5)]
    assert len(meteo) == 10 and set(meteo) <= set(variables.columns)
    assert {"ira_lag0", "ira_lag1", "pollen_lag0", "pollen_lag1"} <= set(variables.columns)
    assert "ira_lag2" not in variables.columns and "pollen_lag2" not in variables.columns
    assert valeur(variables, "93", 7, "humidity_lag4") == valeur(SOURCE, "93", 3, "humidity_mean")
    assert valeur(variables, "75", 7, "ira_lag1") == pytest.approx(1006.8)
    assert math.isnan(valeur(variables, "75", 6, "pollen_lag1"))  # pollen absent en semaine 5
    assert valeur(variables, "75", 7, "pollen_lag1") == pytest.approx(1006.4)


def test_retards_autoregressifs_strictement_passes(variables):
    ar = [f"taux_asthme_lag{k}" for k in range(1, 5)]
    assert set(ar) <= set(variables.columns) and "taux_asthme_lag0" not in variables.columns
    for dep in DEPARTEMENTS:
        for i in range(4, NB_SEMAINES):
            assert valeur(variables, dep, i, "taux_asthme_lag1") == valeur(
                SOURCE, dep, i - 1, "taux_asthme"
            )
            assert valeur(variables, dep, i, "taux_asthme_lag4") == valeur(
                SOURCE, dep, i - 4, "taux_asthme"
            )
        assert (variables["taux_asthme_lag1"] != variables["taux_asthme"]).all()


def test_retard_suit_les_semaines_reelles_et_non_les_lignes():
    """Une semaine absente donne un retard vide, pas la valeur de la ligne précédente."""
    table = table_fusionnee()
    table = table[~((table.departement == "75") & (table.semaine == semaine(6)))]
    variables = fe.creer_variables(table)
    assert math.isnan(valeur(variables, "75", 7, "pm25_lag1"))
    assert valeur(variables, "75", 7, "pm25_lag2") == valeur(variables, "75", 5, "pm25_mean")
    assert math.isnan(valeur(variables, "75", 7, "pm25_ma2"))


def test_variables_cycliques(variables):
    numero = variables["semaine"].str[6:].astype(int)
    assert (variables["week_of_year"] == numero).all()
    assert np.allclose(variables["week_of_year_sin"], np.sin(2 * np.pi * numero / 52.18))
    assert np.allclose(variables["week_of_year_cos"], np.cos(2 * np.pi * numero / 52.18))
    assert np.allclose(variables.week_of_year_sin**2 + variables.week_of_year_cos**2, 1.0)
    assert variables.week_of_year_sin.between(-1, 1).all()
    assert variables.week_of_year_cos.between(-1, 1).all()
    retards = [c for c in variables.columns if c.startswith(("pm25_lag", "no2_lag", "o3_lag"))]
    assert (variables[retards].dropna(how="all").fillna(0) >= 0).all().all()


def test_retards_ne_traversent_pas_les_departements(variables):
    assert valeur(variables, "75", 8, "pm25_lag1") == valeur(SOURCE, "75", 7, "pm25_mean")
    assert valeur(variables, "75", 8, "pm25_lag1") != valeur(SOURCE, "93", 7, "pm25_mean")
    assert valeur(variables, "93", 8, "taux_asthme_lag1") == valeur(SOURCE, "93", 7, "taux_asthme")


def test_moyennes_mobiles_arriere(variables):
    noms = [f"{p}_ma{f}" for p in ("pm25", "no2", "o3") for f in (2, 4)]
    assert len(noms) == 6 and set(noms) <= set(variables.columns)
    attendu2 = np.mean([valeur(variables, "75", i, "no2_mean") for i in (8, 7)])
    attendu4 = np.mean([valeur(variables, "75", i, "no2_mean") for i in (8, 7, 6, 5)])
    assert valeur(variables, "75", 8, "no2_ma2") == pytest.approx(attendu2)
    assert valeur(variables, "75", 8, "no2_ma4") == pytest.approx(attendu4)


def test_aucune_fuite_du_futur():
    """Modifier les semaines après t ne change aucune variable dérivée à la semaine t."""
    t = 7
    reference = fe.creer_variables(table_fusionnee())
    modifiee = table_fusionnee()
    futur = modifiee["semaine"] > semaine(t)
    colonnes = [c for c in modifiee.columns if modifiee[c].dtype.kind == "f"]
    modifiee.loc[futur, colonnes] = modifiee.loc[futur, colonnes] * 7 + 123
    apres = fe.creer_variables(modifiee)
    derivees = fe.colonnes_derivees()
    jusqu_a_t = reference["semaine"] <= semaine(t)
    pd.testing.assert_frame_equal(
        reference.loc[jusqu_a_t, derivees].reset_index(drop=True),
        apres.loc[apres["semaine"] <= semaine(t), derivees].reset_index(drop=True),
    )
    assert not reference.loc[~jusqu_a_t, "pm25_lag0"].equals(
        apres.loc[apres["semaine"] > semaine(t), "pm25_lag0"]
    )


def test_quatre_premieres_semaines_supprimees(variables):
    assert len(variables) == len(DEPARTEMENTS) * (NB_SEMAINES - 4)
    assert variables.groupby("departement")["semaine"].min().eq(semaine(4)).all()
    assert variables.equals(variables.sort_values(fe.CLE).reset_index(drop=True))
    derivees = [c for c in fe.colonnes_derivees() if not c.startswith("pollen")]
    assert variables[derivees].notna().all().all()
    assert variables["pollen_lag0"].isna().sum() == len(DEPARTEMENTS) * 2  # non imputé


def test_pipeline_idempotence_et_journal(tmp_path, config, capsys):
    preparer(tmp_path)
    sortie = tmp_path / "data" / fe.SORTIE_RELATIVE
    assert fe.executer(config, racine=tmp_path) == 0
    premier = hashlib.sha256(sortie.read_bytes()).hexdigest()
    assert fe.executer(config, racine=tmp_path) == 0
    assert hashlib.sha256(sortie.read_bytes()).hexdigest() == premier
    df = pd.read_csv(sortie, dtype={"departement": str})
    assert df.shape[1] == 14 + len(fe.colonnes_derivees())
    assert "16 lignes, 56 colonnes" in capsys.readouterr().out
    fin = json.loads((tmp_path / "logs" / fe.JOURNAL_NOM).read_text("utf-8").splitlines()[-1])
    assert fin["lignes_supprimees"] == 8 and "pollen_lag0" in fin["pct_manquant_derivees"]


def test_entrees_invalides(tmp_path, config, capsys):
    assert fe.executer(config, racine=tmp_path) == 1
    assert "introuvable" in capsys.readouterr().err
    preparer(tmp_path, table_fusionnee().drop(columns="o3_mean"))
    assert fe.executer(config, racine=tmp_path) == 1
    assert "o3_mean" in capsys.readouterr().err
    with pytest.raises(fe.ErreurVariables, match="dupliquée"):
        fe.creer_variables(pd.concat([table_fusionnee()] * 2))


def test_documentation_decrit_chaque_colonne(variables):
    texte = DOC.read_text(encoding="utf-8")
    documentees = set(re.findall(r"^\| `([a-z0-9_]+)` \|", texte, flags=re.MULTILINE))
    attendues = set(variables.columns) | {
        "date_complet", "sursaud_cl_age_gene", "z_score", "is_outlier", "is_masked",
        "is_imputed", "pm25_std", "no2_std", "o3_std", "pollen_aulne", "pollen_bouleau",
        "pollen_graminees", "pollen_armoise", "pollen_olivier", "pollen_ambroisie",
        "temperature_std", "humidity_std", "source_ira", "zone_vacances", "annee_population",
    }  # fmt: skip
    assert attendues <= documentees, sorted(attendues - documentees)


def test_nan_et_semaine_manquante_signales(tmp_path, config):
    table = table_fusionnee()
    masque = (table.departement == "75") & (table.semaine == semaine(5))
    table.loc[masque, "pm25_mean"] = np.nan
    table = table[~((table.departement == "75") & (table.semaine == semaine(6)))]
    variables = fe.creer_variables(table)
    assert math.isnan(valeur(variables, "75", 5, "pm25_lag0"))
    assert math.isnan(valeur(variables, "75", 7, "pm25_lag1"))
    preparer(tmp_path, table)
    assert fe.executer(config, racine=tmp_path) == 0
    fin = json.loads((tmp_path / "logs" / fe.JOURNAL_NOM).read_text("utf-8").splitlines()[-1])
    assert "pm25_lag0" in fin["pct_manquant_derivees"]
    assert "pm25_lag1" in fin["pct_manquant_derivees"]


def test_fixture_fusion_duree_et_schema(tmp_path, config):
    source = Path(__file__).parent / "fixtures" / "fusion_tables_sample"
    dossier = tmp_path / "data" / "clean"
    dossier.mkdir(parents=True)
    for fichier in source.glob("*.csv"):
        shutil.copy(fichier, dossier / fichier.name)
    from src.processing import merge_data as md

    assert md.executer(config, racine=tmp_path) == 0
    debut = time.perf_counter()
    assert fe.executer(config, racine=tmp_path) == 0
    assert time.perf_counter() - debut < 5
    df = pd.read_csv(tmp_path / "data" / fe.SORTIE_RELATIVE, dtype={"departement": str})
    assert df.shape[1] >= 50
    assert df.groupby("departement").semaine.min().eq("2024-W05").all()
    assert df.week_of_year_sin.between(-1, 1).all()
    assert df.week_of_year_cos.between(-1, 1).all()
    retards = [c for c in df.columns if c.startswith(("pm25_lag", "no2_lag", "o3_lag"))]
    assert (df[retards].dropna(how="all").fillna(0) >= 0).all().all()
    fin = json.loads((tmp_path / "logs" / fe.JOURNAL_NOM).read_text("utf-8").splitlines()[-1])
    assert fin["lignes_supprimees"] == 8
    assert "pollen_lag0" in fin["pct_manquant_derivees"]


def test_main(monkeypatch, tmp_path, capsys):
    assert fe.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(fe, "executer", lambda config: 0)
    assert fe.main([]) == 0
