"""Tests de l'export des données du DLNM par département (PULMO-025)."""

import copy
import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from src.config.load_config import load_config
from src.models import prepare_dlnm_data as pd_dlnm

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
SEMAINES = pd_dlnm.semaines_entre("2021-W50", "2022-W06")  # passage d'année


def table_fusionnee(retirer=()):
    lignes = []
    for d, dep in enumerate(DEPARTEMENTS):
        for s, semaine in enumerate(SEMAINES):
            if (dep, semaine) in retirer:
                continue
            lignes.append(
                {
                    "departement": dep,
                    "semaine": semaine,
                    "taux_asthme": 1000.0 + 10 * d + s,
                    "pm25_mean": 9.5,
                    "no2_mean": 20.25,
                    "o3_mean": 50.0,
                    "pollen_total": np.nan if s < 3 else 4.0,
                    "temperature_mean": 5.0,
                    "humidity_mean": 80.0,
                    "ira_incidence_regional": 100 + s,
                    "vacances": s == 1,
                    "ferie": s == 2,
                    "periode_covid": semaine < "2022-W01",
                    "population": 2_000_000,
                    "date_complet": "2021-12-13",
                    "z_score": 0.1,
                }
            )
    return pd.DataFrame(lignes).sample(frac=1, random_state=0)


@pytest.fixture
def config():
    c = copy.deepcopy(load_config())
    c["periode"] = {"debut": SEMAINES[0], "fin": SEMAINES[-1]}
    return c


def preparer(racine, table=None):
    chemin = racine / "data" / pd_dlnm.ENTREE_RELATIVE
    chemin.parent.mkdir(parents=True, exist_ok=True)
    (table if table is not None else table_fusionnee()).to_csv(chemin, index=False)


def lire(racine, dep):
    return pd.read_csv(racine / "data" / "dlnm" / f"dept_{dep}.csv")


def journal(racine):
    texte = (racine / "logs" / pd_dlnm.JOURNAL_NOM).read_text(encoding="utf-8")
    return [json.loads(ligne) for ligne in texte.splitlines()]


def test_huit_fichiers_et_colonnes(tmp_path, config, capsys):
    preparer(tmp_path)
    assert pd_dlnm.executer(config, racine=tmp_path) == 0
    fichiers = sorted((tmp_path / "data" / "dlnm").glob("dept_*.csv"))
    assert [f.name for f in fichiers] == [f"dept_{d}.csv" for d in DEPARTEMENTS]
    df = lire(tmp_path, "93")
    assert list(df.columns) == pd_dlnm.COLONNES and df.shape[1] == 15
    assert not any("lag" in c and c != "ira_lag0" for c in df.columns)  # retards construits en R
    assert df.taux_asthme.iloc[0] == 1050.0 and df.ira_lag0.tolist() == [
        100 + s for s in range(len(SEMAINES))
    ]
    assert df.week_of_year.tolist() == [50, 51, 52, 1, 2, 3, 4, 5, 6]
    assert "8 fichiers" in capsys.readouterr().out


def test_format_lisible_par_r(tmp_path, config):
    preparer(tmp_path)
    assert pd_dlnm.executer(config, racine=tmp_path) == 0
    texte = (tmp_path / "data" / "dlnm" / "dept_75.csv").read_text(encoding="utf-8")
    entete, premiere = texte.splitlines()[:2]
    assert entete == ",".join(pd_dlnm.COLONNES)
    assert ",NA," in premiere and "TRUE" in texte and "FALSE" in texte and "\r" not in texte
    df = lire(tmp_path, "75")
    assert df.vacances.dtype == bool and df.vacances.sum() == 1


def test_sequence_sans_trou_semaine_absente_inseree(tmp_path, config):
    preparer(tmp_path, table_fusionnee(retirer={("77", SEMAINES[4])}))
    assert pd_dlnm.executer(config, racine=tmp_path) == 0
    df = lire(tmp_path, "77")
    assert len(df) == len(SEMAINES) and df.semaine.tolist() == SEMAINES
    assert (df.time.diff().dropna() == 1).all() and df.time.iloc[0] == 1
    assert df.loc[4, ["taux_asthme", "pm25_mean", "vacances"]].isna().all()
    assert df.loc[4, "week_of_year"] == int(SEMAINES[4][6:])
    entree = next(e for e in journal(tmp_path) if e.get("departement") == "77")
    assert entree["semaines_sans_taux"] == 1


def test_valeurs_manquantes_hors_pollen(tmp_path, config):
    preparer(tmp_path, table_fusionnee(retirer={("91", SEMAINES[0]), ("91", SEMAINES[1])}))
    assert pd_dlnm.executer(config, racine=tmp_path) == 0
    entrees = {e["departement"]: e for e in journal(tmp_path) if "departement" in e}
    assert entrees["75"]["part_manquante_hors_pollen"] == 0 and entrees["75"]["niveau"] == "INFO"
    assert entrees["75"]["part_sans_pollen"] == pytest.approx(3 / 9, abs=1e-4)
    # 2 semaines insérées sur 9 : 11 valeurs manquantes chacune sur 14 colonnes hors pollen
    # (semaine, time et week_of_year restent remplis)
    assert entrees["91"]["part_manquante_hors_pollen"] == pytest.approx(2 * 11 / (9 * 14), abs=1e-4)
    assert entrees["91"]["niveau"] == "WARNING"
    assert pd_dlnm.part_manquante(lire(tmp_path, "75")) < 0.05
    doc = (tmp_path / "data" / "dlnm" / "README_dlnm_data.md").read_text(encoding="utf-8")
    assert "log(taux_asthme + 1)" in doc
    assert all(f"| `{c}` |" in doc for c in pd_dlnm.COLONNES)


def test_idempotence(tmp_path, config):
    preparer(tmp_path)
    assert pd_dlnm.executer(config, racine=tmp_path) == 0
    dossier = tmp_path / "data" / "dlnm"
    avant = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in dossier.iterdir()}
    assert pd_dlnm.executer(config, racine=tmp_path) == 0
    assert {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in dossier.iterdir()} == avant


def test_entrees_invalides(tmp_path, config, capsys):
    assert pd_dlnm.executer(config, racine=tmp_path) == 1
    assert "introuvable" in capsys.readouterr().err
    preparer(tmp_path, table_fusionnee().drop(columns="o3_mean"))
    assert pd_dlnm.executer(config, racine=tmp_path) == 1
    assert "o3_mean" in journal(tmp_path)[-1]["erreur"]
    preparer(tmp_path, pd.concat([table_fusionnee(), table_fusionnee().head(1)]))
    assert pd_dlnm.executer(config, racine=tmp_path) == 1
    assert "dupliquée" in capsys.readouterr().err


def test_main(monkeypatch, tmp_path, capsys):
    assert pd_dlnm.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(pd_dlnm, "executer", lambda config: 0)
    assert pd_dlnm.main([]) == 0
