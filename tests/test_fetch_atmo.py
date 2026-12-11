"""Tests de src/ingestion/fetch_atmo.py avec un client CAMS simulé (PULMO-009).

Les fichiers simulés reproduisent les formats réels observés le 10/12/2026 :
- réanalyse : variables no2, o3, pm2p5 (time, lat, lon), time en dates horaires ;
- analyses : variables no2_conc… (time, level, latitude, longitude), time en heures
  écoulées depuis la date de l'attribut ANALYSIS, latitudes décroissantes.
"""

import copy
import hashlib
import json
import zipfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from src.config.load_config import load_config
from src.ingestion import fetch_atmo as fa

LATS = np.round(np.arange(48.15, 48.4, 0.1), 2)  # 3 mailles (12 en réalité)
LONS = np.round(np.arange(1.45, 1.8, 0.1), 2)  # 4 mailles (22 en réalité)
NOMS_REANALYSE = {"nitrogen_dioxide": "no2", "ozone": "o3", "particulate_matter_2.5um": "pm2p5"}
VALEURS = {"no2": 20.0, "o3": 50.0, "pm2p5": 10.0}


def ecrire_zip(cible, datasets):
    dossier = cible.parent / (cible.stem + "_nc")
    dossier.mkdir()
    with zipfile.ZipFile(cible, "w") as archive:
        for nom, ds in datasets.items():
            ds.to_netcdf(dossier / nom)
            archive.write(dossier / nom, nom)


def reanalyse(requete, cible):
    annee = int(requete["year"][0])
    datasets = {}
    for variable in requete["variable"]:
        court = NOMS_REANALYSE[variable]
        for mois in requete["month"]:
            debut = pd.Timestamp(f"{annee}-{mois}-01")
            heures = pd.date_range(
                debut, debut + pd.offsets.MonthEnd(1) + pd.Timedelta(hours=23), freq="h"
            )
            donnees = np.full((len(heures), len(LATS), len(LONS)), VALEURS[court])
            donnees += (heures.hour.to_numpy() % 2)[:, None, None]  # moyenne journalière +0,5
            ds = xr.Dataset(
                {court: (("time", "lat", "lon"), donnees, {"units": "µg/m3"})},
                coords={"time": heures, "lat": LATS, "lon": LONS},
            )
            datasets[f"cams.eaq.vra.ENSa.{court}.l0.{annee}-{mois}.nc"] = ds
    ecrire_zip(cible, datasets)


def analyse(requete, cible, heures_par_jour=24):
    debut, fin = (date.fromisoformat(d) for d in requete["date"][0].split("/"))
    nb_jours = (fin - debut).days + 1
    heures = np.array(
        [24 * j + h for j in range(nb_jours) for h in range(heures_par_jour)], dtype="float32"
    )
    datasets = {}
    for variable in requete["variable"]:
        court = NOMS_REANALYSE[variable]
        donnees = np.full((len(heures), 1, len(LATS), len(LONS)), VALEURS[court] + 1.0)
        ds = xr.Dataset(
            {f"{court}_conc": (("time", "level", "latitude", "longitude"), donnees)},
            coords={
                "time": heures,
                "level": [0.0],
                "latitude": LATS[::-1].astype("float32"),
                "longitude": LONS.astype("float32"),
            },
            attrs={"ANALYSIS": f"Europe, {debut:%Y%m%d}-{fin:%Y%m%d}+[0H_23H]"},
        )
        datasets[f"{court}_ANALYSIS.nc"] = ds
    ecrire_zip(cible, datasets)


class ErreurHttp(Exception):
    def __init__(self, statut, message=""):
        super().__init__(f"{statut} Client Error {message}")
        self.response = SimpleNamespace(status_code=statut)


TROP_GRANDE = "cost limits exceeded\nYour request is too large, please reduce your selection."


