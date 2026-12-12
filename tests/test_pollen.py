"""Tests du pollen CAMS (PULMO-077) : téléchargement avec un client ADS simulé, puis agrégation.

Les fichiers simulés reproduisent le format réel observé le 11/12/2026 (exploration
scripts/explore_pollen.py) : un fichier ENS_FORECAST.nc, variable <code>_conc
(time, level, latitude, longitude) en grains/m3, time en heures depuis la date de l'attribut
FORECAST « Europe, 20240514+[0H_23H] », latitudes décroissantes.
"""

import copy
import hashlib
import json
import zipfile
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from src.config.load_config import load_config
from src.ingestion import fetch_pollen as fp
from src.processing import aggregate_pollen as ag

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
LATS = np.round(np.arange(48.05, 48.55, 0.1), 2)  # 5 rangées de mailles
LONS = np.round(np.arange(2.05, 3.65, 0.1), 2)  # 16 colonnes
CODES = {v: c for v, (c, _) in fp.ESPECES.items()}
BASE = {"alder_pollen": 1.0, "birch_pollen": 2.0, "grass_pollen": 10.0}


def carre(lon0, lat0, cote=0.2):
    return [
        [[lon0, lat0], [lon0 + cote, lat0], [lon0 + cote, lat0 + cote], [lon0, lat0 + cote],
         [lon0, lat0]]
    ]  # fmt: skip


def contours_geojson():
    """8 départements carrés de 0,2° côte à côte ; le 75 est un MultiPolygon de 2 carrés."""
    entites = []
    for i, dep in enumerate(DEPARTEMENTS):
        geometrie = {"type": "Polygon", "coordinates": carre(2.0 + 0.2 * i, 48.1)}
        if dep == "75":
            geometrie = {
                "type": "MultiPolygon",
                "coordinates": [carre(2.0, 48.1, 0.1), carre(2.1, 48.2, 0.1)],
            }
        entites.append({"type": "Feature", "properties": {"code": dep}, "geometry": geometrie})
    return {"type": "FeatureCollection", "features": entites}


# ---------------------------------------------------------------- client ADS simulé


class ErreurHttp(Exception):
    def __init__(self, statut, message=""):
        super().__init__(f"{statut} Client Error {message}")
        self.response = SimpleNamespace(status_code=statut)


REFUS = "invalid request\nRequest has not produced a valid combination of values"


def fichier_prevision(variable, debut, nb_jours, repetee=False, negatif=None):
    """Dataset simulé : heures croissantes 0..24n-1, ou échéances 0..23 répétées par jour."""
    heures = np.array(
        [h if repetee else 24 * j + h for j in range(nb_jours) for h in range(24)],
        dtype="float32",
    )
    jours = np.arange(len(heures)) // 24
    valeur = BASE.get(variable, 0.0) + (jours % 7)[:, None, None, None] * 0.0
    donnees = np.broadcast_to(valeur, (len(heures), 1, len(LATS), len(LONS))).copy()
    if negatif is not None:
        donnees[:, :, 0, 0] = negatif
    fin = debut + timedelta(days=nb_jours - 1)
    periode = f"{debut:%Y%m%d}" if nb_jours == 1 else f"{debut:%Y%m%d}-{fin:%Y%m%d}"
    return xr.Dataset(
        {
            f"{CODES[variable]}_conc": (
                ("time", "level", "latitude", "longitude"),
                donnees,
                {"units": "grains/m3"},
            )
        },
        coords={
            "time": heures,
            "level": [0.0],
            "latitude": LATS[::-1].astype("float32"),
            "longitude": LONS.astype("float32"),
        },
        attrs={"FORECAST": f"Europe, {periode}+[0H_23H]"},
    )


