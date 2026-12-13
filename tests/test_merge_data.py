"""Tests de la fusion des 9 tables par département et semaine (PULMO-016).

Les tables simulées reprennent les colonnes réelles de data/clean au 12/12/2026.
Ce fichier est complété par le ticket PULMO-058.
"""

import copy
import hashlib
import json
import shutil
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.config.load_config import load_config
from src.processing import merge_data as md

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
SEMAINES = ["2021-W01", "2021-W02", "2021-W03", "2021-W52", "2022-W01"]


def grille(**colonnes):
    lignes = [(s, d) for d in DEPARTEMENTS for s in SEMAINES]
    df = pd.DataFrame(lignes, columns=["semaine", "departement"])
    for nom, valeur in colonnes.items():
        df[nom] = valeur(df) if callable(valeur) else valeur
    return df


def tables():
    return {
        "oscour_clean": grille(
            date_complet="2021-01-04",
            sursaud_cl_age_gene="Tous âges",
            taux_passages_asthme_sau=lambda d: np.arange(len(d)) + 100.0,
            z_score=0.1,
            is_outlier=False,
            is_masked=False,
            is_imputed=False,
        ),
        "pollution_semaine": grille(
            pm25_mean=10.0, no2_mean=20.0, o3_mean=50.0, pm25_std=1.0, no2_std=2.0, o3_std=3.0
        ),
        "pollen_semaine": grille(
            pollen_total=lambda d: np.where(d.semaine >= "2021-W52", 5.0, np.nan),
            pollen_graminees=lambda d: np.where(d.semaine >= "2021-W52", 5.0, np.nan),
        ),
        "meteo_semaine": grille(
            temperature_mean=5.0, temperature_std=1.0, humidity_mean=80.0, humidity_std=4.0
        ),
        "sentinelles_semaine": grille(ira_incidence_regional=98, source="Sentinelles"),
        "vacances_semaine": grille(zone="C", vacances=lambda d: d.semaine == "2021-W52"),
        "feries_semaine": grille(ferie=lambda d: d.semaine == "2022-W01"),
        "covid_semaine": grille(periode_covid=lambda d: d.semaine < "2022-W01"),
        "population_semaine": grille(annee=lambda d: d.semaine.str[:4].astype(int), population=1e6),
    }


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine, modifier=None):
    donnees = tables()
    if modifier:
        modifier(donnees)
    dossier = racine / "data" / "clean"
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, df in donnees.items():
        if df is not None:
            df.to_csv(dossier / f"{nom}.csv", index=False)
    return donnees


def resultat(racine):
    return pd.read_csv(
        racine / "data/merged/data_merged.csv", dtype={"departement": str, "semaine": str}
    )


def journal(racine):
    texte = (racine / "logs" / md.JOURNAL_NOM).read_text(encoding="utf-8")
    return [json.loads(ligne) for ligne in texte.splitlines()]


def test_fusion_des_cles_et_colonnes_canoniques(tmp_path, config, capsys):
    preparer(tmp_path)
    assert md.executer(config, racine=tmp_path) == 0
    df = resultat(tmp_path)
    assert set(md.CANONIQUES) <= set(df.columns) and df.shape[1] >= 20
    assert list(df.columns[:14]) == md.CLE + md.CANONIQUES
    assert "taux_passages_asthme_sau" not in df.columns
    assert {"source_ira", "zone_vacances", "annee_population"} <= set(df.columns)
    assert not df.duplicated(md.CLE).any()
    assert df.equals(df.sort_values(md.CLE).reset_index(drop=True))
    ligne = df[(df.departement == "93") & (df.semaine == "2021-W52")].iloc[0]
    assert ligne.pm25_mean == 10.0 and ligne.pollen_total == 5.0 and bool(ligne.vacances)
    assert bool(ligne.periode_covid) and not bool(ligne.ferie) and ligne.population == 1e6
    assert df.vacances.dtype == bool and df.ferie.sum() == 8
    assert "lignes complètes hors pollen" in capsys.readouterr().out


def test_lignes_oscour_preservees_et_departement_normalise(tmp_path, config):
    def modifier(t):
        t["oscour_clean"] = t["oscour_clean"].iloc[:-3]  # 3 lignes de moins après nettoyage
        # espaces parasites : la clé est relue en chaîne de 2 caractères
        t["pollution_semaine"]["departement"] = " " + t["pollution_semaine"]["departement"]
        t["meteo_semaine"] = t["meteo_semaine"].iloc[:-10]  # couverture partielle

    donnees = preparer(tmp_path, modifier)
    assert md.executer(config, racine=tmp_path) == 0
    df = resultat(tmp_path)
    assert len(df) == len(donnees["oscour_clean"]) == 37
    oscour = donnees["oscour_clean"].sort_values(md.CLE).reset_index(drop=True)
    assert np.allclose(df["taux_asthme"], oscour["taux_passages_asthme_sau"])
    assert df.departement.str.len().eq(2).all()