class Client:
    """Client CAMS simulé : validated jusqu'à 2024, interim 2025, analyses ensuite."""

    def __init__(self, derniere_validee=2024, pannes=0, heures_par_jour=24, cout_max=10**6):
        self.appels = []
        self.refus = 0
        self.cout_max = cout_max
        self.derniere_validee = derniere_validee
        self.pannes = pannes
        self.heures_par_jour = heures_par_jour

    def retrieve(self, jeu, requete, cible):
        source = requete["type"][0]
        self.appels.append((jeu, source, requete.get("year", requete.get("date"))))
        if self.pannes:
            self.pannes -= 1
            raise ErreurHttp(503)
        from pathlib import Path

        cible = Path(cible)
        if jeu == fa.JEU_REANALYSE:
            cout = len(requete["variable"]) * len(requete["month"])
        else:
            debut, fin = (date.fromisoformat(d) for d in requete["date"][0].split("/"))
            cout = len(requete["variable"]) * ((fin - debut).days + 1) / 30
        if cout > self.cout_max:
            self.refus += 1
            raise ErreurHttp(403, TROP_GRANDE)
        if jeu == fa.JEU_REANALYSE:
            annee = int(requete["year"][0])
            disponible = (
                annee <= self.derniere_validee
                if source == "validated_reanalysis"
                else annee == self.derniere_validee + 1
            )
            if not disponible:
                raise ErreurHttp(400)
            reanalyse(requete, cible)
        else:
            analyse(requete, cible, self.heures_par_jour)


@pytest.fixture
def config():
    c = copy.deepcopy(load_config())
    c["periode"] = {"debut": "2024-W52", "fin": "2026-W02"}
    return c


class Session:
    def __init__(self):
        self.appels = 0

    def get(self, url, timeout=None):
        self.appels += 1
        return SimpleNamespace(
            content=b'{"type": "FeatureCollection", "features": []}', raise_for_status=lambda: None
        )


def lancer(config, tmp_path, client, aujourd_hui=date(2026, 1, 20), **kwargs):
    return fa.executer(
        config,
        client=client,
        aujourd_hui=aujourd_hui,
        attendre=lambda s: None,
        racine=tmp_path,
        session=Session(),
        **kwargs,
    )


def lire_sortie(tmp_path):
    return pd.read_csv(tmp_path / "data/raw/pollution/cams_idf_journalier.csv", dtype={"date": str})


def journal(tmp_path):
    texte = (tmp_path / "logs/fetch_atmo.log").read_text(encoding="utf-8")
    return [json.loads(ligne) for ligne in texte.splitlines()]


def test_periodes_annees_puis_trimestres():
    blocs = fa.periodes(date(2024, 12, 23), date(2026, 5, 10), 2025)
    assert [b.nom for b in blocs] == ["2024", "2025", "2026-T1", "2026-T2"]
    assert blocs[0].debut == date(2024, 12, 23) and blocs[1].fin == date(2025, 12, 31)
    assert (blocs[2].debut, blocs[2].fin) == (date(2026, 1, 1), date(2026, 3, 31))
    assert blocs[3].fin == date(2026, 5, 10)
    t4 = fa.periodes(date(2026, 10, 1), date(2026, 12, 31), 2025)[0]
    assert (t4.nom, t4.fin) == ("2026-T4", date(2026, 12, 31))


def test_interface_simulee_pipeline(tmp_path, config):
    client = Client()
    assert lancer(config, tmp_path, client) == 0
    df = lire_sortie(tmp_path)
    assert list(df.columns) == fa.COLONNES
    assert set(df.polluant) == {"pm25", "no2", "o3"}
    assert df[["lat", "lon"]].drop_duplicates().shape[0] == len(LATS) * len(LONS)
    assert df.date.min() == "2024-12-23" and df.date.max() == "2026-01-11"
    sources = df.groupby("source").date.agg(["min", "max"])
    assert sources.loc["validated_reanalysis", "max"] == "2024-12-31"
    assert sources.loc["interim_reanalysis"].tolist() == ["2025-01-01", "2025-12-31"]
    assert sources.loc["analysis", "min"] == "2026-01-01"
    # réanalyse : moyenne des heures 20 et 21 → 20,5 ; analyses : 21
    no2 = df[df.polluant == "no2"].set_index("source").valeur
    assert no2.loc["validated_reanalysis"].eq(20.5).all() and no2.loc["analysis"].eq(21.0).all()
    assert (tmp_path / "data/raw/geo/departements-1000m.geojson").is_file()


def test_repli_validee_vers_intermediaire_journalise(tmp_path, config):
    client = Client()
    lancer(config, tmp_path, client)
    assert ("cams-europe-air-quality-reanalyses", "validated_reanalysis", ["2025"]) in client.appels
    replis = [e for e in journal(tmp_path) if e["message"].startswith("produit indisponible")]
    assert [r["periode"] for r in replis] == ["2025"]


def test_repli_vers_analyses_si_aucune_reanalyse(tmp_path, config):
    client = Client(derniere_validee=2023)  # ni validée 2024+, ni intermédiaire 2025
    assert lancer(config, tmp_path, client) == 0
    df = lire_sortie(tmp_path)
    assert set(df[df.date.str.startswith("2025")].source) == {"analysis"}