class Client:
    """ADS simulé : refuse (400) toute date antérieure à `archive`, 503 pour `pannes` appels."""

    def __init__(self, archive=date(2025, 12, 20), pannes=0, repetee=False, negatif=None):
        self.archive, self.pannes, self.repetee, self.negatif = archive, pannes, repetee, negatif
        self.appels = []

    def retrieve(self, jeu, requete, cible):
        assert jeu == fp.JEU and requete["type"] == ["forecast"]
        assert requete["leadtime_hour"] == [str(h) for h in range(24)]
        self.appels.append(requete["date"][0])
        if self.pannes:
            self.pannes -= 1
            raise ErreurHttp(503)
        debut, fin = (date.fromisoformat(d) for d in requete["date"][0].split("/"))
        if debut < self.archive:
            raise ErreurHttp(400, REFUS)
        cible = Path(cible)
        dossier = cible.parent / (cible.stem + "_nc")
        dossier.mkdir(exist_ok=True)
        with zipfile.ZipFile(cible, "w") as archive:
            for variable in requete["variable"]:
                ds = fichier_prevision(
                    variable, debut, (fin - debut).days + 1, self.repetee, self.negatif
                )
                nom = f"{CODES[variable]}_ENS_FORECAST.nc"
                ds.to_netcdf(dossier / nom)
                archive.write(dossier / nom, nom)


class Session:
    def get(self, url, timeout=None):
        raise AssertionError("les contours sont déjà présents")


@pytest.fixture
def config():
    c = copy.deepcopy(load_config())
    c["periode"] = {"debut": "2025-W48", "fin": "2026-W02"}  # 24/11/2025 au 11/01/2026
    return c


def preparer_contours(racine, config):
    chemin = racine / config["chemins"]["data_raw"] / ag.CONTOURS_RELATIFS
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(contours_geojson()), encoding="utf-8")


def telecharger(config, racine, client, aujourd_hui=date(2028, 12, 21), **kwargs):
    preparer_contours(racine, config)
    return fp.executer(
        config,
        client=client,
        aujourd_hui=aujourd_hui,
        attendre=lambda s: None,
        racine=racine,
        session=Session(),
        **kwargs,
    )


def journal(racine, nom):
    texte = (racine / "logs" / nom).read_text(encoding="utf-8")
    return [json.loads(ligne) for ligne in texte.splitlines()]


def empreinte(chemin):
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


# ---------------------------------------------------------------- téléchargement


def test_interface_simulee_pipeline_complet(tmp_path, config, capsys):
    """Archive estimée au 22/12/2025 : novembre ignoré, décembre partiel, janvier complet."""
    client = Client(archive=date(2025, 12, 22))
    assert telecharger(config, tmp_path, client) == 0
    assert all(d >= "2025-12-22" for d in client.appels)  # aucune requête avant l'archive
    brut = pd.read_csv(tmp_path / "data/raw/pollen/cams_idf_journalier.csv", dtype={"date": str})
    assert brut["date"].min() == "2025-12-22" and brut["date"].max() == "2026-01-11"
    assert set(brut["espece"]) == {e for _, e in fp.ESPECES.values()}
    assert brut.loc[brut.espece == "graminees", "valeur"].eq(10.0).all()
    assert any("hors de l'archive" in e["message"] for e in journal(tmp_path, "fetch_pollen.log"))

    assert ag.executer(config, racine=tmp_path) == 0
    df = pd.read_csv(tmp_path / "data/clean/pollen_semaine.csv", dtype={"departement": str})
    assert list(df.columns) == ag.COLONNES
    assert df.departement.nunique() == 8 and len(df) == 8 * 7
    assert df["semaine"].str.fullmatch(r"\d{4}-W\d{2}").all()
    assert (df.filter(like="pollen_").dropna() >= 0).all().all()
    disponibles = df.dropna(subset=["pollen_total"])
    assert set(disponibles.semaine) == {"2025-W52", "2026-W01", "2026-W02"}
    assert np.allclose(disponibles.pollen_total, 13.0)
    fin = journal(tmp_path, "aggregate_pollen.log")[-1]
    assert fin["part_manquante_pollen_total"] == pytest.approx(4 / 7, abs=1e-4)
    assert fin["usage"].startswith("analyse_de_sensibilite")
    assert "analyse_de_sensibilite" in capsys.readouterr().out


def test_bord_de_l_archive_decale_apres_refus(tmp_path, config):
    """Archive réelle plus récente que l'estimation : refus, puis nouvel essai 7 jours plus tard."""
    client = Client(archive=date(2025, 12, 25))
    assert telecharger(config, tmp_path, client) == 0
    assert client.appels[0].startswith("2025-12-22") and client.appels[1].startswith("2025-12-29")
    messages = [e["message"] for e in journal(tmp_path, "fetch_pollen.log")]
    assert any("nouvel essai" in m for m in messages)


