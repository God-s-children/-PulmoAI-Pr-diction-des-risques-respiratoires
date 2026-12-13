"""Tests de src/processing/clean_oscour.py (PULMO-008)."""

import copy
import hashlib
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

from src.config.load_config import load_config
from src.processing import clean_oscour as co

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
SECTIONS = [
    "## Couverture par département",
    "## Valeurs manquantes",
    "## Valeurs aberrantes",
    "## Valeurs masquées et traitement",
    "### Traitement valeurs masquées",
    "## Départements exclus",
]


def brut(nb_semaines=100, retirer=(), valeurs=None):
    """Tableau brut simulé : taux régulier, sans valeur aberrante, pour 8 départements."""
    lignes = []
    for dep in DEPARTEMENTS:
        for i in range(nb_semaines):
            lundi = date(2021, 1, 4) + timedelta(weeks=i)
            annee, numero, _ = lundi.isocalendar()
            semaine = f"{annee}-W{numero:02d}"
            if (dep, semaine) in retirer:
                continue
            taux = 1000.0 + 100.0 * ((i % 10) - 4.5) + int(dep)
            if valeurs and (dep, i) in valeurs:
                taux = valeurs[(dep, i)]
            lignes.append([semaine, lundi.isoformat(), dep, "Tous âges", taux])
    return pd.DataFrame(lignes, columns=co.COLONNES_SORTIE[:5])


def semaine(i):
    annee, numero, _ = (date(2021, 1, 4) + timedelta(weeks=i)).isocalendar()
    return f"{annee}-W{numero:02d}"


def bilan(bilans, dep):
    return next(b for b in bilans if b.departement == dep)


@pytest.fixture
def config():
    c = copy.deepcopy(load_config())
    c["periode"]["debut"] = "2021-W01"
    return c


def test_coherence_temporelle_trous():
    retirer = {("75", semaine(i)) for i in (10, 11, 12, 40)} | {("77", semaine(5))}
    propre, bilans, attendues = co.nettoyer(brut(retirer=retirer), DEPARTEMENTS, "2021-W01")
    assert len(attendues) == 100
    b75 = bilan(bilans, "75")
    assert b75.manquantes == sorted(semaine(i) for i in (10, 11, 12, 40))
    assert b75.trous == [(semaine(10), semaine(12), 3)]
    assert bilan(bilans, "77").trous == []  # 1 semaine manquante : pas un trou
    assert len(propre) == 800 - 5


def test_trou_en_fin_de_serie():
    manquantes = [semaine(i) for i in (97, 98, 99)]
    attendues = [semaine(i) for i in range(100)]
    assert co.trous_consecutifs(manquantes, attendues) == [(semaine(97), semaine(99), 3)]
    assert co.trous_consecutifs([], attendues) == []


def test_outliers_score_z_conserves():
    propre, bilans, _ = co.nettoyer(brut(valeurs={("91", 50): 9000.0}), DEPARTEMENTS, "2021-W01")
    ligne = propre[(propre.departement == "91") & (propre.semaine == semaine(50))].iloc[0]
    assert bool(ligne.is_outlier) and ligne.z_score > 3
    assert ligne.taux_passages_asthme_sau == 9000.0  # valeur conservée
    assert propre.is_outlier.sum() == 1 and bilan(bilans, "91").outliers == 1
    assert propre.is_outlier.mean() < 0.01


@pytest.mark.parametrize(
    ("nb_masquees", "traitement", "lignes_91", "imputees", "masquees"),
    [
        (1, "imputation", 100, 1, 0),  # 1 % : médiane du département
        (3, "exclusion", 97, 0, 0),  # 3 % : lignes retirées
        (8, "conservation", 100, 0, 8),  # 8 % : taux vidé, is_masked
    ],
)
def test_regle_valeurs_masquees(nb_masquees, traitement, lignes_91, imputees, masquees):
    codes = [None, 0.0, -1.0, 99999.0, 200000.0]  # absent, nul, sentinelles, impossible
    valeurs = {("91", i): codes[i % len(codes)] for i in range(nb_masquees)}
    propre, bilans, _ = co.nettoyer(brut(valeurs=valeurs), DEPARTEMENTS, "2021-W01")
    b = bilan(bilans, "91")
    assert b.masquees == nb_masquees and b.traitement.startswith(traitement)
    d91 = propre[propre.departement == "91"]
    assert len(d91) == lignes_91
    assert d91.is_imputed.sum() == imputees and d91.is_masked.sum() == masquees
    if imputees:
        attendu = brut()[lambda d: d.departement == "91"].iloc[1:].taux_passages_asthme_sau.median()
        assert d91.iloc[0].taux_passages_asthme_sau == attendu
    if masquees:
        assert d91[d91.is_masked].taux_passages_asthme_sau.isna().all()
    assert bilan(bilans, "75").traitement == "aucun"


