"""Tests de src/ingestion/fetch_oscour.py avec une interface Odissé simulée (PULMO-007)."""

import copy
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
import requests

from src.config.load_config import load_config
from src.ingestion import fetch_oscour as fo

DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]


def lignes_odisse(nb_semaines=10, debut=date(2021, 1, 4), taux=1000.0, manquants=()):
    """Réponse Odissé simulée : 8 départements × nb_semaines × 2 classes d'âge + 1 hors IDF."""
    lignes = []
    for i in range(nb_semaines):
        lundi = debut + timedelta(weeks=i)
        annee, semaine, _ = lundi.isocalendar()
        for dep in DEPARTEMENTS + ["13"]:
            for age in ("Tous âges", "00-14 ans"):
                valeur = None if (dep, i) in manquants else taux + i + int(dep) / 100
                lignes.append(
                    {
                        "semaine": f"{annee}-S{semaine:02d}",
                        "date_complet": lundi.isoformat(),
                        "libgeo": "x",
                        "sursaud_cl_age_gene": age,
                        "taux_passages_asthme_sau": valeur,
                        "dep": dep,
                    }
                )
    return lignes


class Reponse:
    def __init__(self, statut=200, contenu=None):
        self.status_code = statut
        self._contenu = contenu

    def json(self):
        return self._contenu


class Session:
    """Renvoie successivement les réponses (ou lève les exceptions) fournies."""

    def __init__(self, *reponses):
        self.reponses = list(reponses)
        self.appels = []

    def get(self, url, params=None, timeout=None):
        self.appels.append((url, params))
        reponse = self.reponses.pop(0) if len(self.reponses) > 1 else self.reponses[0]
        if isinstance(reponse, Exception):
            raise reponse
        return reponse


@pytest.fixture
def config():
    c = load_config()
    c = copy.deepcopy(c)
    c["periode"] = {"debut": "2021-W01", "fin": "2021-W10"}
    return c


def lire_journal(racine):
    chemin = racine / "logs" / "fetch_oscour.log"
    return [json.loads(ligne) for ligne in chemin.read_text(encoding="utf-8").splitlines()]


def sortie(racine):
    return racine / "data" / "raw" / "oscour" / "oscour_brut.csv"


def test_configuration_valide():
    config = load_config()
    assert config["departements"] == DEPARTEMENTS
    assert config["apis"]["odisse"].startswith("https://odisse.santepubliquefrance.fr")


def test_reponse_200_produit_le_csv(tmp_path, config):
    session = Session(Reponse(200, lignes_odisse()))
    assert fo.executer(config, session, attendre=lambda s: None, racine=tmp_path) == 0
    texte = sortie(tmp_path).read_text(encoding="utf-8")
    entetes, *lignes = texte.splitlines()
    assert entetes == ",".join(fo.COLONNES)
    assert len(lignes) == 8 * 10
    premiere = lignes[0].split(",")
    assert premiere[:4] == ["2021-W01", "2021-01-04", "75", "Tous âges"]
    assert lignes[-1].startswith("2021-W10,2021-03-08,95,")
    assert '"75", "77", "78", "91", "92", "93", "94", "95"' in session.appels[0][1]["where"]
    assert "\r" not in texte


def test_erreur_500_puis_reprise(tmp_path, config):
    attentes = []
    session = Session(Reponse(500), Reponse(429), Reponse(200, lignes_odisse()))
    assert fo.executer(config, session, attendre=attentes.append, racine=tmp_path) == 0
    assert attentes == [4, 8]
    assert sortie(tmp_path).exists()


def test_echec_definitif_apres_quatre_reprises(tmp_path, config):
    attentes = []
    session = Session(requests.ConnectionError("adresse invalide"))
    assert fo.executer(config, session, attendre=attentes.append, racine=tmp_path) == 1
    assert attentes == [4, 8, 16, 32]
    assert len(session.appels) == 5
    journal = lire_journal(tmp_path)
    assert [e["attente_secondes"] for e in journal if "attente_secondes" in e] == [4, 8, 16, 32]
    assert journal[-1]["niveau"] == "ERROR"
    assert not sortie(tmp_path).exists()


def test_erreur_404_sans_reprise(tmp_path, config):
    attentes = []
    session = Session(Reponse(404))
    assert fo.executer(config, session, attendre=attentes.append, racine=tmp_path) == 1
    assert attentes == [] and len(session.appels) == 1


def test_idempotence(tmp_path, config):
    for _ in range(2):
        fo.executer(config, Session(Reponse(200, lignes_odisse())), lambda s: None, tmp_path)
        empreinte = hashlib.md5(sortie(tmp_path).read_bytes()).hexdigest()
    premiere = empreinte
    fo.executer(
        config, Session(Reponse(200, list(reversed(lignes_odisse())))), lambda s: None, tmp_path
    )
    assert hashlib.md5(sortie(tmp_path).read_bytes()).hexdigest() == premiere
    messages = [e["message"] for e in lire_journal(tmp_path)]
    assert messages.count("fichier identique à l'exécution précédente") == 2


