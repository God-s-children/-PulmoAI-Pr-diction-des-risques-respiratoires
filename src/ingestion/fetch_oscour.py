"""Téléchargement des taux hebdomadaires d'asthme aux urgences en Île-de-France (PULMO-007).

Source : Odissé (Santé publique France), jeu
asthme-passages-aux-urgences-et-actes-sos-medecins-dep, champ taux_passages_asthme_sau
(taux pour 100 000 passages aux urgences), classe d'âge « Tous âges ».

Usage (à la racine du projet) :
    python src/ingestion/fetch_oscour.py --config config/config.yaml

Sortie : data/raw/oscour/oscour_brut.csv, trié par departement puis semaine,
identique octet pour octet d'une exécution à l'autre si la source n'a pas changé.
Journal : logs/fetch_oscour.log, au format JSON Lines.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import requests

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/ingestion/fetch_oscour.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config

JEU = "asthme-passages-aux-urgences-et-actes-sos-medecins-dep"
CLASSE_AGE = "Tous âges"
COLONNES = [
    "semaine",
    "date_complet",
    "departement",
    "sursaud_cl_age_gene",
    "taux_passages_asthme_sau",
]
DELAIS_REPRISE = (4, 8, 16, 32)
DELAI_REQUETE = 120
SORTIE_RELATIVE = Path("oscour") / "oscour_brut.csv"
JOURNAL_RELATIF = Path("fetch_oscour.log")


class ErreurTelechargement(Exception):
    """Échec définitif du téléchargement après toutes les reprises."""


class ErreurDonnees(Exception):
    """Données sources incohérentes (semaine, département ou taux invalide)."""


class Journal:
    """Écrit un objet JSON par ligne avec horodatage, niveau, message et compteurs."""

    def __init__(self, chemin: Path, horloge: Callable[[], float] = time.monotonic):
        self.chemin = chemin
        self.horloge = horloge
        self.debut = horloge()
        self.nb_lignes_downloaded = 0
        chemin.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, niveau: str, message: str, **details: Any) -> None:
        enregistrement = {
            "horodatage": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "niveau": niveau,
            "message": message,
            "nb_lignes_downloaded": self.nb_lignes_downloaded,
            "duree_secondes": round(self.horloge() - self.debut, 3),
            **details,
        }
        with self.chemin.open("a", encoding="utf-8") as fichier:
            fichier.write(json.dumps(enregistrement, ensure_ascii=False) + "\n")


def semaine_iso(valeur: str) -> str:
    """Convertit la semaine Odissé AAAA-Sww (ou AAAA-Www) au format ISO AAAA-Www."""
    texte = str(valeur).strip()
    if (
        len(texte) != 8
        or texte[4] != "-"
        or texte[5] not in "SW"
        or not (texte[:4].isdigit() and texte[6:].isdigit())
    ):
        raise ErreurDonnees(f"semaine '{valeur}' : format attendu AAAA-Sww ou AAAA-Www")
    return f"{texte[:4]}-W{texte[6:]}"


def semaine_de_date(jour: date) -> str:
    annee, semaine, _ = jour.isocalendar()
    return f"{annee}-W{semaine:02d}"


def semaines_entre(debut: str, fin: str) -> list[str]:
    """Liste des semaines ISO de debut à fin incluses."""
    courant = date.fromisocalendar(int(debut[:4]), int(debut[6:]), 1)
    dernier = date.fromisocalendar(int(fin[:4]), int(fin[6:]), 1)
    semaines = []
    while courant <= dernier:
        semaines.append(semaine_de_date(courant))
        courant = date.fromordinal(courant.toordinal() + 7)
    return semaines


def requete_avec_reprise(
    session: Any,
    url: str,
    params: dict,
    journal: Journal,
    attendre: Callable[[float], None] = time.sleep,
) -> Any:
    """GET avec reprise après 4, 8, 16 et 32 secondes sur erreur réseau, 429 ou 5xx."""
    for tentative in range(len(DELAIS_REPRISE) + 1):
        if tentative:
            delai = DELAIS_REPRISE[tentative - 1]
            journal(
                "WARNING",
                "nouvelle tentative après attente",
                tentative=tentative,
                attente_secondes=delai,
            )
            attendre(delai)
        try:
            reponse = session.get(url, params=params, timeout=DELAI_REQUETE)
        except (requests.ConnectionError, requests.Timeout) as exc:
            journal("WARNING", "erreur réseau", tentative=tentative, erreur=type(exc).__name__)
            continue
        if reponse.status_code == 429 or reponse.status_code >= 500:
            journal(
                "WARNING",
                "réponse HTTP à reprendre",
                tentative=tentative,
                statut_http=reponse.status_code,
            )
            continue
        if reponse.status_code != 200:
            raise ErreurTelechargement(f"réponse HTTP {reponse.status_code} non récupérable")
        return reponse.json()
    raise ErreurTelechargement(f"échec après {len(DELAIS_REPRISE)} reprises : {url}")


def en_taux(valeur: Any) -> float | None:
    if valeur is None or valeur == "":
        return None
    try:
        taux = float(valeur)
    except (TypeError, ValueError) as exc:
        raise ErreurDonnees(f"taux '{valeur}' non numérique") from exc
    if math.isnan(taux):
        return None
    if taux < 0 or math.isinf(taux):
        raise ErreurDonnees(f"taux '{valeur}' négatif ou infini")
    return taux


def transformer(
    brut: list[dict], departements: list[str], debut: str, fin: str
) -> tuple[list[dict], list[str]]:
    """Filtre, convertit et trie les lignes. Renvoie aussi les semaines publiées après fin."""
    lignes, au_dela = [], set()
    for ligne in brut:
        departement = str(ligne.get("dep", "")).zfill(2)
        if departement not in departements or ligne.get("sursaud_cl_age_gene") != CLASSE_AGE:
            continue
        semaine = semaine_iso(ligne.get("semaine", ""))
        try:
            lundi = date.fromisoformat(str(ligne.get("date_complet")))
        except ValueError as exc:
            raise ErreurDonnees(f"date_complet invalide pour {departement} {semaine}") from exc
        if semaine_de_date(lundi) != semaine or lundi.weekday() != 0:
            raise ErreurDonnees(f"date_complet {lundi} incohérente avec la semaine {semaine}")
        if semaine < debut:
            continue
        if semaine > fin:
            au_dela.add(semaine)
            continue
        lignes.append(
            {
                "semaine": semaine,
                "date_complet": lundi.isoformat(),
                "departement": departement,
                "sursaud_cl_age_gene": CLASSE_AGE,
                "taux_passages_asthme_sau": en_taux(ligne.get("taux_passages_asthme_sau")),
            }
        )
    cles = [(lg["departement"], lg["semaine"]) for lg in lignes]
    if len(set(cles)) != len(cles):
        raise ErreurDonnees("plusieurs lignes pour un même département et une même semaine")
    lignes.sort(key=lambda lg: (lg["departement"], lg["semaine"]))
    return lignes, sorted(au_dela)


def en_csv(lignes: list[dict]) -> bytes:
    """Sérialisation déterministe : séparateur virgule, fin de ligne LF, taux en repr()."""
    sortie = [",".join(COLONNES)]
    for ligne in lignes:
        taux = ligne["taux_passages_asthme_sau"]
        valeurs = [*(ligne[c] for c in COLONNES[:-1]), "" if taux is None else repr(taux)]
        sortie.append(",".join(valeurs))
    return ("\n".join(sortie) + "\n").encode("utf-8")


def ecrire_si_change(chemin: Path, contenu: bytes, journal: Journal) -> bool:
    """Écrit le fichier ; signale une révision si l'ancien contenu différait."""
    nouveau = hashlib.md5(contenu).hexdigest()
    if chemin.exists():
        ancien = chemin.read_bytes()
        if ancien == contenu:
            journal("INFO", "fichier identique à l'exécution précédente", md5=nouveau)
            return False
        anciennes = set(ancien.decode("utf-8").splitlines())
        modifiees = sum(1 for lg in contenu.decode("utf-8").splitlines() if lg not in anciennes)
        journal(
            "WARNING",
            "données révisées par la source depuis l'exécution précédente",
            md5_ancien=hashlib.md5(ancien).hexdigest(),
            md5=nouveau,
            lignes_nouvelles_ou_modifiees=modifiees,
        )
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)
    journal("INFO", "fichier écrit", chemin=str(chemin), md5=nouveau)
    return True


