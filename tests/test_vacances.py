"""Tests de src/ingestion/fetch_vacances.py avec un export simulé du calendrier scolaire (PULMO-012)."""

import copy
import hashlib
import json
from types import SimpleNamespace

import pandas as pd
import pytest
import requests

from src.config.load_config import load_config
from src.ingestion import fetch_vacances as fv

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
ENTETE = "description;population;start_date;end_date;location;zones;annee_scolaire"


def ligne(description, debut, fin, lieu, zone, population="-"):
    # le portail donne minuit heure de Paris en UTC : la veille à 23 h en hiver
    return f"{description};{population};{debut}T23:00:00+00:00;{fin}T23:00:00+00:00;{lieu};{zone};2023-2024"


def export(lignes_c=None, extra=()):
    lignes = [ENTETE]
    for lieu in ("Paris", "Créteil", "Versailles", "Toulouse"):
        for desc, debut, fin in lignes_c or [
            ("Vacances de Noël", "2023-12-22", "2024-01-07"),  # 23/12 → reprise 08/01
            ("Vacances d'Hiver", "2024-02-09", "2024-02-25"),  # 10/02 → reprise 26/02
        ]:
            lignes.append(ligne(desc, debut, fin, lieu, "Zone C"))
    lignes.append(ligne("Vacances d'Hiver", "2024-02-16", "2024-03-03", "Lyon", "Zone A"))
    lignes.append(ligne("Vacances d'Hiver", "2024-02-23", "2024-03-10", "Lille", "Zone B"))
    lignes.append(ligne("Pont de l'Ascension", "2024-05-08", "2024-05-12", "Paris", "Zone C"))
    lignes.append(ligne("Prérentrée", "2024-01-14", "2024-01-21", "Paris", "Zone C", "Enseignants"))
    lignes += list(extra)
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
        return SimpleNamespace(status_code=statut, content=texte.encode("utf-8"))


@pytest.fixture
def config():
    c = copy.deepcopy(load_config())
    c["periode"] = {"debut": "2023-W50", "fin": "2024-W20"}
    return c


def lancer(config, tmp_path, session, attentes=None):
    attendre = attentes.append if attentes is not None else (lambda s: None)
    return fv.executer(config, session=session, attendre=attendre, racine=tmp_path)


def sortie(tmp_path):
    return pd.read_csv(tmp_path / "data/clean/vacances_semaine.csv", dtype={"departement": str})


def journal(tmp_path):
    texte = (tmp_path / "logs/fetch_vacances.log").read_text(encoding="utf-8")
    return [json.loads(x) for x in texte.splitlines()]


def test_telechargement_du_csv(tmp_path, config):
    session = Session((200, export()))
    assert lancer(config, tmp_path, session) == 0
    assert session.appels[0][0] == fv.URL
    brut = pd.read_csv(tmp_path / "data/raw/vacances_scolaires.csv", dtype=str)
    assert set(brut.zones) == {"Zone A", "Zone B", "Zone C"}
    assert "Vacances de Noël" in set(brut.description)


def test_zone_c_pour_les_8_departements(tmp_path, config):
    lancer(config, tmp_path, Session((200, export())))
    df = sortie(tmp_path)
    assert sorted(df.departement.unique()) == DEPARTEMENTS and (df.zone == "C").all()
    assert len(df) == 8 * 23
    assert (df.groupby("semaine").vacances.nunique() == 1).all()  # varie seulement dans le temps


def test_format_booleen_et_semaines(tmp_path, config):
    lancer(config, tmp_path, Session((200, export())))
    df = sortie(tmp_path)
    assert df.vacances.dtype == bool
    vacances = sorted(df[df.vacances].semaine.unique())
    # Noël : 23/12/2023 au 07/01/2024 ; hiver zone C : 10/02 au 25/02/2024
    assert vacances == ["2023-W52", "2024-W01", "2024-W07", "2024-W08"]
    # le pont de l'Ascension et la prérentrée des enseignants ne comptent pas
    assert not df[df.semaine.isin(["2024-W02", "2024-W19"])].vacances.any()


def test_seuil_de_trois_jours_de_classe():
    jours = fv.jours_de_vacances(
        pd.DataFrame(
            {
                "premier_jour": [pd.Timestamp("2024-04-17").date()],  # mercredi
                "reprise": [pd.Timestamp("2024-04-22").date()],
            }
        )
    )
    hebdo = fv.variable_hebdomadaire(jours, ["2024-W16"], ["75"])
    assert bool(hebdo.vacances.iloc[0])  # mercredi, jeudi, vendredi : 3 jours sur 5
    jours.discard(pd.Timestamp("2024-04-17").date())
    assert not bool(fv.variable_hebdomadaire(jours, ["2024-W16"], ["75"]).vacances.iloc[0])


def test_idempotence(tmp_path, config):
    empreintes = []
    for _ in range(2):
        lancer(config, tmp_path, Session((200, export())))
        empreintes.append(
            tuple(
                hashlib.md5((tmp_path / f).read_bytes()).hexdigest()
                for f in ("data/clean/vacances_semaine.csv", "data/raw/vacances_scolaires.csv")
            )
        )
    assert empreintes[0] == empreintes[1]


def test_reprises_et_erreurs_http(tmp_path, config):
    attentes = []
    session = Session((503, ""), requests.Timeout("lent"), (200, export()))
    assert lancer(config, tmp_path, session, attentes) == 0 and attentes == [4, 8]
    assert lancer(config, tmp_path / "a", Session((404, ""))) == 1
    echec = []
    assert lancer(config, tmp_path / "b", Session((429, "")), echec) == 1
    assert echec == [4, 8, 16, 32]


@pytest.mark.parametrize(
    ("texte", "motif"),
    [
        ("titre;debut\nx;2024-01-01\n", "colonnes non reconnues"),
        (export().replace("Zone C", "Zone A"), "aucune période"),
        (export().replace("2024-01-07T23", "pas une date"), "dates illisibles"),
        (export(lignes_c=[("Vacances de Noël", "2024-01-07", "2023-12-22")]), "reprise précède"),
        (
            export(
                extra=[
                    ligne("Vacances de Noël", "2023-12-15", "2024-01-07", "Versailles", "Zone C")
                ]
            ),
            "calendriers différents",
        ),
    ],
)
def test_calendriers_inexploitables(tmp_path, config, texte, motif):
    assert lancer(config, tmp_path, Session((200, texte))) == 1
    assert motif in journal(tmp_path)[-1]["erreur"]


def test_separateur_virgule_et_sans_academie(tmp_path, config):
    texte = "description,start_date,end_date,zones\nVacances de Noël,2023-12-23,2024-01-08,Zone C\n"
    assert lancer(config, tmp_path, Session((200, texte))) == 0
    df = sortie(tmp_path)
    assert sorted(df[df.vacances].semaine.unique()) == ["2023-W52", "2024-W01"]


def test_main(monkeypatch, tmp_path, capsys):
    assert fv.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(fv, "executer", lambda config: 0)
    assert fv.main([]) == 0


def test_repere_d_un_seul_jour_ignore(tmp_path, config):
    repere = [
        ligne("Début des Vacances d'Été", "2028-07-03", "2028-07-03", lieu, "Zone C")
        for lieu in ("Paris", "Créteil", "Versailles")
    ]
    assert lancer(config, tmp_path, Session((200, export(extra=repere)))) == 0
    entree = next(e for e in journal(tmp_path) if e["message"].startswith("repères"))
    assert entree["reperes"] == ["Début des Vacances d'Été (2028-07-04)"]
