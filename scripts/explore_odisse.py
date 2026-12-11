"""Exploration de l'API Odissé pour la décision taux / effectifs (PULMO-006).

Le script :
1. sauvegarde un échantillon de 10 lignes dans data/api_tests/oscour_sample.json ;
2. récupère la description officielle des champs du jeu de données ;
3. cherche dans le catalogue Odissé des jeux complémentaires (effectifs, dénominateur) ;
4. télécharge la série complète des 8 départements d'Île-de-France ;
5. calcule la médiane des taux, le test de Shapiro et Wilk sur log(taux + 1)
   et trace l'histogramme dans docs/figures/oscour_log_taux_hist.png ;
6. écrit le résumé dans data/api_tests/oscour_analyse.json et l'affiche.

Usage (à la racine du projet, venv activé) :
    python scripts/explore_odisse.py
"""

from __future__ import annotations

import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from src.config.load_config import load_config

JEU = "asthme-passages-aux-urgences-et-actes-sos-medecins-dep"
DOSSIER = RACINE / "data" / "api_tests"
FIGURE = RACINE / "docs" / "figures" / "oscour_log_taux_hist.png"
DELAI = 120

CANDIDATS_DEP = ("dep", "departement", "code_dep", "code_departement", "num_dep")
CANDIDATS_AGE = ("sursaud_cl_age_gene", "classe_d_age", "cl_age", "classe_age")
CANDIDATS_SEMAINE = ("semaine", "date_complet", "annee_semaine")
CANDIDAT_TAUX = "taux_passages_asthme_sau"
MOTS_EFFECTIFS = ("nb", "nombre", "effectif", "count", "total", "denominateur")
TOUS_AGES = "Tous âges"


def trouver_champ(champs: list[str], candidats: tuple[str, ...]) -> str | None:
    """Renvoie le premier candidat présent (comparaison insensible à la casse)."""
    minuscules = {c.lower(): c for c in champs}
    for candidat in candidats:
        if candidat in minuscules:
            return minuscules[candidat]
    return None


def champ_taux(champs: list[str]) -> str | None:
    """Champ du taux de passages aux urgences (SAU) pour asthme."""
    if CANDIDAT_TAUX in champs:
        return CANDIDAT_TAUX
    sau = [c for c in champs if "taux" in c.lower() and "sau" in c.lower()]
    return sau[0] if sau else None


def champs_effectifs(champs: list[str]) -> list[str]:
    """Champs dont le nom évoque un effectif ou un dénominateur."""
    return [c for c in champs if any(m in c.lower() for m in MOTS_EFFECTIFS)]


def en_nombre(valeur) -> float | None:
    if valeur is None or valeur == "":
        return None
    try:
        nombre = float(valeur)
    except (TypeError, ValueError):
        return None
    return nombre if math.isfinite(nombre) else None


def resumer(valeurs: list[float]) -> dict:
    """Statistiques descriptives d'une série de taux."""
    if not valeurs:
        return {"n": 0}
    ordonnees = sorted(valeurs)
    return {
        "n": len(valeurs),
        "min": round(ordonnees[0], 1),
        "p05": round(ordonnees[int(0.05 * (len(ordonnees) - 1))], 1),
        "mediane": round(statistics.median(ordonnees), 1),
        "p95": round(ordonnees[int(0.95 * (len(ordonnees) - 1))], 1),
        "max": round(ordonnees[-1], 1),
        "part_zeros": round(sum(v == 0 for v in valeurs) / len(valeurs), 4),
    }


def shapiro_log(valeurs: list[float]) -> dict:
    """Test de Shapiro et Wilk sur log(taux + 1), limité à 5000 valeurs (limite de scipy)."""
    from scipy import stats

    logs = [math.log(v + 1) for v in valeurs][:5000]
    if len(logs) < 3:
        return {"n": len(logs), "W": None, "p_value": None}
    resultat = stats.shapiro(logs)
    return {
        "n": len(logs),
        "W": round(float(resultat.statistic), 4),
        "p_value": float(resultat.pvalue),
        "asymetrie": round(float(stats.skew(logs)), 3),
        "aplatissement_exces": round(float(stats.kurtosis(logs)), 3),
    }


def obtenir(url: str, **params) -> object:
    reponse = requests.get(url, params=params, timeout=DELAI)
    reponse.raise_for_status()
    return reponse.json()


