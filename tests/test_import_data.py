"""Tests de l'import des CSV dans DuckDB (PULMO-019), sur des fichiers simulés."""

import copy
import functools
import json

import duckdb
import pandas as pd
import pytest

from src.config.load_config import load_config
from src.db import create_schema as cs
from src.db import import_data as im

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
SEMAINES = ["2020-W53", "2021-W01", "2021-W02", "2021-W03", "2021-W52"]
SANS_SOURCE = {"id", "semaine_iso"}


@functools.cache
def colonnes_schema():
    """Colonnes et types de chaque table, lus dans le schéma réel."""
    with duckdb.connect(":memory:") as connexion:
        connexion.execute(cs.SCHEMA.read_text(encoding="utf-8"))
        return {t: im.colonnes_table(connexion, t) for t in im.SOURCES}


def valeur(colonne, type_, i):
    if type_ == "BOOLEAN":
        return "True" if i % 2 else "False"
    if type_ == "DATE":
        return "2021-01-04"
    if type_ in ("INTEGER", "SMALLINT"):
        return str(2021 if colonne.startswith("annee") else 1 + i % 50)
    if type_ == "FLOAT":
        return "" if colonne.startswith("pollen") and i % 3 == 0 else f"{10 + i * 0.25:.4f}"
    return {"zone": "C", "zone_vacances": "C"}.get(colonne, "Sentinelles")


def table_csv(table, semaines=SEMAINES):
    lignes = []
    for d, dep in enumerate(DEPARTEMENTS):
        for s, semaine in enumerate(semaines):
            i = d * len(semaines) + s
            ligne = {"semaine": semaine, "departement": dep}
            for colonne, type_ in colonnes_schema()[table]:
                if colonne not in SANS_SOURCE | {"semaine", "departement"}:
                    ligne[colonne] = valeur(colonne, type_, i)
            lignes.append(ligne)
    df = pd.DataFrame(lignes)
    if table == "oscour":  # colonnes du fichier absentes de la table : ignorées
        df["date_complet"] = "2021-01-04"
    return df.sample(frac=1, random_state=1)  # ordre quelconque


@pytest.fixture
def config():
    return copy.deepcopy(load_config())


def preparer(racine, config, modifier=None):
    tables = {t: table_csv(t) for t in im.SOURCES}
    if modifier:
        modifier(tables)
    for table, df in tables.items():
        chemin = im.chemin_source(racine, config, table)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        if df is not None:
            df.to_csv(chemin, index=False, lineterminator="\n")
    return tables


def contenu(base):
    with duckdb.connect(str(base), read_only=True) as connexion:
        return {
            t: connexion.execute(f"SELECT * FROM {t} ORDER BY id").fetchall() for t in im.SOURCES
        }


def journal(racine):
    texte = (racine / "logs" / im.JOURNAL_NOM).read_text(encoding="utf-8")
    return [json.loads(ligne) for ligne in texte.splitlines()]


def test_import_reussi_et_types(tmp_path, config, capsys):
    preparer(tmp_path, config)
    assert im.executer(config, racine=tmp_path) == 0
    base = tmp_path / config["chemins"]["database"]
    assert base.stat().st_size < 500 * 1024**2
    assert not base.with_name(base.name + ".tmp").exists()
    with duckdb.connect(str(base), read_only=True) as connexion:
        premiere = connexion.execute(
            "SELECT id, departement, semaine, semaine_iso, vacances FROM vacances ORDER BY id"
        ).fetchone()
        assert premiere[:4] == (1, "75", pd.Timestamp("2020-12-28").date(), "2020-W53")
        lundis = connexion.execute(
            "SELECT semaine_iso, semaine FROM oscour WHERE departement = '93' ORDER BY semaine"
        ).fetchall()
        assert [str(d) for _, d in lundis] == [
            "2020-12-28", "2021-01-04", "2021-01-11", "2021-01-18", "2021-12-27"
        ]  # fmt: skip
        assert (
            connexion.execute(
                "SELECT count(*) FROM features WHERE pollen_total IS NULL"
            ).fetchone()[0]
            > 0
        )
        assert connexion.execute("SELECT bool_or(ferie) FROM feries").fetchone() == (True,)
    assert "features" in capsys.readouterr().out


