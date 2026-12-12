"""Tests du chargeur de configuration (PULMO-005)."""

import copy
from pathlib import Path

import pytest
import yaml

from src.config.load_config import CHEMIN_DEFAUT, ConfigError, load_config

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture
def config_brute() -> dict:
    return yaml.safe_load(CHEMIN_DEFAUT.read_text(encoding="utf-8"))


def ecrire(tmp_path: Path, contenu: dict) -> Path:
    chemin = tmp_path / "config.yaml"
    chemin.write_text(yaml.safe_dump(contenu, allow_unicode=True), encoding="utf-8")
    return chemin


def test_configuration_valide():
    config = load_config()
    assert config["departements"] == ["75", "77", "78", "91", "92", "93", "94", "95"]
    assert config["periode"]["debut"] == "2021-W01"
    assert len(config["apis"]) == 6
    assert config["dlnm"]["lags_max"] == 4
    # argvar_df, arglag_degree et time_df_per_year sont choisis par AIC (PULMO-026) et cen est le
    # 5e centile régional (PULMO-028) : seules leurs plages sont vérifiées.
    assert config["dlnm"]["argvar_fun"] == "ns" and config["dlnm"]["argvar_df"] in (2, 3, 4)
    assert config["dlnm"]["arglag_fun"] == "poly" and config["dlnm"]["arglag_degree"] in (1, 2)
    assert config["dlnm"]["arglag_degree"] <= config["dlnm"]["lags_max"]
    assert config["dlnm"]["time_df_per_year"] in (2, 3, 4)
    assert set(config["dlnm"]["cen"]) == {"pm25", "no2", "o3"}
    assert all(v > 0 for v in config["dlnm"]["cen"].values())
    assert config["xgboost"]["n_estimators"] == 100
    assert config["decoupage"] == {"fin_entrainement": "2024-W52", "debut_test": "2025-W01"}
    assert isinstance(config, dict)


def test_fichier_absent(tmp_path):
    with pytest.raises(ConfigError, match="introuvable"):
        load_config(tmp_path / "absent.yaml")


@pytest.mark.parametrize("section", ["departements", "periode", "apis", "chemins", "dlnm"])
def test_champ_manquant(tmp_path, config_brute, section):
    del config_brute[section]
    with pytest.raises(ConfigError, match=section):
        load_config(ecrire(tmp_path, config_brute))


def test_sous_champ_manquant(tmp_path, config_brute):
    del config_brute["dlnm"]["cen"]["o3"]
    with pytest.raises(ConfigError, match=r"dlnm\.cen\.o3"):
        load_config(ecrire(tmp_path, config_brute))


@pytest.mark.parametrize(
    ("chemin", "valeur"),
    [
        (("departements",), [75, 77, 78, 91, 92, 93, 94, 95]),  # entiers au lieu de chaînes
        (("dlnm", "lags_max"), "quatre"),
        (("xgboost", "n_estimators"), 100.5),
        (("apis", "insee"), "pas une adresse"),
    ],
)
def test_type_invalide(tmp_path, config_brute, chemin, valeur):
    cible = config_brute
    for cle in chemin[:-1]:
        cible = cible[cle]
    cible[chemin[-1]] = valeur
    with pytest.raises(ConfigError, match=chemin[0]):
        load_config(ecrire(tmp_path, config_brute))


def test_arglag_degree_superieur_a_lags_max(tmp_path, config_brute):
    config_brute["dlnm"]["arglag_degree"] = 5
    with pytest.raises(ConfigError, match="arglag_degree"):
        load_config(ecrire(tmp_path, config_brute))


@pytest.mark.parametrize(
    ("section", "cle", "valeur", "motif"),
    [
        ("periode", "debut", "2020-01", "AAAA-Www"),
        ("periode", "fin", "2025-W53", "52 semaines"),
        ("periode", "debut", "2027-W01", "postérieur"),
        ("decoupage", "debut_test", "2024-W40", "suivre"),
        ("decoupage", "fin_entrainement", "2019-W10", "hors de la période"),
    ],
)
def test_semaines_incoherentes(tmp_path, config_brute, section, cle, valeur, motif):
    config_brute[section][cle] = valeur
    with pytest.raises(ConfigError, match=motif):
        load_config(ecrire(tmp_path, config_brute))


@pytest.mark.parametrize(
    ("valeur", "motif"),
    [
        (["75", "75", "78", "91", "92", "93", "94", "95"], "double"),
        (["75", "77", "78", "91", "92", "93", "94", "13"], "hors Île-de-France"),
    ],
)
def test_departements_incoherents(tmp_path, config_brute, valeur, motif):
    config_brute["departements"] = valeur
    with pytest.raises(ConfigError, match=motif):
        load_config(ecrire(tmp_path, config_brute))


def test_champ_inconnu_refuse(tmp_path, config_brute):
    config_brute["dlnm"]["lag_max"] = 4  # faute de frappe
    with pytest.raises(ConfigError, match="lag_max"):
        load_config(ecrire(tmp_path, config_brute))


def test_yaml_illisible(tmp_path):
    chemin = tmp_path / "config.yaml"
    chemin.write_text("departements: [75, 77\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="YAML illisible"):
        load_config(chemin)


def test_yaml_pas_un_dictionnaire(tmp_path):
    chemin = tmp_path / "config.yaml"
    chemin.write_text("- 75\n- 77\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="dictionnaire"):
        load_config(chemin)


def test_exemple_memes_sections(config_brute):
    exemple = yaml.safe_load((RACINE / "config.example.yaml").read_text(encoding="utf-8"))

    def cles(d: dict, prefixe: str = "") -> set[str]:
        resultat = set()
        for cle, valeur in d.items():
            nom = f"{prefixe}{cle}"
            resultat |= cles(valeur, f"{nom}.") if isinstance(valeur, dict) else {nom}
        return resultat

    assert cles(exemple) == cles(config_brute)
    assert load_config(RACINE / "config.example.yaml") == load_config()


def test_resultat_non_partage():
    a = load_config()
    b = copy.deepcopy(a)
    a["departements"].append("99")
    assert load_config() == b