def tracer_histogramme(valeurs: list[float], chemin: Path, titre: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    chemin.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.hist([math.log(v + 1) for v in valeurs], bins=40, color="#4C72B0", edgecolor="white")
    ax.set_xlabel("log(taux + 1), taux pour 100 000 passages")
    ax.set_ylabel("Nombre de semaines × départements")
    ax.set_title(titre)
    fig.tight_layout()
    fig.savefig(chemin, dpi=120)
    plt.close(fig)


def main() -> int:
    config = load_config()
    base = config["apis"]["odisse"].rstrip("/")
    departements = config["departements"]
    DOSSIER.mkdir(parents=True, exist_ok=True)
    resume: dict = {"jeu": JEU}

    # 1. Échantillon de 10 lignes (critère du ticket)
    echantillon = obtenir(f"{base}/catalog/datasets/{JEU}/exports/json", limit=10)
    if not isinstance(echantillon, list) or not echantillon:
        print("ERREUR : l'échantillon renvoyé est vide ou n'est pas une liste JSON")
        return 1
    (DOSSIER / "oscour_sample.json").write_text(
        json.dumps(echantillon, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    champs = list(echantillon[0].keys())
    print(f"[1] Échantillon : {len(echantillon)} lignes, champs = {champs}")

    # 2. Description officielle des champs
    meta = obtenir(f"{base}/catalog/datasets/{JEU}")
    description = [
        {
            "nom": f.get("name"),
            "libelle": f.get("label"),
            "type": f.get("type"),
            "description": (f.get("description") or "").strip(),
        }
        for f in meta.get("fields", [])
    ]
    (DOSSIER / "oscour_fields.json").write_text(
        json.dumps(description, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    resume["champs"] = description
    print("[2] Champs déclarés :")
    for f in description:
        print(f"    - {f['nom']} ({f['type']}) : {f['libelle']} {f['description'][:120]}")

    # 3. Jeux complémentaires dans le catalogue
    complementaires = []
    for terme in ("asthme", "passages aux urgences", "oscour", "sursaud"):
        catalogue = obtenir(
            f"{base}/catalog/datasets", where=f'search("{terme}")', limit=50, select="dataset_id"
        )
        for jeu in catalogue.get("results", []):
            identifiant = jeu["dataset_id"]
            if identifiant == JEU or identifiant in {c["id"] for c in complementaires}:
                continue
            meta_jeu = obtenir(f"{base}/catalog/datasets/{identifiant}")
            noms = [f["name"] for f in meta_jeu.get("fields", [])]
            complementaires.append(
                {
                    "id": identifiant,
                    "titre": meta_jeu.get("metas", {}).get("default", {}).get("title"),
                    "champs_effectifs": champs_effectifs(noms),
                    "champs": noms,
                }
            )
    resume["jeux_complementaires"] = complementaires
    print(f"[3] {len(complementaires)} jeux complémentaires trouvés :")
    for jeu in complementaires:
        print(
            f"    - {jeu['id']} | {jeu['titre']} | effectifs ? {jeu['champs_effectifs'] or 'non'}"
        )

    # 4. Série complète Île-de-France
    tous_champs = [f["nom"] for f in description] or champs
    f_dep = trouver_champ(tous_champs, CANDIDATS_DEP)
    f_age = trouver_champ(tous_champs, CANDIDATS_AGE)
    f_sem = trouver_champ(tous_champs, CANDIDATS_SEMAINE)
    f_taux = champ_taux(tous_champs)
    resume["champs_detectes"] = {"dep": f_dep, "age": f_age, "semaine": f_sem, "taux": f_taux}
    print(f"[4] Champs retenus : {resume['champs_detectes']}")
    if not (f_dep and f_taux):
        print("ERREUR : champ département ou taux introuvable, copiez la liste [2] à Claude")
        return 1
    liste = ", ".join(f'"{d}"' for d in departements)
    lignes = obtenir(f"{base}/catalog/datasets/{JEU}/exports/json", where=f"{f_dep} in ({liste})")
    (DOSSIER / "oscour_idf.json").write_text(json.dumps(lignes, ensure_ascii=False), "utf-8")
    print(f"    {len(lignes)} lignes pour l'Île-de-France")
    resume["effectifs_non_nuls_dans_le_jeu"] = {
        c: sum(en_nombre(ligne.get(c)) not in (None, 0) for ligne in lignes)
        for c in champs_effectifs(tous_champs)
    }

    # 5. Analyse par classe d'âge et pour « Tous âges »
    par_age: dict[str, list[float]] = defaultdict(list)
    par_dep_tous: dict[str, list[float]] = defaultdict(list)
    semaines = set()
    for ligne in lignes:
        taux = en_nombre(ligne.get(f_taux))
        age = str(ligne.get(f_age)) if f_age else TOUS_AGES
        if taux is None:
            par_age[f"{age} (manquant)"].append(0.0)
            continue
        par_age[age].append(taux)
        if age == TOUS_AGES:
            par_dep_tous[str(ligne.get(f_dep))].append(taux)
            if f_sem:
                semaines.add(str(ligne.get(f_sem)))
    resume["classes_age"] = {
        age: (resumer(v) if "manquant" not in age else {"n": len(v)})
        for age, v in sorted(par_age.items())
    }
    tous = par_age.get(TOUS_AGES, [])
    resume["tous_ages"] = {
        "global": resumer(tous),
        "par_departement": {d: resumer(v) for d, v in sorted(par_dep_tous.items())},
        "semaines": {
            "premiere": min(semaines, default=None),
            "derniere": max(semaines, default=None),
        },
        "shapiro_log_taux_plus_1": shapiro_log(tous),
    }
    if tous:
        tracer_histogramme(tous, FIGURE, "Île-de-France, Tous âges : distribution de log(taux + 1)")
        resume["histogramme"] = str(FIGURE.relative_to(RACINE)).replace("\\", "/")

    # 6. Résumé
    (DOSSIER / "oscour_analyse.json").write_text(
        json.dumps(
            {k: v for k, v in resume.items() if k != "champs"}, ensure_ascii=False, indent=2
        ),
        encoding="utf-8",
    )
    print("[5] Résumé (à copier pour Claude) :")
    print(
        json.dumps(
            {k: v for k, v in resume.items() if k not in ("champs", "jeux_complementaires")},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
