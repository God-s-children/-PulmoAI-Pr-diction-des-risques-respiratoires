"""Tests de src/ingestion/fetch_population.py avec une API Melodi simulée (PULMO-014)."""

import copy
import hashlib
import json
from types import SimpleNamespace

import pandas as pd
import pytest
import requests

from src.config.load_config import load_config
from src.ingestion import fetch_population as fp

POPULATIONS = {  # ordre de grandeur des populations municipales (millions)
    "75": 2.13e6,
    "77": 1.43e6,
    "78": 1.45e6,
    "91": 1.31e6,
    "92": 1.64e6,
    "93": 1.66e6,
    "94": 1.42e6,
    "95": 1.25e6,
}


def reponse_melodi(dep, annees=range(2020, 2027), facteur=1.0, provisoires=(2024, 2025, 2026)):
    """Réponse au format observé de Melodi : dimensions GEO, FREQ, TIME_PERIOD, SEX, AGE,
    mesure OBS_VALUE_NIVEAU, statut OBS_STATUS_FR (D définitif, PROV provisoire)."""
    observations = []
    for annee in annees:
        base = POPULATIONS[dep] * facteur * (1 + 0.003 * (annee - 2020))
        for sexe, part_sexe in (("_T", 1.0), ("F", 0.52), ("M", 0.48)):
            for age, part_age in (("_T", 1.0), ("Y_LT20", 0.25), ("Y_GE60", 0.2)):
                observations.append(
                    {
                        "dimensions": {
                            "GEO": f"2025-DEP-{dep}",
                            "FREQ": "A",
                            "TIME_PERIOD": str(annee),
                            "SEX": sexe,
                            "AGE": age,
                        },
                        "attributes": {"OBS_STATUS_FR": "PROV" if annee in provisoires else "D"},
                        "measures": {
                            "OBS_VALUE_NIVEAU": {"value": round(base * part_sexe * part_age)}
                        },
                    }
                )
    return {"observations": observations, "paging": {"count": len(observations)}}


class Session:
    def __init__(self, fabrique=reponse_melodi, pannes=0, statut=200):
        self.fabrique = fabrique
        self.pannes = pannes
        self.statut = statut
        self.appels = []

    def get(self, url, params=None, timeout=None):
        self.appels.append((url, params))
        if self.pannes:
            self.pannes -= 1
            raise requests.ConnectionError("coupure")
        dep = params["GEO"].split("-")[1]
        donnees = self.fabrique(dep)
        return SimpleNamespace(status_code=self.statut, json=lambda: donnees)


@pytest.fixture
def config():
    c = copy.deepcopy(load_config())
    c["periode"] = {"debut": "2021-W50", "fin": "2023-W02"}
    return c


def lancer(config, tmp_path, session, attentes=None):
    attendre = attentes.append if attentes is not None else (lambda s: None)
    return fp.executer(config, session=session, attendre=attendre, racine=tmp_path)


def journal(tmp_path):
    texte = (tmp_path / "logs/fetch_population.log").read_text(encoding="utf-8")
    return [json.loads(x) for x in texte.splitlines()]


def test_interface_simulee(tmp_path, config):
    session = Session()
    assert lancer(config, tmp_path, session) == 0
    assert len(session.appels) == 8
    url, params = session.appels[0]
    assert url == "https://api.insee.fr/melodi/data/DS_ESTIMATION_POPULATION"
    assert params["GEO"] == "DEP-75"
    annuel = pd.read_csv(
        tmp_path / "data/raw/population_dept_annee.csv", dtype={"departement": str}
    )
    assert list(annuel.columns) == ["departement", "annee", "population", "population_estimee"]
    assert len(annuel) == 56
    # population municipale (PMUN), pas totale
    assert (
        annuel[(annuel.departement == "75") & (annuel.annee == 2020)].population.iloc[0] == 2130000
    )


def test_somme_proche_de_12_millions(tmp_path, config):
    lancer(config, tmp_path, Session())
    totaux = [e for e in journal(tmp_path) if e["message"] == "total de l'Île-de-France"]
    assert len(totaux) == 7 and all(11.5e6 <= e["population"] <= 13e6 for e in totaux)
    assert lancer(config, tmp_path / "bas", Session(lambda d: reponse_melodi(d, facteur=0.5))) == 1
    assert "hors de" in journal(tmp_path / "bas")[-1]["message"]