def test_mois_absent_si_tous_les_essais_refuses(tmp_path, config):
    client = Client(archive=date(2026, 1, 1))
    assert telecharger(config, tmp_path, client, aujourd_hui=date(2028, 12, 7)) == 0
    brut = pd.read_csv(tmp_path / "data/raw/pollen/cams_idf_journalier.csv", dtype={"date": str})
    assert brut["date"].min() == "2026-01-01"
    assert not (tmp_path / "data/raw/pollen/cams/2025-12.csv").exists()


def test_refus_hors_bord_ou_panne_definitive(tmp_path, config):
    assert telecharger(config, tmp_path, Client(archive=date(2026, 1, 5))) == 1
    assert "interrompu" in journal(tmp_path, "fetch_pollen.log")[-1]["message"]
    assert telecharger(config, tmp_path / "b", Client(pannes=99)) == 1


def test_reprise_apres_erreur_serveur(tmp_path, config):
    client = Client(pannes=2)
    assert telecharger(config, tmp_path, client) == 0
    assert client.appels[0] == client.appels[1] == client.appels[2]


def test_cache_conserve_les_jours_sortis_de_l_archive_et_idempotence(tmp_path, config):
    assert telecharger(config, tmp_path, Client(archive=date(2025, 12, 22))) == 0
    sortie = tmp_path / "data/raw/pollen/cams_idf_journalier.csv"
    avant = empreinte(sortie)
    # Un an plus tard, décembre 2025 et janvier 2026 sont sortis de l'archive : cache seul.
    client = Client(archive=date(2027, 1, 1))
    assert telecharger(config, tmp_path, client, aujourd_hui=date(2029, 12, 31), forcer=True) == 0
    assert client.appels == [] and empreinte(sortie) == avant
    assert ag.executer(config, racine=tmp_path) == 0
    clean = tmp_path / "data/clean/pollen_semaine.csv"
    premier = empreinte(clean)
    assert ag.executer(config, racine=tmp_path) == 0
    assert empreinte(clean) == premier


def test_mois_en_cours_retelecharge(tmp_path, config):
    config["periode"]["fin"] = "2026-W03"
    client = Client(archive=date(2025, 1, 1))
    assert telecharger(config, tmp_path, client, aujourd_hui=date(2026, 1, 13)) == 0
    nombre = len(client.appels)
    assert telecharger(config, tmp_path, client, aujourd_hui=date(2026, 1, 14)) == 0
    assert client.appels[nombre:] == ["2026-01-01/2026-01-13"]  # novembre et décembre en cache


def test_aucune_donnee(tmp_path, config):
    client = Client()
    assert telecharger(config, tmp_path, client, aujourd_hui=date(2030, 1, 1)) == 1
    assert client.appels == []
    assert "aucune donnée" in journal(tmp_path, "fetch_pollen.log")[-1]["message"]


def test_horodatages_deux_dispositions():
    croissantes = fp.horodatages(np.arange(48, dtype="float32"), date(2026, 5, 14))
    repetees = fp.horodatages(np.tile(np.arange(24, dtype="float32"), 2), date(2026, 5, 14))
    assert (croissantes == repetees).all() and str(repetees[-1]) == "2026-05-15 23:00:00"
    dates = pd.date_range("2026-05-14", periods=3, freq="h").values
    assert len(fp.horodatages(dates, date(2026, 5, 14))) == 3
    with pytest.raises(fp.ErreurCopernicus):
        fp.horodatages(np.array([0, 1, 0], dtype="float32"), date(2026, 5, 14))


def test_echeances_repetees_lues_par_jour(tmp_path, config):
    assert telecharger(config, tmp_path, Client(archive=date(2026, 1, 1), repetee=True)) == 0
    brut = pd.read_csv(tmp_path / "data/raw/pollen/cams_idf_journalier.csv", dtype={"date": str})
    assert brut.groupby("date").size().nunique() == 1 and brut["date"].nunique() == 11


def test_date_de_base_et_espece():
    assert fp.date_de_base({"FORECAST": "Europe, 20240514+[0H_23H]"}, date(2000, 1, 1)) == date(
        2024, 5, 14
    )
    assert fp.date_de_base({"FORECAST": "Europe, 20240514-20240520+[0H_23H]"}, date(2000, 1, 1))
    assert fp.date_de_base({}, date(2000, 1, 1)) == date(2000, 1, 1)
    assert fp.espece_de("gpg_conc") == "graminees" and fp.espece_de("time_bounds") is None
    assert fp.debut_archive(date(2028, 2, 29)) == date(2025, 3, 1)