def test_revision_signalee(tmp_path, config):
    fo.executer(config, Session(Reponse(200, lignes_odisse())), lambda s: None, tmp_path)
    fo.executer(config, Session(Reponse(200, lignes_odisse(taux=2000.0))), lambda s: None, tmp_path)
    revision = [e for e in lire_journal(tmp_path) if "révisées" in e["message"]]
    assert len(revision) == 1 and revision[0]["lignes_nouvelles_ou_modifiees"] == 80


def test_valeurs_manquantes(tmp_path, config):
    brut = lignes_odisse(manquants={("75", 3), ("93", 7)})
    assert fo.executer(config, Session(Reponse(200, brut)), lambda s: None, tmp_path) == 0
    lignes = sortie(tmp_path).read_text(encoding="utf-8").splitlines()[1:]
    assert sum(lg.endswith(",") for lg in lignes) == 2
    part = [e for e in lire_journal(tmp_path) if e["message"] == "part de cellules manquantes"]
    assert part[0]["part_manquante"] == pytest.approx(2 / (80 * 5), abs=1e-6)


def test_journal_json_lines(tmp_path, config):
    fo.executer(config, Session(Reponse(200, lignes_odisse())), lambda s: None, tmp_path)
    journal = lire_journal(tmp_path)
    assert len(journal) >= 10
    for entree in journal:
        assert {"horodatage", "niveau", "message", "nb_lignes_downloaded", "duree_secondes"} <= set(
            entree
        )
        assert "T" in entree["horodatage"] and entree["horodatage"].endswith("+00:00")
    assert journal[-1]["nb_lignes_downloaded"] == 9 * 10 * 2


def test_semaines_hors_periode_et_couverture(tmp_path, config):
    config["periode"] = {"debut": "2021-W02", "fin": "2021-W08"}
    brut = [lg for lg in lignes_odisse() if not (lg["dep"] == "77" and lg["semaine"] == "2021-S05")]
    assert fo.executer(config, Session(Reponse(200, brut)), lambda s: None, tmp_path) == 0
    lignes = sortie(tmp_path).read_text(encoding="utf-8").splitlines()[1:]
    assert len(lignes) == 8 * 7 - 1
    journal = lire_journal(tmp_path)
    au_dela = [e for e in journal if "après periode.fin" in e["message"]]
    assert au_dela[0]["semaines"] == ["2021-W09", "2021-W10"]
    cov77 = next(e for e in journal if e.get("departement") == "77")
    assert cov77["semaines_manquantes"] == ["2021-W05"] and cov77["niveau"] == "WARNING"


@pytest.mark.parametrize(
    ("modification", "motif"),
    [
        ({"semaine": "2021-01"}, "format attendu"),
        ({"date_complet": "2021-01-05"}, "incohérente"),
        ({"date_complet": "pas une date"}, "date_complet invalide"),
        ({"taux_passages_asthme_sau": -3}, "négatif"),
        ({"taux_passages_asthme_sau": "abc"}, "non numérique"),
    ],
)
def test_donnees_incoherentes(tmp_path, config, modification, motif):
    brut = lignes_odisse()
    brut[0].update(modification)
    assert fo.executer(config, Session(Reponse(200, brut)), lambda s: None, tmp_path) == 1
    assert motif in lire_journal(tmp_path)[-1]["erreur"]


def test_doublon_refuse(tmp_path, config):
    brut = lignes_odisse()
    brut.append(dict(brut[0]))
    assert fo.executer(config, Session(Reponse(200, brut)), lambda s: None, tmp_path) == 1


@pytest.mark.parametrize("contenu", [{"erreur": "pas une liste"}, []])
def test_reponse_inexploitable(tmp_path, config, contenu):
    assert fo.executer(config, Session(Reponse(200, contenu)), lambda s: None, tmp_path) == 1


def test_semaines_entre_annee_a_53_semaines():
    semaines = fo.semaines_entre("2026-W52", "2027-W01")
    assert semaines == ["2026-W52", "2026-W53", "2027-W01"]


def test_en_taux():
    assert fo.en_taux("12.5") == 12.5
    assert fo.en_taux(None) is None and fo.en_taux("") is None
    assert fo.en_taux(float("nan")) is None
    with pytest.raises(fo.ErreurDonnees):
        fo.en_taux(float("inf"))


def test_main_configuration_invalide(tmp_path, capsys):
    assert fo.main(["--config", str(tmp_path / "absente.yaml")]) == 2
    assert "Configuration invalide" in capsys.readouterr().err