def controler(lignes: list[dict], departements: list[str], debut: str, journal: Journal) -> float:
    """Journalise la couverture par département et renvoie la part de cellules manquantes."""
    derniere = max((lg["semaine"] for lg in lignes), default=debut)
    attendues = set(semaines_entre(debut, derniere))
    for departement in departements:
        presentes = {lg["semaine"] for lg in lignes if lg["departement"] == departement}
        manquantes = sorted(attendues - presentes)
        journal(
            "INFO" if not manquantes else "WARNING",
            "couverture du département",
            departement=departement,
            semaines=len(presentes),
            attendues=len(attendues),
            semaines_manquantes=manquantes[:20],
        )
    cellules = len(lignes) * len(COLONNES)
    manquantes = sum(lg["taux_passages_asthme_sau"] is None for lg in lignes)
    part = manquantes / cellules if cellules else 1.0
    journal(
        "INFO" if part < 0.02 else "WARNING",
        "part de cellules manquantes",
        part_manquante=round(part, 6),
        derniere_semaine=derniere,
    )
    return part


def executer(
    config: dict,
    session: Any = None,
    attendre: Callable[[float], None] = time.sleep,
    racine: Path = RACINE,
) -> int:
    journal = Journal(racine / config["chemins"]["logs"] / JOURNAL_RELATIF)
    sortie = racine / config["chemins"]["data_raw"] / SORTIE_RELATIVE
    departements, periode = config["departements"], config["periode"]
    journal(
        "INFO",
        "début du téléchargement Odissé",
        jeu=JEU,
        departements=departements,
        debut=periode["debut"],
        fin=periode["fin"],
    )
    session = session or requests.Session()
    url = f"{config['apis']['odisse'].rstrip('/')}/catalog/datasets/{JEU}/exports/json"
    filtre = "dep in (" + ", ".join(f'"{d}"' for d in departements) + ")"
    try:
        brut = requete_avec_reprise(session, url, {"where": filtre}, journal, attendre)
        if not isinstance(brut, list):
            raise ErreurDonnees("la réponse de l'API n'est pas une liste JSON")
        journal.nb_lignes_downloaded = len(brut)
        journal("INFO", "réponse reçue", url=url)
        lignes, au_dela = transformer(brut, departements, periode["debut"], periode["fin"])
    except (ErreurTelechargement, ErreurDonnees) as exc:
        journal("ERROR", "téléchargement interrompu", erreur=str(exc))
        return 1
    journal(
        "INFO",
        "lignes retenues (Tous âges, période de la configuration)",
        nb_lignes_retenues=len(lignes),
    )
    if au_dela:
        journal(
            "WARNING",
            "semaines publiées après periode.fin : avancer periode.fin dans la configuration",
            semaines=au_dela,
        )
    if not lignes:
        journal("ERROR", "aucune ligne retenue")
        return 1
    controler(lignes, departements, periode["debut"], journal)
    ecrire_si_change(sortie, en_csv(lignes), journal)
    journal("INFO", "fin du téléchargement", nb_lignes_retenues=len(lignes))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config",
        default=str(RACINE / "config" / "config.yaml"),
        help="chemin du fichier de configuration",
    )
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration invalide : {exc}", file=sys.stderr)
        return 2
    return executer(config)


if __name__ == "__main__":
    sys.exit(main())