def test_nombres_de_lignes_et_journal(tmp_path, config):
    preparer(tmp_path, config)
    assert im.executer(config, racine=tmp_path) == 0
    entrees = [e for e in journal(tmp_path) if e["message"] == "table importée"]
    assert [e["table"] for e in entrees] == list(im.SOURCES)
    for e in entrees:
        assert e["lignes_importees"] == e["lignes_fichier_wc"] == 40 and e["ecart_pct"] == 0
    fin = journal(tmp_path)[-1]
    assert fin["message"] == "fin de l'import" and fin["tables"] == 8 and fin["lignes"] == 320


def test_integrite_des_departements(tmp_path, config):
    def sans_zero(tables):  # « 75 » écrit avec des espaces : relu en code à 2 caractères
        tables["features"]["departement"] = " " + tables["features"]["departement"] + " "

    preparer(tmp_path, config, sans_zero)
    assert im.executer(config, racine=tmp_path) == 0
    with duckdb.connect(str(tmp_path / config["chemins"]["database"]), read_only=True) as c:
        departements = c.execute("SELECT DISTINCT departement FROM features ORDER BY 1").fetchall()
        assert [d for (d,) in departements] == DEPARTEMENTS
        orphelines = c.execute(
            "SELECT count(*) FROM features f ANTI JOIN oscour o USING (departement, semaine)"
        ).fetchone()
        assert orphelines == (0,)


def test_idempotence(tmp_path, config):
    preparer(tmp_path, config)
    base = tmp_path / config["chemins"]["database"]
    assert im.executer(config, racine=tmp_path) == 0
    premier = contenu(base)
    assert im.executer(config, racine=tmp_path) == 0
    assert contenu(base) == premier  # mêmes lignes et mêmes id


def test_echec_laisse_la_base_intacte(tmp_path, config, monkeypatch, capsys):
    preparer(tmp_path, config)
    base = tmp_path / config["chemins"]["database"]
    assert im.executer(config, racine=tmp_path) == 0
    avant = contenu(base)
    monkeypatch.setattr(im, "lignes_fichier", lambda chemin: 100)  # écart de 60 %
    assert im.executer(config, racine=tmp_path) == 1
    assert "import annulé" in journal(tmp_path)[-1]["message"]
    assert "Import annulé" in capsys.readouterr().err
    assert contenu(base) == avant
    assert not base.with_name(base.name + ".tmp").exists()


@pytest.mark.parametrize(
    ("modifier", "message"),
    [
        (lambda t: t.update(meteo=None), "introuvables"),
        (lambda t: t.update(pollution=t["pollution"].drop(columns="no2_mean")), "no2_mean"),
        (
            lambda t: t.update(feries=pd.concat([t["feries"], t["feries"].head(1)])),
            "Constraint",
        ),
        (lambda t: t["features"].__setitem__("departement", "13"), "Constraint"),
    ],
)
def test_fichiers_invalides(tmp_path, config, modifier, message):
    preparer(tmp_path, config, modifier)
    assert im.executer(config, racine=tmp_path) == 1
    assert message in journal(tmp_path)[-1]["erreur"]
    assert not (tmp_path / config["chemins"]["database"]).exists()


def test_lignes_fichier(tmp_path):
    chemin = tmp_path / "a.csv"
    chemin.write_text("x\n1\n2\n", encoding="utf-8")
    assert im.lignes_fichier(chemin) == 2
    chemin.write_text("", encoding="utf-8")
    assert im.lignes_fichier(chemin) == 0


def test_main(monkeypatch, tmp_path, capsys):
    assert im.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(im, "executer", lambda config: 0)
    assert im.main([]) == 0