def test_main_appelle_executer(monkeypatch):
    appels = []
    monkeypatch.setattr(fo, "executer", lambda config: appels.append(config) or 0)
    assert fo.main([]) == 0
    assert appels[0]["departements"] == DEPARTEMENTS


FIXTURES = Path(__file__).parent / "fixtures"


def _via_requests_get(mocker, *reponses):
    """Branche requests.Session().get sur requests.get, avec les réponses données."""
    reste = list(reponses)

    def get(url, params=None, timeout=None):
        reponse = reste.pop(0) if len(reste) > 1 else reste[0]
        if isinstance(reponse, Exception):
            raise reponse
        return reponse

    mocker.patch("requests.get", side_effect=get)

    class SessionGet:
        def get(self, url, params=None, timeout=None):
            return requests.get(url, params=params, timeout=timeout)

    mocker.patch("requests.Session", return_value=SessionGet())


def _charger(nom):
    return json.loads((FIXTURES / nom).read_text(encoding="utf-8"))


def test_fixture_json_produit_un_csv(tmp_path, config, mocker):
    _via_requests_get(mocker, Reponse(200, _charger("odisse_reponse.json")))
    assert fo.executer(config, attendre=lambda s: None, racine=tmp_path) == 0
    entetes, *lignes = sortie(tmp_path).read_text(encoding="utf-8").splitlines()
    assert entetes.split(",") == fo.COLONNES
    assert len(lignes) == 8 * 2
    assert all(len(lg.split(",")[0]) == 8 and "-W" in lg.split(",")[0] for lg in lignes)
    assert lignes[0].split(",")[:4] == ["2021-W01", "2021-01-04", "75", "Tous âges"]


def test_erreur_429_nouvelle_tentative(tmp_path, config, mocker):
    sommeil = mocker.patch("time.sleep")
    brut = _charger("odisse_reponse.json")
    _via_requests_get(mocker, Reponse(429), Reponse(200, brut))
    assert fo.executer(config, attendre=sommeil, racine=tmp_path) == 0
    assert [appel.args[0] for appel in sommeil.call_args_list] == [4]
    assert sortie(tmp_path).is_file()


def test_erreur_500_quatre_reprises_puis_exception(tmp_path, config, mocker):
    sommeil = mocker.patch("time.sleep")
    _via_requests_get(mocker, *[Reponse(500) for _ in range(5)])
    assert fo.executer(config, attendre=sommeil, racine=tmp_path) == 1
    assert [appel.args[0] for appel in sommeil.call_args_list] == [4, 8, 16, 32]
    journal = lire_journal(tmp_path)
    assert journal[-1]["niveau"] == "ERROR"
    assert "échec après 4 reprises" in journal[-1]["erreur"]
    assert not sortie(tmp_path).exists()


def test_expiration_de_delai_nouvelle_tentative(tmp_path, config, mocker):
    sommeil = mocker.patch("time.sleep")
    _via_requests_get(
        mocker, requests.Timeout("expiration"), Reponse(200, _charger("odisse_reponse.json"))
    )
    assert fo.executer(config, attendre=sommeil, racine=tmp_path) == 0
    assert [appel.args[0] for appel in sommeil.call_args_list] == [4]
    assert sortie(tmp_path).is_file()


def test_taux_vides_avertissement_sans_echec(tmp_path, config, mocker):
    _via_requests_get(mocker, Reponse(200, _charger("odisse_taux_vides.json")))
    assert fo.executer(config, attendre=lambda s: None, racine=tmp_path) == 0
    journal = lire_journal(tmp_path)
    avertissement = [e for e in journal if e["message"] == "part de cellules manquantes"]
    assert avertissement[0]["niveau"] == "WARNING"
    assert sortie(tmp_path).is_file()


def test_liste_vide_journalisee(tmp_path, config, mocker):
    _via_requests_get(mocker, Reponse(200, _charger("odisse_liste_vide.json")))
    assert fo.executer(config, attendre=lambda s: None, racine=tmp_path) == 1
    assert "aucune ligne retenue" in lire_journal(tmp_path)[-1]["message"]


def test_objet_vide_journalise(tmp_path, config, mocker):
    _via_requests_get(mocker, Reponse(200, _charger("odisse_objet_vide.json")))
    assert fo.executer(config, attendre=lambda s: None, racine=tmp_path) == 1
    assert "pas une liste" in lire_journal(tmp_path)[-1]["erreur"]


def test_idempotence_via_requests_get(tmp_path, config, mocker):
    for _ in range(2):
        _via_requests_get(mocker, Reponse(200, _charger("odisse_reponse.json")))
        assert fo.executer(config, attendre=lambda s: None, racine=tmp_path) == 0
    messages = [e["message"] for e in lire_journal(tmp_path)]
    assert "fichier identique à l'exécution précédente" in messages


def test_fixtures_json_et_netcdf():
    assert list(FIXTURES.glob("*.json")) and list(FIXTURES.glob("*.nc"))
