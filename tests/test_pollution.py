"""Tests de l'agrégation de la pollution (PULMO-009), avec des données CAMS simulées."""

import copy
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.config.load_config import load_config
from src.processing import aggregate_pollution as ap

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
LATS = np.round(np.arange(48.05, 48.55, 0.1), 2)  # 5 rangées de mailles
LONS = np.round(np.arange(2.05, 3.65, 0.1), 2)  # 16 colonnes


def carre(lon0, lat0, cote=0.2):
    return [
        [
            [lon0, lat0],
            [lon0 + cote, lat0],
            [lon0 + cote, lat0 + cote],
            [lon0, lat0 + cote],
            [lon0, lat0],
        ]
    ]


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
        entites.append(
            {"type": "Feature", "properties": {"code": dep, "nom": dep}, "geometry": geometrie}
        )
    entites.append(
        {
            "type": "Feature",
            "properties": {"code": "13"},
            "geometry": {"type": "Polygon", "coordinates": carre(5, 43)},
        }
    )
    return {"type": "FeatureCollection", "features": entites}


def journalier(nb_jours=28, debut=date(2021, 1, 4), retirer_jours=(), valeur=None):
    lignes = []
    for j in range(nb_jours):
        jour = debut + timedelta(days=j)
        if j in retirer_jours:
            continue
        for polluant, base in (("pm25", 10.0), ("no2", 20.0), ("o3", 50.0)):
            for lat in LATS:
                for lon in LONS:
                    v = base + (j % 7) + lon if valeur is None else valeur(polluant, j, lat, lon)
                    lignes.append([jour.isoformat(), polluant, lat, lon, v])
    return pd.DataFrame(lignes, columns=["date", "polluant", "lat", "lon", "valeur"])


class JournalMemoire:
    def __init__(self):
        self.entrees = []
        self.nb_lignes_downloaded = 0

    def __call__(self, niveau, message, **details):
        self.entrees.append({"niveau": niveau, "message": message, **details})


@pytest.fixture
def config():
    c = copy.deepcopy(load_config())
    c["periode"] = {"debut": "2021-W01", "fin": "2021-W04"}
    return c


def preparer(racine, config, tableau=None):
    brut = racine / config["chemins"]["data_raw"]
    (brut / "pollution").mkdir(parents=True)
    (brut / "geo").mkdir(parents=True)
    (tableau if tableau is not None else journalier()).to_csv(
        brut / ap.ENTREE_RELATIVE, index=False
    )
    (brut / ap.CONTOURS_RELATIFS).write_text(json.dumps(contours_geojson()), encoding="utf-8")


def resultat(racine):
    return pd.read_csv(racine / "data/clean/pollution_semaine.csv", dtype={"departement": str})


def test_interface_simulee_pipeline_complet(tmp_path, config):
    preparer(tmp_path, config)
    assert ap.executer(config, racine=tmp_path) == 0
    df = resultat(tmp_path)
    assert list(df.columns) == ap.COLONNES and df.shape == (8 * 4, 8)
    assert sorted(df.departement.unique()) == DEPARTEMENTS
    assert list(df.semaine.unique()) == ["2021-W01", "2021-W02", "2021-W03", "2021-W04"]
    assert df.drop(columns=["semaine", "departement"]).notna().all().all()
    poids = pd.read_csv(tmp_path / "data/interim/poids_cams_departements.csv", dtype=str)
    assert set(poids.methode) == {"surface"}


def test_agregation_spatiale_ponderee():
    contours = ap.lire_contours_dict(contours_geojson(), DEPARTEMENTS)
    mailles = pd.DataFrame([(lat, lon) for lat in LATS for lon in LONS], columns=["lat", "lon"])
    poids = ap.calculer_poids(mailles, contours, JournalMemoire())
    sommes = poids.groupby("departement")["poids"].sum()
    assert np.allclose(sommes, 1.0)
    # 77 couvre [2.2, 2.4] × [48.1, 48.3] : 4 mailles entières, poids égaux à cos(lat) près
    p77 = poids[poids.departement == "77"]
    assert len(p77) == 4 and np.allclose(p77.poids, 0.25, atol=0.01)
    # 75 (MultiPolygon de 2 mailles)
    p75 = poids[poids.departement == "75"].sort_values("lat")
    assert list(zip(p75.lat, p75.lon)) == [(48.15, 2.05), (48.25, 2.15)]
    # valeur égale à la longitude : moyenne pondérée de 77 proche de 2.3
    tableau = journalier(nb_jours=1, valeur=lambda p, j, lat, lon: lon)
    quotidien = ap.agreger_spatial(tableau, poids)
    v77 = quotidien[(quotidien.departement == "77") & (quotidien.polluant == "no2")].valeur.iloc[0]
    assert v77 == pytest.approx(2.3, abs=1e-3)


def test_repli_moyenne_simple():
    # département minuscule entre les sous-points : aucune intersection détectée
    contours = {
        "75": [
            np.array([[2.0501, 48.1501], [2.0502, 48.1501], [2.0502, 48.1502], [2.0501, 48.1501]])
        ]
    }
    mailles = pd.DataFrame([(lat, lon) for lat in LATS for lon in LONS], columns=["lat", "lon"])
    journal = JournalMemoire()
    poids = ap.calculer_poids(mailles, contours, journal)
    assert list(poids.methode) == ["moyenne_simple"] and poids.poids.iloc[0] == 1.0
    assert (poids.lat.iloc[0], poids.lon.iloc[0]) == (48.15, 2.05)  # maille la plus proche
    assert any("repli sur la moyenne simple" in e["message"] for e in journal.entrees)