def test_valeurs_manquantes_conservees_sans_imputation(tmp_path, config):
    def modifier(t):
        t["meteo_semaine"] = t["meteo_semaine"][t["meteo_semaine"].departement != "77"]
        t["pollution_semaine"].loc[0, "pm25_mean"] = np.nan

    preparer(tmp_path, modifier)
    assert md.executer(config, racine=tmp_path) == 0
    df = resultat(tmp_path)
    assert df.loc[df.departement == "77", "temperature_mean"].isna().all()
    assert df["pm25_mean"].isna().sum() == 1
    assert df["pollen_total"].isna().sum() == 8 * 3  # semaines sans pollen gardées vides
    entrees = journal(tmp_path)
    absentes = next(e for e in entrees if e.get("table") == "meteo_semaine")
    assert absentes["niveau"] == "WARNING" and absentes["nombre"] == 5


def test_rapport_de_couverture(tmp_path, config):
    def modifier(t):
        t["meteo_semaine"] = t["meteo_semaine"][t["meteo_semaine"].departement != "77"]

    preparer(tmp_path, modifier)
    assert md.executer(config, racine=tmp_path) == 0
    entrees = journal(tmp_path)
    par_dep = {
        e["departement"]: e for e in entrees if e["message"] == "lignes complètes par département"
    }
    assert set(par_dep) == set(DEPARTEMENTS)
    assert par_dep["75"]["pct_completes_hors_pollen"] == 100.0
    assert par_dep["75"]["pct_completes_avec_pollen"] == 40.0
    assert par_dep["77"]["pct_completes_hors_pollen"] == 0.0
    colonnes = next(e for e in entrees if e["message"] == "valeurs manquantes par colonne (%)")
    assert colonnes["temperature_mean"] == 12.5 and colonnes["pm25_mean"] == 0.0
    assert "pollen_total" not in colonnes
    pollen = next(e for e in entrees if "pollen" in e["message"])
    assert pollen["pct_manquant"]["pollen_total"] == 60.0
    assert pollen["premiere_semaine"] == "2021-W52"
    fin = entrees[-1]
    assert fin["pct_completes_hors_pollen"] == 87.5 and fin["niveau"] == "WARNING"
    assert fin["imputation"] == "aucune"


def test_idempotence(tmp_path, config):
    preparer(tmp_path)
    sortie = tmp_path / "data/merged/data_merged.csv"
    assert md.executer(config, racine=tmp_path) == 0
    premier = hashlib.sha256(sortie.read_bytes()).hexdigest()
    assert md.executer(config, racine=tmp_path) == 0
    assert hashlib.sha256(sortie.read_bytes()).hexdigest() == premier
    assert b"\r\n" not in sortie.read_bytes()


@pytest.mark.parametrize(
    ("modifier", "message"),
    [
        (lambda t: t.update(covid_semaine=None), "introuvable"),
        (lambda t: t.update(feries_semaine=t["feries_semaine"].drop(columns="semaine")), "clé"),
        (
            lambda t: t["vacances_semaine"].loc.__setitem__((0, "semaine"), "2021-1"),
            "format invalide",
        ),
        (
            lambda t: t.update(
                pollution_semaine=pd.concat([t["pollution_semaine"]] * 2, ignore_index=True)
            ),
            "dupliquée",
        ),
        (lambda t: t["meteo_semaine"].__setitem__("pm25_mean", 1.0), "déjà présentes"),
        (
            lambda t: t.update(
                population_semaine=t["population_semaine"].drop(columns="population")
            ),
            "canoniques absentes",
        ),
    ],
)
def test_tables_invalides_refusees(tmp_path, config, capsys, modifier, message):
    preparer(tmp_path, modifier)
    assert md.executer(config, racine=tmp_path) == 1
    assert message in journal(tmp_path)[-1]["erreur"]
    assert "Fusion impossible" in capsys.readouterr().err
    assert not (tmp_path / "data/merged/data_merged.csv").exists()


def test_colonnes_canoniques_exigees():
    principale = pd.DataFrame({"departement": ["75"], "semaine": ["2021-W01"], "x": [1]})
    with pytest.raises(md.ErreurFusion, match="canoniques"):
        md.fusionner(principale, {})


def test_fixtures_neuf_tables(tmp_path, config):
    """Neuf tables de 2024-W01 à 2024-W20 pour le 75 et le 77, fusion en moins de 10 s."""
    source = Path(__file__).parent / "fixtures" / "fusion_tables_sample"
    assert len(list(source.glob("*.csv"))) == 9
    dossier = tmp_path / "data" / "clean"
    dossier.mkdir(parents=True)
    for fichier in source.glob("*.csv"):
        shutil.copy(fichier, dossier / fichier.name)
    debut = time.perf_counter()
    assert md.executer(config, racine=tmp_path) == 0
    assert time.perf_counter() - debut < 10
    df = resultat(tmp_path)
    assert len(df) == 40 and not df.duplicated(md.CLE).any()
    assert set(md.CANONIQUES) <= set(df.columns) and df.shape[1] >= 20
    manquante = df[(df.departement == "77") & (df.semaine == "2024-W10")]
    assert manquante.temperature_mean.isna().all() and manquante.taux_asthme.notna().all()
    assert df.pollen_total.isna().any() and (df.pm25_mean.dropna() >= 0).all()


def test_main(monkeypatch, tmp_path, capsys):
    assert md.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(md, "executer", lambda config: 0)
    assert md.main([]) == 0