def test_replication_sur_52_ou_53_semaines(tmp_path, config):
    config["periode"] = {"debut": "2020-W01", "fin": "2026-W53"}
    lancer(config, tmp_path, Session())
    hebdo = pd.read_csv(tmp_path / "data/clean/population_semaine.csv", dtype={"departement": str})
    assert list(hebdo.columns) == ["semaine", "departement", "annee", "population"]
    semaines_par_annee = hebdo[hebdo.departement == "75"].groupby("annee").size().to_dict()
    assert semaines_par_annee == {
        2020: 53,
        2021: 52,
        2022: 52,
        2023: 52,
        2024: 52,
        2025: 52,
        2026: 53,
    }
    assert (hebdo.groupby(["departement", "annee"]).population.nunique() == 1).all()
    moyenne = hebdo.population.sum() / hebdo.semaine.nunique()
    assert 11.5e6 < moyenne < 13e6


def test_complement_des_annees_non_publiees(tmp_path, config):
    lancer(config, tmp_path, Session(lambda d: reponse_melodi(d, annees=(2020, 2021, 2022))))
    annuel = pd.read_csv(
        tmp_path / "data/raw/population_dept_annee.csv", dtype={"departement": str}
    )
    p75 = annuel[annuel.departement == "75"].set_index("annee")
    assert not p75.loc[[2020, 2021, 2022], "population_estimee"].any()
    assert p75.loc[[2023, 2024, 2025, 2026], "population_estimee"].all()
    assert (p75.loc[[2023, 2026], "population"] == p75.loc[2022, "population"]).all()
    fin = journal(tmp_path)[-1]
    assert fin["annees_estimees"] == [2023, 2024, 2025, 2026]
    with pytest.raises(fp.ErreurPopulation, match="antérieure"):
        fp.completer(pd.DataFrame({"annee": [2022], "population": [1.0]}), "75")


def test_idempotence(tmp_path, config):
    empreintes = []
    for _ in range(2):
        lancer(config, tmp_path, Session())
        empreintes.append(
            tuple(
                hashlib.md5((tmp_path / f).read_bytes()).hexdigest()
                for f in ("data/raw/population_dept_annee.csv", "data/clean/population_semaine.csv")
            )
        )
    assert empreintes[0] == empreintes[1]


def test_reprises_et_erreurs_http(tmp_path, config):
    attentes = []
    assert lancer(config, tmp_path, Session(pannes=2), attentes) == 0 and attentes == [4, 8]
    assert lancer(config, tmp_path / "a", Session(statut=404)) == 1
    echec = []
    assert lancer(config, tmp_path / "b", Session(statut=503), echec) == 1
    assert echec == [4, 8, 16, 32]


@pytest.mark.parametrize(
    ("fabrique", "motif"),
    [
        (lambda d: {"observations": []}, "aucune observation pour"),
        (lambda d: reponse_melodi("75"), "GEO=DEP"),  # réponse de Paris pour tous
        (
            lambda d: {
                "observations": [
                    {
                        "dimensions": {"GEO": f"DEP-{d}", "TIME_PERIOD": "2022", "AGE": c},
                        "measures": {"OBS_VALUE": {"value": 1e6}},
                    }
                    for c in ("Y_LT20", "Y_GE60")
                ]
            },
            "sans total",
        ),
    ],
)
def test_reponses_inexploitables(tmp_path, config, fabrique, motif):
    assert lancer(config, tmp_path, Session(fabrique)) == 1
    assert motif in journal(tmp_path)[-1]["erreur"]
    assert list((tmp_path / "data/api_tests").glob("melodi_population_*.json"))


def test_format_observe_populations_de_reference():
    """Format réel du 11/12/2026 (FREQ avant la mesure) : la mesure PMUN est retenue."""
    donnees = {
        "observations": [
            {
                "dimensions": {
                    "GEO": "2025-DEP-75",
                    "FREQ": "A",
                    "TIME_PERIOD": "2023",
                    "POPREF_MEASURE": code,
                },
                "measures": {"OBS_VALUE_NIVEAU": {"value": valeur}},
            }
            for code, valeur in (("PCAP", 4e4), ("PMUN", 2103778.0), ("PTOT", 2.14e6))
        ]
    }
    with pytest.raises(fp.ErreurPopulation, match="POPREF_MEASURE"):
        fp.lire_observations(donnees, "75")  # PCAP, PMUN, PTOT : aucun total ni POP unique