def test_fichiers_inexploitables(tmp_path):
    ds = xr.Dataset(
        {"autre": (("time", "lat", "lon"), np.zeros((24, 1, 1)))},
        coords={"time": np.arange(24.0), "lat": [48.15], "lon": [2.05]},
    )
    ds.to_netcdf(tmp_path / "seul.nc")
    with pytest.raises(fp.ErreurCopernicus, match="aucune variable"):
        fp.lire_archive(tmp_path / "seul.nc", date(2026, 1, 1))
    with zipfile.ZipFile(tmp_path / "vide.zip", "w") as archive:
        archive.writestr("LISEZMOI.txt", "rien")
    with pytest.raises(fp.ErreurCopernicus, match="sans fichier"):
        fp.lire_archive(tmp_path / "vide.zip", date(2026, 1, 1))


def test_dates_hors_periode_refusees(tmp_path, config, monkeypatch):
    decale = Client(archive=date(2026, 1, 1))
    original = decale.retrieve

    def mauvaise_base(jeu, requete, cible):
        requete = {**requete, "date": ["2024-01-01/2024-01-11"]}
        decale.archive = date(2000, 1, 1)
        original(jeu, requete, cible)

    decale.retrieve = mauvaise_base
    assert telecharger(config, tmp_path, decale) == 1
    assert "hors de la période" in journal(tmp_path, "fetch_pollen.log")[-1]["erreur"]


def test_initialisation_impossible(tmp_path, config, monkeypatch):
    def sans_cle():
        raise RuntimeError("Missing/incomplete configuration file")

    monkeypatch.setattr(fp, "creer_client", sans_cle)
    preparer_contours(tmp_path, config)
    assert fp.executer(config, aujourd_hui=date(2026, 1, 20), racine=tmp_path) == 1
    assert "clé ADS" in journal(tmp_path, "fetch_pollen.log")[-1]["message"]


# ---------------------------------------------------------------- agrégation


class JournalMemoire:
    def __init__(self):
        self.entrees = []
        self.nb_lignes_downloaded = 0

    def __call__(self, niveau, message, **details):
        self.entrees.append({"niveau": niveau, "message": message, **details})


def test_agregation_spatiale_ponderee():
    """Deux mailles de valeurs différentes dans un département : moyenne pondérée par surface."""
    poids = pd.DataFrame(
        {"departement": ["77", "77"], "lat": [48.15, 48.25], "lon": [2.25, 2.25],
         "poids": [0.75, 0.25]}
    )  # fmt: skip
    journalier = pd.DataFrame(
        {"date": ["2026-01-05"] * 2, "espece": ["bouleau"] * 2, "lat": [48.15, 48.25],
         "lon": [2.25, 2.25], "valeur": [4.0, 8.0]}
    )  # fmt: skip
    resultat = ag.agreger_spatial(journalier, poids)
    assert resultat["valeur"].iloc[0] == pytest.approx(5.0)
    journalier.loc[1, "valeur"] = np.nan  # maille vide : poids renormalisés
    assert ag.agreger_spatial(journalier, poids)["valeur"].iloc[0] == pytest.approx(4.0)


def test_agregation_temporelle_semaine_iso():
    """Lundi à dimanche ; moins de 4 jours -> NaN ; une espèce manquante -> pollen_total NaN."""
    lignes = []
    for j in range(14):  # semaines 2026-W02 et 2026-W03
        jour = (date(2026, 1, 5) + timedelta(days=j)).isoformat()
        for espece in ag.ESPECES:
            if espece == "aulne" and j >= 10:  # 3 jours d'aulne en W03
                continue
            lignes.append(["75", espece, jour, float(j)])
    quotidien = pd.DataFrame(lignes, columns=["departement", "espece", "date", "valeur"])
    hebdo = ag.agreger_semaine(quotidien, ["75"], ["2026-W02", "2026-W03"])
    w2, w3 = hebdo.iloc[0], hebdo.iloc[1]
    assert w2.pollen_bouleau == pytest.approx(3.0)  # moyenne de 0..6
    assert w2.pollen_total == pytest.approx(3.0 * len(ag.ESPECES))
    assert np.isnan(w3.pollen_aulne) and np.isnan(w3.pollen_total)
    assert w3.pollen_graminees == pytest.approx(10.0)


