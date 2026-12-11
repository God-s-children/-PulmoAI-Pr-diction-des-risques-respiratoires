"""Tests de src/ingestion/fetch_sentinelles.py avec une API Sentiweb simulée (PULMO-011)."""

import copy
import hashlib
import json
from datetime import date, timedelta
from types import SimpleNamespace

import pandas as pd
import pytest
import requests

from src.config.load_config import load_config
from src.ingestion import fetch_sentinelles as fs

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
ENTETE = "week,indicator,inc,inc_low,inc_up,inc100,inc100_low,inc100_up,geo_insee,geo_name"


def csv_sentiweb(nb_semaines=10, retirer=(), valeurs=None):
    """CSV au format Sentiweb : commentaire, en-tête, semaines décroissantes, 2 régions."""
    lignes = ["# Réseau Sentinelles, INSERM, Sorbonne Université - inc-25-RDD", ENTETE]
    for i in reversed(range(nb_semaines)):
        annee, numero, _ = (date(2021, 1, 4) + timedelta(weeks=i)).isocalendar()
        if i in retirer:
            continue
        for code, nom, base in (("11", "ILE-DE-FRANCE", 300), ("84", "AUVERGNE-RHONE-ALPES", 200)):
            inc100 = base + 10 * i if valeurs is None or i not in valeurs else valeurs[i]
            lignes.append(f"{annee}{numero:02d},25,1000,900,1100,{inc100},0,0,{code},{nom}")
    return "\n".join(lignes) + "\n"


class Session:
    def __init__(self, *reponses):
        self.reponses = list(reponses)
        self.appels = []

    def get(self, url, params=None, timeout=None):
        self.appels.append((url, params))
        reponse = self.reponses.pop(0) if len(self.reponses) > 1 else self.reponses[0]
        if isinstance(reponse, Exception):
            raise reponse
        statut, texte = reponse
        return SimpleNamespace(
            status_code=statut,
            content=texte.encode("utf-8"),
            headers={"X-RateLimit-Remaining": "59", "Content-Type": "text/csv"},
        )


@pytest.fixture
def config():
    c = copy.deepcopy(load_config())
    c["periode"] = {"debut": "2021-W01", "fin": "2021-W10"}
    return c


def lancer(config, tmp_path, session, attentes=None):
    attendre = attentes.append if attentes is not None else lambda s: None
    return fs.executer(config, session=session, attendre=attendre, racine=tmp_path)


def sortie(tmp_path):
    return pd.read_csv(tmp_path / "data/clean/sentinelles_semaine.csv", dtype={"departement": str})


def journal(tmp_path):
    texte = (tmp_path / "logs/fetch_sentinelles.log").read_text(encoding="utf-8")
    return [json.loads(ligne) for ligne in texte.splitlines()]


def test_interface_simulee(tmp_path, config):
    session = Session((200, csv_sentiweb()))
    assert lancer(config, tmp_path, session) == 0
    url, params = session.appels[0]
    assert url == "https://www.sentiweb.fr/api/v1/datasets/rest/dataset"
    assert params == {"id": "inc-25-RDD", "span": "all", "$format": "csv"}
    df = sortie(tmp_path)
    assert list(df.columns) == fs.COLONNES
    assert set(df.source) == {"Sentinelles"}
    assert df.semaine.iloc[0] == "2021-W01" and df.semaine.str.match(r"^\d{4}-W\d{2}$").all()
    brut = pd.read_csv(tmp_path / "data/raw/sentinelles/inc-25-RDD-idf.csv", dtype=str)
    assert set(brut.geo_insee) == {"11"} and len(brut) == 10


def test_replication_sur_les_departements(tmp_path, config):
    lancer(config, tmp_path, Session((200, csv_sentiweb())))
    df = sortie(tmp_path)
    assert len(df) == 8 * 10 and sorted(df.departement.unique()) == DEPARTEMENTS
    par_semaine = df.groupby("semaine").ira_incidence_regional.nunique()
    assert (par_semaine == 1).all()  # même valeur régionale pour les 8 départements
    assert df[df.semaine == "2021-W03"].ira_incidence_regional.iloc[0] == 320.0  # IDF, pas 84


def test_valeurs_manquantes(tmp_path, config):
    texte = csv_sentiweb(retirer={4}, valeurs={7: "-"})
    assert lancer(config, tmp_path, Session((200, texte))) == 0
    df = sortie(tmp_path)
    vides = sorted(df.loc[df.ira_incidence_regional.isna(), "semaine"].unique())
    assert vides == ["2021-W05", "2021-W08"] and len(df) == 80
    fin = journal(tmp_path)[-1]
    assert fin["part_manquante"] == pytest.approx(16 / (80 * 2))
    assert fin["semaines_sans_valeur"] == vides


def test_incidences_positives_ou_nulles(tmp_path, config):
    lancer(config, tmp_path, Session((200, csv_sentiweb(valeurs={2: 0}))))
    assert sortie(tmp_path).ira_incidence_regional.min() == 0
    assert lancer(config, tmp_path / "neg", Session((200, csv_sentiweb(valeurs={2: -5})))) == 1
    assert "négative" in journal(tmp_path / "neg")[-1]["erreur"]


def test_idempotence(tmp_path, config):
    empreintes = []
    for texte in (csv_sentiweb(), csv_sentiweb()):
        lancer(config, tmp_path, Session((200, texte)))
        empreintes.append(
            hashlib.md5((tmp_path / "data/clean/sentinelles_semaine.csv").read_bytes()).hexdigest()
        )
    assert empreintes[0] == empreintes[1]


def test_reprises_429_et_reseau(tmp_path, config):
    attentes = []
    session = Session((429, ""), requests.ConnectionError("coupure"), (200, csv_sentiweb()))
    assert lancer(config, tmp_path, session, attentes) == 0
    assert attentes == [4, 8]
    assert any(e.get("statut_http") == 429 for e in journal(tmp_path))
    echec = []
    assert lancer(config, tmp_path / "x", Session((503, "")), echec) == 1
    assert echec == [4, 8, 16, 32]
    assert lancer(config, tmp_path / "y", Session((404, ""))) == 1


@pytest.mark.parametrize(
    ("texte", "motif"),
    [
        ("# commentaire seul\n", "vide"),
        ("week,inc\n202101,3\n", "colonnes absentes"),
        (csv_sentiweb().replace(",11,", ",93,"), "région 11"),
        (csv_sentiweb().replace("202103,", "2021-3,", 1), "AAAASS"),
        (csv_sentiweb().replace("202103,", "202199,", 1), "semaine invalide"),
        (csv_sentiweb() + "202101,25,1,1,1,5,0,0,11,ILE-DE-FRANCE\n", "même semaine"),
    ],
)
def test_fichiers_inexploitables(tmp_path, config, texte, motif):
    assert lancer(config, tmp_path, Session((200, texte))) == 1
    assert motif in journal(tmp_path)[-1]["erreur"]


def test_periode_limitee_a_la_configuration(tmp_path, config):
    config["periode"] = {"debut": "2021-W03", "fin": "2021-W06"}
    lancer(config, tmp_path, Session((200, csv_sentiweb())))
    df = sortie(tmp_path)
    assert sorted(df.semaine.unique()) == ["2021-W03", "2021-W04", "2021-W05", "2021-W06"]


def test_main(monkeypatch, tmp_path, capsys):
    assert fs.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(fs, "executer", lambda config: 0)
    assert fs.main([]) == 0
