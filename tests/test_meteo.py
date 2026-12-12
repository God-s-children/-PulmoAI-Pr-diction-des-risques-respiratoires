"""Tests du pipeline météo ERA5 (PULMO-010) avec un CDS simulé.

Le format simulé reproduit celui du CDS depuis 2024 : dimension valid_time, latitudes
décroissantes, variables t2m et d2m en kelvins, coordonnée expver.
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
from src.ingestion import fetch_era5 as fe
from src.processing import aggregate_meteo as am
from src.processing.ponderation import calculer_poids, lire_contours

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
CONTOURS_IDF = Path(__file__).parent / "data" / "departements_idf_1000m.geojson"
LATS = np.arange(49.5, 47.99, -0.25)  # 7 points, décroissants comme le CDS
LONS = np.arange(1.5, 3.51, 0.25)  # 9 points


def champ_era5(heures, decalage_t=0.0):
    """t2m : 10 °C + longitude (pour tester la pondération) + cycle jour/nuit ± 1 ; d2m = t2m − 5."""
    cycle = np.where(pd.DatetimeIndex(heures).hour < 12, -1.0, 1.0)[:, None, None]
    t = 283.15 + decalage_t + LONS[None, None, :] + cycle + 0 * LATS[None, :, None]
    return t, t - 5.0


class Client:
    def __init__(self, decalage_t=0.0, zip_=False):
        self.appels = []
        self.decalage_t = decalage_t
        self.zip_ = zip_

    def retrieve(self, jeu, requete, cible):
        if jeu == fe.JEU_SERIES:
            return self.serie(requete, cible)
        self.appels.append((requete["year"], requete["month"], len(requete["day"])))
        annee = int(requete["year"][0])
        heures = []
        for mois in requete["month"]:
            for jour in requete["day"]:
                try:
                    d = date(annee, int(mois), int(jour))
                except ValueError:
                    continue
                heures += list(pd.date_range(f"{d}", periods=24, freq="h"))
        heures = pd.DatetimeIndex(heures)
        t, td = champ_era5(heures, self.decalage_t)
        ds = xr.Dataset(
            {
                "t2m": (("valid_time", "latitude", "longitude"), t, {"units": "K"}),
                "d2m": (("valid_time", "latitude", "longitude"), td, {"units": "K"}),
            },
            coords={
                "valid_time": heures,
                "latitude": LATS,
                "longitude": LONS,
                "expver": ("valid_time", np.array(["0001"] * len(heures))),
                "number": 0,
            },
        )
        cible = Path(cible)
        if self.zip_:
            ds.to_netcdf(cible.with_suffix(".nc"))
            with zipfile.ZipFile(cible, "w") as archive:
                archive.write(cible.with_suffix(".nc"), "data_stream-oper.nc")
        else:
            ds.to_netcdf(cible)


def _serie(self, requete, cible):
    """Série temporelle d'un point, au format du jeu « timeseries » : dimension valid_time,
    latitude et longitude en coordonnées scalaires."""
    self.appels.append(
        (
            "serie",
            requete["location"]["latitude"],
            requete["location"]["longitude"],
            requete["date"][0],
        )
    )
    debut, fin = (date.fromisoformat(d) for d in requete["date"][0].split("/"))
    heures = pd.date_range(f"{debut}", f"{fin} 23:00", freq="h")
    lon = requete["location"]["longitude"]
    cycle = np.where(heures.hour < 12, -1.0, 1.0)
    t = 283.15 + self.decalage_t + lon + cycle
    ds = xr.Dataset(
        {"t2m": (("valid_time",), t), "d2m": (("valid_time",), t - 5.0)},
        coords={
            "valid_time": heures,
            "latitude": requete["location"]["latitude"],
            "longitude": lon,
        },
    )
    ds.to_netcdf(Path(cible))


Client.serie = _serie


class Session:
    def get(self, url, timeout=None):
        return SimpleNamespace(content=CONTOURS_IDF.read_bytes(), raise_for_status=lambda: None)


@pytest.fixture
def config():
    c = copy.deepcopy(load_config())
    c["periode"] = {"debut": "2024-W52", "fin": "2025-W03"}
    return c


def pipeline(config, racine, client, aujourd_hui=date(2025, 1, 30), mode="grille"):
    code = fe.executer(
        config,
        client=client,
        aujourd_hui=aujourd_hui,
        attendre=lambda s: None,
        racine=racine,
        session=Session(),
        mode=mode,
    )
    return code, am.executer(config, racine=racine)


def sortie(racine):
    return pd.read_csv(racine / "data/clean/meteo_semaine.csv", dtype={"departement": str})


def journal(racine, nom):
    texte = (racine / "logs" / nom).read_text(encoding="utf-8")
    return [json.loads(ligne) for ligne in texte.splitlines()]


def test_interface_era5_simulee(tmp_path, config):
    client = Client()
    assert pipeline(config, tmp_path, client) == (0, 0)
    era5 = tmp_path / "data/raw/era5"
    assert sorted(p.name for p in era5.glob("*.nc")) == [
        "d2m_2024.nc",
        "d2m_2025.nc",
        "t2m_2024.nc",
        "t2m_2025.nc",
    ]
    with xr.open_dataset(era5 / "t2m_2025.nc") as ds:
        assert str(ds.time.values.min())[:13] == "2025-01-01T00"
        assert str(ds.time.values.max())[:13] == "2025-01-19T23"
        assert ds.sizes["latitude"] == 7 and ds.sizes["longitude"] == 9
    df = sortie(tmp_path)
    assert list(df.columns) == am.COLONNES and df.shape == (8 * 4, 6)
    assert sorted(df.departement.unique()) == DEPARTEMENTS
    assert list(df.semaine.unique()) == ["2024-W52", "2025-W01", "2025-W02", "2025-W03"]
    assert df.temperature_mean.between(-10, 40).all() and df.humidity_mean.between(0, 100).all()
    # décembre 2024 complet en une requête, janvier 2025 partiel jour par jour
    assert ([str(m) for m in client.appels[0][1]], client.appels[0][2]) == (["12"], 31)
    assert client.appels[-1] == (["2025"], ["01"], 19)  # jusqu'à la fin de 2025-W03


def test_humidite_relative_magnus():
    assert am.humidite_relative(np.array(20.0), np.array(20.0)) == pytest.approx(100.0)
    attendu = 100 * np.exp(17.625 * 10 / 253.04) / np.exp(17.625 * 20 / 263.04)
    assert am.humidite_relative(np.array(20.0), np.array(10.0)) == pytest.approx(attendu)
    assert am.humidite_relative(np.array(20.0), np.array(10.0)) == pytest.approx(52.5, abs=0.5)
    assert am.humidite_relative(np.array(5.0), np.array(7.0)) == 100.0  # sursaturation bornée
    valeurs = am.humidite_relative(np.array([0.0, -5.0]), np.array([-10.0, -6.0]))
    assert ((valeurs > 0) & (valeurs <= 100)).all()


def test_chaque_departement_recoit_une_maille():
    contours = lire_contours(CONTOURS_IDF, DEPARTEMENTS)
    for pas, lats, lons in (
        (0.25, LATS, LONS),
        (0.1, np.round(np.arange(48.15, 49.3, 0.1), 2), np.round(np.arange(1.45, 3.6, 0.1), 2)),
    ):
        points = pd.DataFrame(
            [(round(la, 2), round(lo, 2)) for la in lats for lo in lons], columns=["lat", "lon"]
        )
        poids = calculer_poids(points, contours, lambda *a, **k: None)
        resume = (
            poids[poids.poids > 0]
            .groupby("departement")
            .agg(n=("poids", "size"), m=("methode", "first"))
        )
        assert sorted(resume.index) == DEPARTEMENTS, pas
        assert (resume.m == "surface").all(), pas
        assert np.allclose(poids.groupby("departement").poids.sum(), 1.0)


def test_agregation_spatiale_ponderee(tmp_path, config):
    pipeline(config, tmp_path, Client())
    poids = pd.read_csv(
        tmp_path / "data/interim/poids_era5_departements.csv", dtype={"departement": str}
    )
    df = sortie(tmp_path)
    # température = 10 °C + longitude : la moyenne d'un département vaut 10 + longitude pondérée
    for dep in ("75", "77", "78"):
        p = poids[poids.departement == dep]
        attendu = 10.0 + (p.poids * p.lon).sum() / p.poids.sum()
        assert df[df.departement == dep].temperature_mean.iloc[1] == pytest.approx(
            attendu, abs=1e-3
        )
    moyennes = df.groupby("departement").temperature_mean.mean()
    assert moyennes["77"] > moyennes["75"] > moyennes["78"]  # est > Paris > ouest


def test_agregation_temporelle_semaine_iso():
    heures = pd.date_range("2025-01-06 00:00", "2025-01-19 23:00", freq="h")  # W02 et W03
    horaire = pd.DataFrame(
        {
            "time": heures,
            "departement": "75",
            "temperature": np.arange(len(heures), dtype=float),
            "humidity": 50.0,
        }
    )
    horaire = horaire[
        ~((horaire.time >= "2025-01-15") & (horaire.time < "2025-01-19"))
    ]  # W03 : 3 j
    hebdo = am.agreger_semaine(horaire, ["75"], ["2025-W02", "2025-W03"])
    assert hebdo.temperature_mean.iloc[0] == pytest.approx(np.mean(range(168)))
    assert hebdo.temperature_std.iloc[0] == pytest.approx(np.std(range(168), ddof=1))
    assert np.isnan(hebdo.temperature_mean.iloc[1]) and np.isnan(hebdo.humidity_std.iloc[1])
    assert hebdo.humidity_mean.iloc[0] == 50.0


def test_plages_journalisees(tmp_path, config):
    assert pipeline(config, tmp_path, Client(decalage_t=-25.0)) == (0, 0)  # environ −13 °C
    controles = [
        e
        for e in journal(tmp_path, "aggregate_meteo.log")
        if e["message"].startswith("contrôle des plages")
    ]
    temperature = next(e for e in controles if e["variable"] == "temperature")
    assert temperature["niveau"] == "WARNING" and temperature["hors_plage"] > 0
    assert next(e for e in controles if e["variable"] == "humidity")["hors_plage"] == 0
    assert sortie(tmp_path).temperature_mean.notna().all()  # signalé, pas supprimé


def test_idempotence_et_cache(tmp_path, config):
    pipeline(config, tmp_path, Client())
    empreinte = hashlib.md5((tmp_path / "data/clean/meteo_semaine.csv").read_bytes()).hexdigest()
    second = Client()
    assert pipeline(config, tmp_path, second) == (0, 0)
    assert second.appels == []  # années complètes conservées, morceaux réutilisés
    assert (
        hashlib.md5((tmp_path / "data/clean/meteo_semaine.csv").read_bytes()).hexdigest()
        == empreinte
    )
    messages = [e["message"] for e in journal(tmp_path, "fetch_era5.log")]
    assert messages.count("année déjà complète, conservée") == 2


def test_morceau_zip_et_expver(tmp_path, config):
    assert pipeline(config, tmp_path, Client(zip_=True)) == (0, 0)
    ds = fe.ouvrir(next((tmp_path / "data/raw/era5/morceaux").glob("*.zip")))
    assert set(ds.data_vars) == {"t2m", "d2m"} and "expver" not in ds.coords
    # jeu avec dimension expver (ERA5 + ERA5T) : première valeur non manquante
    heures = pd.date_range("2025-01-01", periods=4, freq="h")
    t = np.full((2, 4, 1, 1), np.nan)
    t[0, :2], t[1, 2:] = 280.0, 281.0
    double = xr.Dataset(
        {
            "t2m": (("expver", "valid_time", "latitude", "longitude"), t),
            "d2m": (("expver", "valid_time", "latitude", "longitude"), t - 5),
        },
        coords={
            "expver": ["0001", "0005"],
            "valid_time": heures,
            "latitude": [48.5],
            "longitude": [2.5],
        },
    )
    double.to_netcdf(tmp_path / "double.nc")
    ouvert = fe.ouvrir(tmp_path / "double.nc")
    assert ouvert.t2m.values.ravel().tolist() == [280.0, 280.0, 281.0, 281.0]
    seul = xr.Dataset({"t2m": (("valid_time",), np.ones(2))}, coords={"valid_time": heures[:2]})
    seul.to_netcdf(tmp_path / "seul.nc")
    with pytest.raises(fe.ErreurCopernicus, match="d2m"):
        fe.ouvrir(tmp_path / "seul.nc")


def test_requetes_annee():
    r = fe.requetes_annee(2025, date(2024, 12, 23), date(2025, 3, 31))
    assert len(r) == 1 and r[0]["month"] == ["01", "02", "03"] and len(r[0]["day"]) == 31
    r = fe.requetes_annee(2026, date(2021, 1, 4), date(2026, 12, 5))
    assert r[0]["month"][-1] == "11" and r[1]["month"] == ["12"] and len(r[1]["day"]) == 5
    r = fe.requetes_annee(2026, date(2026, 1, 1), date(2026, 1, 10))
    assert len(r) == 1 and r[0]["month"] == ["01"] and len(r[0]["day"]) == 10


def test_lire_cle(tmp_path, monkeypatch):
    monkeypatch.setenv("CDSAPI_KEY", " abc ")
    assert fe.lire_cle(tmp_path / "absent") == "abc"
    monkeypatch.delenv("CDSAPI_KEY")
    fichier = tmp_path / ".cdsapirc"
    fichier.write_text(
        "url: https://ads.atmosphere.copernicus.eu/api\nkey: 1234-abcd\n", encoding="utf-8"
    )
    assert fe.lire_cle(fichier) == "1234-abcd"
    with pytest.raises(fe.ErreurCopernicus, match="clé ECMWF"):
        fe.lire_cle(tmp_path / "absent")


def test_erreurs(tmp_path, config, monkeypatch, capsys):
    monkeypatch.delenv("CDSAPI_KEY", raising=False)
    monkeypatch.setattr(
        fe,
        "creer_client",
        lambda url: (_ for _ in ()).throw(fe.ErreurCopernicus("clé ECMWF introuvable")),
    )
    assert (
        fe.executer(config, aujourd_hui=date(2025, 1, 30), racine=tmp_path, session=Session()) == 1
    )
    assert journal(tmp_path, "fetch_era5.log")[-1]["niveau"] == "ERROR"
    assert am.executer(config, racine=tmp_path) == 1  # aucun fichier ERA5

    class Refus:
        def retrieve(self, jeu, requete, cible):
            raise RuntimeError("400 Client Error: invalid request")

    assert (
        fe.executer(
            config,
            client=Refus(),
            aujourd_hui=date(2025, 1, 30),
            attendre=lambda s: None,
            racine=tmp_path,
            session=Session(),
        )
        == 1
    )
    for module in (fe, am):
        assert module.main(["--config", str(tmp_path / "absente.yaml")]) == 2
        monkeypatch.setattr(module, "executer", lambda config, **options: 0)
        assert module.main([]) == 0
    assert "Configuration invalide" in capsys.readouterr().err


def test_mode_series_un_point_a_la_fois(tmp_path, config):
    client = Client()
    assert pipeline(config, tmp_path, client, mode="series") == (0, 0)
    series = [a for a in client.appels if a[0] == "serie"]
    assert len(series) == 63 and {a[3] for a in series} == {"2024-12-23/2025-01-19"}
    reference = tmp_path / "grille"
    assert pipeline(config, reference, Client(), mode="grille") == (0, 0)
    assert sortie(tmp_path).equals(sortie(reference))  # même résultat que le mode grille
    with xr.open_dataset(tmp_path / "data/raw/era5/t2m_2025.nc") as ds:
        assert ds.sizes == {"time": 19 * 24, "latitude": 7, "longitude": 9}
    messages = [e["message"] for e in journal(tmp_path, "fetch_era5.log")]
    assert messages.count("point reçu") == 63


def test_mode_series_ne_redemande_que_les_annees_manquantes(tmp_path, config):
    pipeline(config, tmp_path, Client(), mode="grille")
    (tmp_path / "data/raw/era5/t2m_2025.nc").unlink()
    client = Client()
    assert pipeline(config, tmp_path, client, mode="series") == (0, 0)
    assert {a[3] for a in client.appels} == {"2025-01-01/2025-01-19"}
    # reprise : les points déjà reçus ne sont pas redemandés
    (tmp_path / "data/raw/era5/d2m_2025.nc").unlink()
    encore = Client()
    assert pipeline(config, tmp_path, encore, mode="series") == (0, 0)
    assert encore.appels == []


def test_cdsapi_client_simule(tmp_path, config, mocker, monkeypatch):
    monkeypatch.setenv("CDSAPI_KEY", "cle-de-test")
    faux = mocker.Mock()
    faux.retrieve.side_effect = RuntimeError("téléchargement CDS échoué")
    mocker.patch("cdsapi.Client", return_value=faux)
    code = fe.executer(
        config,
        aujourd_hui=date(2025, 1, 30),
        attendre=lambda s: None,
        racine=tmp_path,
        session=Session(),
        mode="grille",
    )
    assert code == 1
    assert journal(tmp_path, "fetch_era5.log")[-1]["niveau"] == "ERROR"


def test_fixture_netcdf_era5_humidite_connue():
    ds = fe.ouvrir(Path(__file__).parent / "fixtures" / "era5_echantillon.nc")
    t = float(ds.t2m.values.ravel()[0]) - 273.15
    td = float(ds.d2m.values.ravel()[0]) - 273.15
    assert t == pytest.approx(20.0) and td == pytest.approx(10.0)
    assert am.humidite_relative(np.array(t), np.array(td)) == pytest.approx(52.5, abs=0.5)


def test_paris_recoit_au_moins_une_maille():
    contours = lire_contours(CONTOURS_IDF, DEPARTEMENTS)
    points = pd.DataFrame(
        [(round(float(la), 2), round(float(lo), 2)) for la in LATS for lo in LONS],
        columns=["lat", "lon"],
    )
    poids = calculer_poids(points, contours, lambda *a, **k: None)
    paris = poids[poids.departement == "75"]
    assert len(paris) >= 1 and paris.poids.sum() == pytest.approx(1.0)


def test_humidite_ponderee_sans_depassement_d_arrondi():
    heures = pd.date_range("2025-01-06", periods=3, freq="h")
    t = np.full((3, 2, 2), 275.0)  # point de rosée égal à la température : 100 %
    ds = xr.Dataset(
        {
            "t2m": (("time", "latitude", "longitude"), t),
            "d2m": (("time", "latitude", "longitude"), t),
        },
        coords={"time": heures, "latitude": [48.0, 48.25], "longitude": [2.0, 2.25]},
    )
    poids = pd.DataFrame(
        {
            "departement": "75",
            "lat": [48.0, 48.0, 48.25, 48.25],
            "lon": [2.0, 2.25, 2.0, 2.25],
            "poids": [0.1, 0.2, 0.3, 0.4],
        }
    )
    horaire = am.series_departementales(ds, poids, ["75"])
    assert (horaire.humidity <= 100.0).all() and horaire.humidity.eq(100.0).all()