def test_reprise_apres_erreur_serveur(tmp_path, config):
    attentes = []
    client = Client(pannes=2)
    assert (
        fa.executer(
            config,
            client=client,
            aujourd_hui=date(2026, 1, 20),
            attendre=attentes.append,
            racine=tmp_path,
            session=Session(),
        )
        == 0
    )
    assert attentes == [4, 8]


def test_decoupage_si_requete_trop_grande(tmp_path, config):
    client = Client(cout_max=2)  # au plus 2 polluant-mois par requête, comme l'ADS
    assert lancer(config, tmp_path, client) == 0
    entrees = journal(tmp_path)
    assert any(e["message"].startswith("requête trop grande") for e in entrees)
    reussies = [e for e in entrees if e["message"] == "période téléchargée"]
    assert {e["periode"]: e["requetes"] for e in reussies}[
        "2025"
    ] == 24  # 3 polluants × (12 → 6 → 3 → 1 + 2) = 3 × 8
    df = lire_sortie(tmp_path)
    assert (
        df.groupby(["polluant", "source"]).date.nunique().loc[("o3", "interim_reanalysis")] == 365
    )
    reference = Client()
    lancer(config, tmp_path / "ref", reference)
    assert lire_sortie(tmp_path / "ref").equals(df)


def test_decouper():
    requete = {"variable": ["a", "b"], "month": ["01", "02", "03"]}
    assert [r["variable"] for r in fa.decouper(requete)] == [["a"], ["b"]]
    assert [r["month"] for r in fa.decouper({**requete, "variable": ["a"]})] == [
        ["01"],
        ["02", "03"],
    ]
    jours = {"variable": ["a"], "date": ["2026-01-01/2026-01-10"]}
    assert [r["date"] for r in fa.decouper(jours)] == [
        ["2026-01-01/2026-01-05"],
        ["2026-01-06/2026-01-10"],
    ]
    assert fa.decouper({"variable": ["a"], "month": ["01"]}) == []
    assert fa.decouper({"variable": ["a"], "date": ["2026-01-01/2026-01-01"]}) == []


def test_reprise_apres_interruption(tmp_path, config):
    class Interrompu(Client):
        def __init__(self, reussites):
            super().__init__(cout_max=1)
            self.reussites = reussites

        def retrieve(self, jeu, requete, cible):
            if self.reussites == 0:
                raise KeyboardInterrupt
            super().retrieve(jeu, requete, cible)
            if Path(cible).exists():
                self.reussites -= 1

    with pytest.raises(KeyboardInterrupt):
        lancer(config, tmp_path, Interrompu(reussites=5))
    morceaux = tmp_path / "data/raw/pollution/cams/morceaux"
    assert len(list(morceaux.glob("*.zip"))) == 5
    assert not list(morceaux.glob("*.part"))
    suite = Client(cout_max=1)
    assert lancer(config, tmp_path, suite) == 0
    complet = Client(cout_max=1)
    lancer(config, tmp_path / "complet", complet)
    reussis = len(complet.appels) - complet.refus
    assert len(suite.appels) - suite.refus == reussis - 5  # 5 morceaux repris du disque
    reference = Client()
    lancer(config, tmp_path / "ref", reference)
    assert lire_sortie(tmp_path / "ref").equals(lire_sortie(tmp_path))


def test_taille_refusee_memorisee(tmp_path, config):
    client = Client(cout_max=1)
    lancer(config, tmp_path, client)
    # sans mémoire, chaque année referait 1 + 3 + … requêtes refusées avant d'atteindre
    # 1 polluant × 1 mois ; avec mémoire, une taille refusée ne l'est qu'une fois par jeu
    assert client.refus == 6  # chaque taille trop grande n'est refusée qu'une fois par jeu
    assert fa.taille({"variable": ["a", "b"], "month": ["01", "02", "03"]}) == (2, 3)
    assert fa.taille({"variable": ["a"], "date": ["2026-01-01/2026-01-10"]}) == (1, 10)
    assert fa.nom_morceau("j", {"variable": ["a"]}) == fa.nom_morceau("j", {"variable": ["a"]})
    assert fa.nom_morceau("j", {"variable": ["a"]}) != fa.nom_morceau("j", {"variable": ["b"]})


def test_requete_indivisible_trop_grande(tmp_path, config):
    assert lancer(config, tmp_path, Client(cout_max=0)) == 1