def test_agregation_temporelle_moins_de_4_jours():
    # semaine 2 : 3 jours seulement ; semaine 3 : 4 jours
    retirer = [7, 8, 9, 10] + [14, 15, 16]
    quotidien = pd.DataFrame(
        [
            ("75", "pm25", (date(2021, 1, 4) + timedelta(days=j)).isoformat(), float(j))
            for j in range(21)
            if j not in retirer
        ],
        columns=["departement", "polluant", "date", "valeur"],
    )
    hebdo = ap.agreger_semaine(quotidien, ["75"], ["2021-W01", "2021-W02", "2021-W03"])
    assert hebdo.pm25_mean.iloc[0] == pytest.approx(3.0)
    assert hebdo.pm25_std.iloc[0] == pytest.approx(np.std(range(7), ddof=1))
    assert np.isnan(hebdo.pm25_mean.iloc[1]) and np.isnan(hebdo.pm25_std.iloc[1])
    assert hebdo.pm25_mean.iloc[2] == pytest.approx(np.mean([17, 18, 19, 20]))
    assert hebdo.no2_mean.isna().all()  # polluant absent : colonne présente, NaN


def test_plages_physiques_et_percentile():
    quotidien = pd.DataFrame(
        [("75", "pm25", f"2021-01-{j + 1:02d}", 10.0 + j) for j in range(20)]
        + [
            ("75", "pm25", "2021-01-21", 400.0),
            ("75", "o3", "2021-01-01", -5.0),
            ("75", "no2", "2021-01-01", 30.0),
        ],
        columns=["departement", "polluant", "date", "valeur"],
    )
    journal = JournalMemoire()
    controle = ap.controler_plages(quotidien, journal)
    assert np.isnan(controle.valeur.iloc[20]) and np.isnan(controle.valeur.iloc[21])
    assert controle.valeur.iloc[22] == 30.0
    hors = [e for e in journal.entrees if "hors plage" in e["message"]]
    assert {e["polluant"] for e in hors} == {"pm25", "o3"}
    p999 = [e for e in journal.entrees if "99,9e percentile" in e["message"]]
    assert next(e for e in p999 if e["polluant"] == "pm25")["nombre"] == 1


def test_valeurs_manquantes_conservees_en_nan(tmp_path, config):
    # 4 jours manquants en semaine 2 pour toutes les mailles : semaine 2 en NaN
    preparer(tmp_path, config, journalier(retirer_jours=[7, 8, 9, 10]))
    assert ap.executer(config, racine=tmp_path) == 0
    df = resultat(tmp_path)
    w2 = df[df.semaine == "2021-W02"].drop(columns=["semaine", "departement"])
    assert w2.isna().all().all()
    autres = df[df.semaine != "2021-W02"].drop(columns=["semaine", "departement"])
    assert autres.notna().all().all()


def test_couverture_journalisee(tmp_path, config):
    preparer(tmp_path, config, journalier(retirer_jours=range(10, 14)))
    ap.executer(config, racine=tmp_path)
    entrees = [
        json.loads(l)
        for l in (tmp_path / "logs/aggregate_pollution.log")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    couvertures = [e for e in entrees if e["message"] == "couverture journalière"]
    assert len(couvertures) == 3 * 8
    assert all(e["jours"] == 24 and e["attendus"] == 28 for e in couvertures)
    assert all(e["niveau"] == "WARNING" for e in couvertures)  # 24/28 < 95 %


def test_idempotence(tmp_path, config):
    preparer(tmp_path, config)
    empreintes = []
    for _ in range(2):
        ap.executer(config, racine=tmp_path)
        empreintes.append(
            hashlib.md5((tmp_path / "data/clean/pollution_semaine.csv").read_bytes()).hexdigest()
        )
    assert empreintes[0] == empreintes[1]


def test_entrees_absentes_ou_incompletes(tmp_path, config):
    assert ap.executer(config, racine=tmp_path) == 1
    preparer(tmp_path, config)
    geo = contours_geojson()
    geo["features"] = [f for f in geo["features"] if f["properties"]["code"] != "95"]
    (tmp_path / "data/raw" / ap.CONTOURS_RELATIFS).write_text(json.dumps(geo), encoding="utf-8")
    assert ap.executer(config, racine=tmp_path) == 1


def test_main(monkeypatch, tmp_path, capsys):
    assert ap.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(ap, "executer", lambda config: 0)
    assert ap.main([]) == 0


def test_fixture_netcdf_pm25():
    from src.ingestion import fetch_atmo as fa

    tableau = fa.lire_netcdf(
        Path(__file__).parent / "fixtures" / "cams_pm25.nc", "analysis", date(2021, 1, 4)
    )
    assert list(tableau.columns) == fa.COLONNES
    assert set(tableau.polluant) == {"pm25"}
    assert tableau.valeur.iloc[0] == pytest.approx(12.0)
    assert "no2" in fa.VARIABLES.values() and "o3" in fa.VARIABLES.values()


def test_erreur_de_l_interface_pollution(tmp_path, config, mocker):
    from src.ingestion import fetch_atmo as fa

    faux = mocker.Mock()
    faux.retrieve.side_effect = RuntimeError("panne de l'interface CAMS")
    mocker.patch("cdsapi.Client", return_value=faux)

    class Session:
        def get(self, url, timeout=None):
            return type("R", (), {"content": b"{}", "raise_for_status": lambda self: None})()

    code = fa.executer(
        config,
        aujourd_hui=date(2021, 2, 8),
        attendre=lambda s: None,
        racine=tmp_path,
        session=Session(),
    )
    assert code == 1
    journal = (tmp_path / "logs" / "fetch_atmo.log").read_text(encoding="utf-8")
    assert "ERROR" in journal