def test_departement_exclu_si_couverture_faible():
    retirer = {("95", semaine(i)) for i in range(25)}  # 75 % de couverture
    propre, bilans, _ = co.nettoyer(brut(retirer=retirer), DEPARTEMENTS, "2021-W01")
    assert bilan(bilans, "95").exclu and bilan(bilans, "95").couverture == 0.75
    assert "95" not in set(propre.departement)
    assert sorted(set(propre.departement)) == DEPARTEMENTS[:-1]


def test_departements_conserves(tmp_path, config):
    chemin = tmp_path / config["chemins"]["data_raw"] / co.ENTREE_RELATIVE
    chemin.parent.mkdir(parents=True)
    brut().to_csv(chemin, index=False)
    assert co.executer(config, racine=tmp_path) == 0
    propre = pd.read_csv(tmp_path / "data/clean/oscour_clean.csv", dtype={"departement": str})
    assert sorted(propre.departement.unique()) == DEPARTEMENTS
    assert list(propre.columns) == co.COLONNES_SORTIE
    assert propre.equals(propre.sort_values(["departement", "semaine"]).reset_index(drop=True))


def test_rapport_cree(tmp_path, config):
    chemin = tmp_path / config["chemins"]["data_raw"] / co.ENTREE_RELATIVE
    chemin.parent.mkdir(parents=True)
    brut(retirer={("95", semaine(i)) for i in range(25)}, valeurs={("91", 3): 0.0}).to_csv(
        chemin, index=False
    )
    assert co.executer(config, racine=tmp_path) == 0
    texte = (tmp_path / "docs/rapports/qualite_oscour.md").read_text(encoding="utf-8")
    assert len(texte.splitlines()) >= 80
    for section in SECTIONS:
        assert section in texte
    assert "| 95 | 75,00 % |" in texte  # département exclu listé
    assert "imputation par la médiane" in texte


def test_rapport_sans_exclusion_ni_masque():
    propre, bilans, attendues = co.nettoyer(brut(), DEPARTEMENTS, "2021-W01")
    texte = co.rapport(propre, bilans, attendues, "abc", 800)
    assert "Aucun département exclu. Couverture la plus basse observée : 100,00 %." in texte
    assert "aucune valeur masquée" in texte and "Aucune valeur signalée." in texte


def test_idempotence(tmp_path, config):
    chemin = tmp_path / config["chemins"]["data_raw"] / co.ENTREE_RELATIVE
    chemin.parent.mkdir(parents=True)
    brut(valeurs={("93", 7): 8000.0}).to_csv(chemin, index=False)
    empreintes = []
    for _ in range(2):
        co.executer(config, racine=tmp_path)
        empreintes.append(
            tuple(
                hashlib.md5((tmp_path / f).read_bytes()).hexdigest()
                for f in ("data/clean/oscour_clean.csv", "docs/rapports/qualite_oscour.md")
            )
        )
    assert empreintes[0] == empreintes[1]
    assert empreintes[0][0] != hashlib.md5(chemin.read_bytes()).hexdigest()


def test_fichier_brut_absent(tmp_path, config):
    assert co.executer(config, racine=tmp_path) == 1


def test_main(monkeypatch, tmp_path, capsys):
    assert co.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err
    monkeypatch.setattr(co, "executer", lambda config: 0)
    assert co.main([]) == 0


def test_echantillon_brut_cent_lignes(tmp_path, config):
    """100 lignes pour le 75 et le 77, de 2024-W01 à 2024-W20, puis schéma du CSV nettoyé."""
    source = Path(__file__).parent / "fixtures" / "oscour_brut_sample.csv"
    tableau = pd.read_csv(source, dtype={"departement": str})
    assert len(tableau) == 100
    assert set(tableau.departement) == {"75", "77"}
    assert tableau.semaine.min() == "2024-W01" and tableau.semaine.max() == "2024-W20"
    config["periode"]["debut"] = "2024-W01"
    config["departements"] = ["75", "77"]
    chemin = tmp_path / config["chemins"]["data_raw"] / co.ENTREE_RELATIVE
    chemin.parent.mkdir(parents=True)
    chemin.write_bytes(source.read_bytes())
    assert co.executer(config, racine=tmp_path) == 0
    propre = pd.read_csv(tmp_path / "data/clean/oscour_clean.csv", dtype={"departement": str})
    assert list(propre.columns) == co.COLONNES_SORTIE
    assert set(propre.departement) == {"75", "77"}
    assert (tmp_path / "docs/rapports/qualite_oscour.md").is_file()


def test_nettoyer_sans_donnees():
    vide = brut().iloc[0:0]
    propre, bilans, _ = co.nettoyer(vide, DEPARTEMENTS, "2021-W01")
    assert propre.empty and all(b.exclu for b in bilans)