def test_echec_definitif(tmp_path, config):
    assert lancer(config, tmp_path, Client(pannes=100)) == 1
    assert journal(tmp_path)[-1]["niveau"] == "ERROR"


def test_cache_et_idempotence(tmp_path, config):
    sortie = tmp_path / "data/raw/pollution/cams_idf_journalier.csv"
    lancer(config, tmp_path, Client())
    empreinte = hashlib.md5(sortie.read_bytes()).hexdigest()
    client = Client()
    assert lancer(config, tmp_path, client) == 0
    assert client.appels == []  # tout vient du cache
    assert hashlib.md5(sortie.read_bytes()).hexdigest() == empreinte
    # période en cours : recalculée, mais les morceaux déjà reçus ne sont pas redemandés
    recent = Client()
    lancer(config, tmp_path, recent, aujourd_hui=date(2026, 1, 15))
    assert recent.appels == []
    assert any(
        e["message"] == "période téléchargée" and e["periode"] == "2026-T1"
        for e in journal(tmp_path)[-5:]
    )
    # periode.fin avancée : le trimestre en cache est incomplet, il est redemandé
    config["periode"]["fin"] = "2026-W03"
    etendu = Client()
    lancer(config, tmp_path, etendu, aujourd_hui=date(2026, 3, 1))
    assert [a[2] for a in etendu.appels] == [["2026-01-01/2026-01-18"]]
    forcer = Client()
    lancer(config, tmp_path, forcer, forcer=True)
    assert len(forcer.appels) > 1


def test_jour_incomplet_en_nan(tmp_path, config):
    config["periode"] = {"debut": "2026-W01", "fin": "2026-W02"}
    assert lancer(config, tmp_path, Client(heures_par_jour=12)) == 0
    df = lire_sortie(tmp_path)
    assert df[df.source == "analysis"].valeur.isna().all()  # 12 h sur 24 : NaN
    assert df[df.source != "analysis"].valeur.notna().all()


def test_lire_netcdf_formats():
    assert fa.polluant_de("pm2p5_conc") == "pm25" and fa.polluant_de("no2") == "no2"
    assert fa.polluant_de("o3_conc") == "o3" and fa.polluant_de("time_bounds") is None
    attrs = {"ANALYSIS": "Europe, 20261207-20261208+[0H_23H]"}
    assert fa.date_de_base(attrs, date(2000, 1, 1)) == date(2026, 12, 7)
    assert fa.date_de_base({}, date(2000, 1, 1)) == date(2000, 1, 1)


def test_archive_sans_variable_reconnue(tmp_path):
    ds = xr.Dataset(
        {"autre": (("time",), np.zeros(3))},
        coords={"time": pd.date_range("2024-01-01", periods=3, freq="h")},
    )
    ecrire_zip(tmp_path / "x.zip", {"x.nc": ds})
    with pytest.raises(fa.ErreurCams, match="aucune variable"):
        fa.lire_archive(tmp_path / "x.zip", "analysis", date(2024, 1, 1))
    with zipfile.ZipFile(tmp_path / "vide.zip", "w") as archive:
        archive.writestr("lisezmoi.txt", "rien")
    with pytest.raises(fa.ErreurCams, match="sans fichier"):
        fa.lire_archive(tmp_path / "vide.zip", "analysis", date(2024, 1, 1))


def test_netcdf_seul_sans_zip(tmp_path):
    requete = {"variable": ["ozone"], "date": ["2026-01-05/2026-01-05"]}
    analyse(requete, tmp_path / "a.zip")
    with zipfile.ZipFile(tmp_path / "a.zip") as archive:
        archive.extract("o3_ANALYSIS.nc", tmp_path)
    df = fa.lire_archive(tmp_path / "o3_ANALYSIS.nc", "analysis", date(2026, 1, 5))
    assert set(df.date) == {"2026-01-05"} and df.valeur.eq(51.0).all()


def test_initialisation_impossible(tmp_path, config, monkeypatch):
    def sans_cle():
        raise RuntimeError("Missing/incomplete configuration file")

    monkeypatch.setattr(fa, "creer_client", sans_cle)
    assert (
        fa.executer(config, aujourd_hui=date(2026, 1, 20), racine=tmp_path, session=Session()) == 1
    )
    assert "clé CAMS" in journal(tmp_path)[-1]["message"]


def test_main(monkeypatch, tmp_path, capsys):
    assert fa.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    appels = []
    monkeypatch.setattr(fa, "executer", lambda config, forcer: appels.append(forcer) or 0)
    assert fa.main(["--forcer"]) == 0 and appels == [True]