def test_valeurs_negatives_rejetees(tmp_path, config):
    tableau = pd.DataFrame(
        {"date": ["2026-01-05"] * 3, "espece": ["aulne"] * 3, "lat": [48.15] * 3,
         "lon": [2.05] * 3, "valeur": [-1e-9, -5.0, 2.0]}
    )  # fmt: skip
    memoire = JournalMemoire()
    propre = ag.rejeter_negatifs(tableau, memoire)
    assert propre["valeur"].iloc[0] == 0.0 and np.isnan(propre["valeur"].iloc[1])
    assert propre["valeur"].iloc[2] == 2.0
    assert [e["niveau"] for e in memoire.entrees] == ["INFO", "WARNING"]

    # De bout en bout : la sortie ne contient aucune valeur négative.
    assert telecharger(config, tmp_path, Client(archive=date(2026, 1, 1), negatif=-3.0)) == 0
    assert ag.executer(config, racine=tmp_path) == 0
    df = pd.read_csv(tmp_path / "data/clean/pollen_semaine.csv")
    assert (df.filter(like="pollen_").dropna() >= 0).all().all()
    assert any("rejetées" in e["message"] for e in journal(tmp_path, "aggregate_pollen.log"))


def test_extremes_signales():
    valeurs = pd.DataFrame(
        {"espece": ["bouleau"] * 1000 + ["aulne"], "valeur": [1.0] * 999 + [500.0] + [np.nan]}
    )
    memoire = JournalMemoire()
    ag.signaler_extremes(valeurs, "valeur", "espece", memoire)
    (entree,) = memoire.entrees
    assert entree["groupe"] == "bouleau" and entree["nombre"] == 1
    assert entree["valeurs"][0]["valeur"] == 500.0


def test_modele_principal_si_moins_de_10_pourcent(tmp_path, config):
    client = Client(archive=date(2025, 1, 1))
    assert telecharger(config, tmp_path, client, aujourd_hui=date(2026, 1, 20)) == 0
    assert ag.executer(config, racine=tmp_path) == 0
    fin = journal(tmp_path, "aggregate_pollen.log")[-1]
    assert fin["part_manquante_pollen_total"] == 0 and fin["usage"].startswith("modele_principal")


def test_entrees_absentes_ou_incompletes(tmp_path, config):
    assert ag.executer(config, racine=tmp_path) == 1
    assert telecharger(config, tmp_path, Client(archive=date(2025, 1, 1))) == 0
    contours = tmp_path / "data/raw" / ag.CONTOURS_RELATIFS
    incomplet = contours_geojson()
    incomplet["features"] = incomplet["features"][:7]
    contours.write_text(json.dumps(incomplet), encoding="utf-8")
    assert ag.executer(config, racine=tmp_path) == 1
    assert "absents" in journal(tmp_path, "aggregate_pollen.log")[-1]["message"]


def test_cdsapi_client_simule(tmp_path, config, mocker):
    preparer_contours(tmp_path, config)
    faux = mocker.Mock()
    faux.retrieve.side_effect = RuntimeError("panne ADS")
    mocker.patch("cdsapi.Client", return_value=faux)
    code = fp.executer(
        config,
        aujourd_hui=date(2028, 12, 21),
        attendre=lambda s: None,
        racine=tmp_path,
        session=Session(),
    )
    assert code == 1
    assert any(e["niveau"] == "ERROR" for e in journal(tmp_path, "fetch_pollen.log"))


def test_fixture_netcdf_pollen():
    tableau = fp.lire_netcdf(
        Path(__file__).parent / "fixtures" / "pollen_graminees.nc", date(2024, 5, 14)
    )
    assert set(tableau.espece) == {"graminees"}
    assert tableau.valeur.iloc[0] == pytest.approx(10.0)
    assert list(tableau.columns) == fp.COLONNES


@pytest.mark.parametrize("module", [fp, ag])
def test_main(module, monkeypatch, tmp_path, capsys):
    assert module.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(module, "executer", lambda config, **kwargs: 0)
    assert module.main([]) == 0
