"""Tests du schéma DuckDB (PULMO-018) : tables, types, clés et contraintes."""

import re
from datetime import date
from pathlib import Path

import duckdb
import pytest

from src.db import create_schema as cs

DOC = Path(__file__).resolve().parents[1] / "docs" / "schema_bdd.md"


@pytest.fixture
def base(tmp_path):
    chemin = tmp_path / "pulmoai.duckdb"
    cs.creer_schema(chemin)
    with duckdb.connect(str(chemin)) as connexion:
        yield connexion


def types(connexion, table):
    lignes = connexion.execute(
        "SELECT column_name, data_type FROM information_schema.columns WHERE table_name = ?",
        [table],
    ).fetchall()
    return dict(lignes)


def inserer_oscour(connexion, departement="75", semaine=date(2021, 1, 4), taux=1000.0):
    connexion.execute(
        "INSERT INTO oscour (departement, semaine, semaine_iso, sursaud_cl_age_gene, "
        "taux_passages_asthme_sau, z_score, is_outlier, is_masked, is_imputed) "
        "VALUES (?, ?, '2021-W01', 'Tous âges', ?, 0.1, false, false, false)",
        [departement, semaine, taux],
    )


def test_huit_tables_et_script_rejouable(tmp_path):
    chemin = tmp_path / "base.duckdb"
    assert cs.creer_schema(chemin) == sorted(cs.TABLES)
    assert cs.creer_schema(chemin) == sorted(cs.TABLES)  # IF NOT EXISTS : sans erreur
    assert chemin.stat().st_size < 10 * 1024 * 1024
    texte = cs.SCHEMA.read_text(encoding="utf-8")
    assert len(re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", texte)) == 8


def test_types_des_colonnes(base):
    for table in cs.TABLES:
        colonnes = types(base, table)
        assert colonnes["id"] == "INTEGER"
        assert colonnes["departement"] == "VARCHAR" and colonnes["semaine"] == "DATE"
    assert types(base, "oscour")["taux_passages_asthme_sau"] == "FLOAT"
    assert types(base, "pollution")["pm25_mean"] == "FLOAT"
    assert types(base, "meteo")["temperature_mean"] == "FLOAT"
    assert types(base, "vacances")["vacances"] == "BOOLEAN"
    assert types(base, "covid")["periode_covid"] == "BOOLEAN"
    features = types(base, "features")
    assert len(features) == 78 and features["taux_asthme_lag1"] == "FLOAT"
    assert features["population"] == "INTEGER" and features["ferie"] == "BOOLEAN"
    longueur = base.execute(
        "SELECT character_maximum_length FROM information_schema.columns "
        "WHERE table_name = 'oscour' AND column_name = 'departement'"
    ).fetchone()
    assert longueur[0] in (2, None)  # DuckDB accepte VARCHAR(2) sans imposer la longueur


def test_cle_primaire_attribuee_et_unicite_departement_semaine(base):
    inserer_oscour(base)
    inserer_oscour(base, departement="93")
    assert base.execute("SELECT id FROM oscour ORDER BY id").fetchall() == [(1,), (2,)]
    with pytest.raises(duckdb.ConstraintException):
        inserer_oscour(base)  # même département, même semaine


@pytest.mark.parametrize(
    ("departement", "semaine", "taux"),
    [("13", date(2021, 1, 4), 1.0), ("75", date(2021, 1, 5), 1.0), ("75", date(2021, 1, 4), -1)],
)
def test_contraintes_check(base, departement, semaine, taux):
    """Département hors Île-de-France, date qui n'est pas un lundi, taux négatif : refusés."""
    with pytest.raises(duckdb.ConstraintException):
        inserer_oscour(base, departement, semaine, taux)


def test_cle_etrangere_features_vers_oscour(base):
    requete = (
        "INSERT INTO features (departement, semaine, semaine_iso, taux_asthme, vacances, ferie, "
        "periode_covid, is_outlier, is_masked, is_imputed) "
        "VALUES ('75', DATE '2021-01-04', '2021-W01', 1000, false, false, true, false, false, false)"
    )
    with pytest.raises(duckdb.ConstraintException):
        base.execute(requete)  # pas encore de ligne oscour correspondante
    inserer_oscour(base)
    base.execute(requete)
    assert base.execute("SELECT count(*) FROM features").fetchone() == (1,)


def test_documentation(base):
    texte = DOC.read_text(encoding="utf-8")
    assert len(texte.splitlines()) >= 60 and "erDiagram" in texte
    for table in cs.TABLES:
        assert f"### `{table}`" in texte
        for colonne in types(base, table):
            assert f"`{colonne}`" in texte, (table, colonne)


def test_main(tmp_path, capsys):
    assert cs.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    assert cs.main(["--base", str(tmp_path / "data" / "pulmoai.duckdb")]) == 0
    assert "8 tables" in capsys.readouterr().out
    vide = tmp_path / "vide.sql"
    vide.write_text("SELECT 1;", encoding="utf-8")
    assert cs.creer_schema(tmp_path / "autre.duckdb", vide) == []