def test_millesimes_geographiques_et_mesure_pop():
    donnees = {
        "observations": [
            {
                "dimensions": {"GEO": "2024-DEP-75", "TIME_PERIOD": "2021", "EP_MEASURE": "POP"},
                "measures": {"OBS_VALUE": {"value": 2.10e6}},
            },
            {
                "dimensions": {"GEO": "2025-DEP-75", "TIME_PERIOD": "2021", "EP_MEASURE": "POP"},
                "measures": {"OBS_VALUE": {"value": 2.11e6}},
            },
            {
                "dimensions": {
                    "GEO": "2025-DEP-75",
                    "TIME_PERIOD": "2021",
                    "EP_MEASURE": "AGE_MOY",
                },
                "measures": {"OBS_VALUE": {"value": 39.5}},
            },
            {
                "dimensions": {"GEO": "2025-DEP-75", "TIME_PERIOD": "2020", "EP_MEASURE": "POP"},
                "measures": {"OBS_VALUE": None},
            },
        ]
    }
    serie = fp.lire_observations(donnees, "75")
    assert serie.to_dict("records") == [{"annee": 2021, "population": 2.11e6, "provisoire": False}]
    assert fp.valeur_mesure({"A": {"value": None}, "B": 5}) == 5.0


def test_pagination(tmp_path, config):
    pages = {
        "p1": {**reponse_melodi("75", annees=range(2020, 2024)), "paging": {"next": "p2"}},
        "p2": reponse_melodi("75", annees=range(2024, 2027)),
    }

    class Paginee(Session):
        def get(self, url, params=None, timeout=None):
            self.appels.append((url, params))
            if url.endswith("p2"):
                donnees = pages["p2"]
            elif params:
                dep = params["GEO"].split("-")[1]
                donnees = pages["p1"] if dep == "75" else reponse_melodi(dep)
            return SimpleNamespace(status_code=200, json=lambda: donnees)

    pages["p1"]["paging"]["next"] = "https://api.insee.fr/melodi/data/x?page=p2"
    session = Paginee()
    assert lancer(config, tmp_path, session) == 0
    assert session.appels[1] == ("https://api.insee.fr/melodi/data/x?page=p2", {})
    annuel = pd.read_csv(
        tmp_path / "data/raw/population_dept_annee.csv", dtype={"departement": str}
    )
    assert sorted(annuel[annuel.departement == "75"].annee) == list(range(2020, 2027))
    assert not annuel.population_estimee[annuel.annee < 2024].any()


def test_main(monkeypatch, tmp_path, capsys):
    assert fp.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(fp, "executer", lambda config: 0)
    assert fp.main([]) == 0


def test_structure_reelle_estimations_de_population():
    """Extrait du format réel de DS_ESTIMATION_POPULATION (Paris, 11/12/2026)."""

    def obs(annee, mesure, sexe, age, valeur, statut="D", ref="_Z", unite="PS"):
        return {
            "attributes": {"OBS_STATUS": "A", "OBS_STATUS_FR": statut},
            "dimensions": {
                "GEO": "2026-DEP-75",
                "SEASONAL_ADJUST": "N",
                "SEX": sexe,
                "FREQ": "A",
                "TIME_PERIOD": str(annee),
                "UNIT_MEASURE": unite,
                "EP_MEASURE": mesure,
                "REF_PERIOD": ref,
                "AGE": age,
            },
            "measures": {"OBS_VALUE_NIVEAU": {"value": valeur}},
        }

    donnees = {
        "observations": [
            obs(2023, "POP_JAN_1ST", "_T", "_T", 2103778.0),
            obs(2023, "POP_JAN_1ST", "F", "_T", 1110000.0),
            obs(2023, "POP_JAN_1ST", "_T", "Y_LT5", 95000.0),
            obs(2026, "POP_JAN_1ST", "_T", "_T", 2047602.0, "PROV"),
            obs(2026, "PT_YGE65_IN_Y20T64", "_T", "_T", 29.78, "PROV", unite="PT"),
            obs(2026, "EVO_POP_REF_PERIOD_RT", "_T", "_T", -0.9, "PROV", "2023T2026", "PT"),
        ]
    }
    serie = fp.lire_observations(donnees, "75")
    assert serie.to_dict("records") == [
        {"annee": 2023, "population": 2103778.0, "provisoire": False},
        {"annee": 2026, "population": 2047602.0, "provisoire": True},
    ]
