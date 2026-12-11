"""Nettoyage des taux d'asthme aux urgences et rapport de qualité (PULMO-008).

Entrée  : data/raw/oscour/oscour_brut.csv (produit par src/ingestion/fetch_oscour.py)
Sorties : data/clean/oscour_clean.csv et docs/rapports/qualite_oscour.md
Journal : logs/clean_oscour.log (JSON Lines)

Usage (à la racine du projet) :
    python src/processing/clean_oscour.py --config config/config.yaml

Règles appliquées, par département :
- cohérence temporelle : semaines manquantes entre periode.debut et la dernière semaine
  publiée, trous de plus de 2 semaines consécutives signalés ;
- valeurs masquées : taux absent, nul ou égal à une valeur sentinelle, traités selon leur
  proportion (moins de 2 % : imputation par la médiane du département ; de 2 à 5 % :
  exclusion des lignes ; plus de 5 % : conservation, taux vidé et is_masked vrai) ;
- valeurs aberrantes : score Z du taux supérieur à 3 en valeur absolue, signalé dans
  is_outlier et conservé ;
- exclusion du département si sa couverture est inférieure à 80 %.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/processing/clean_oscour.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.utils.journal import Journal

ENTREE_RELATIVE = Path("oscour") / "oscour_brut.csv"
SORTIE_NOM = "oscour_clean.csv"
RAPPORT_NOM = "qualite_oscour.md"
JOURNAL_NOM = "clean_oscour.log"
TAUX = "taux_passages_asthme_sau"
COLONNES_SORTIE = [
    "semaine",
    "date_complet",
    "departement",
    "sursaud_cl_age_gene",
    TAUX,
    "z_score",
    "is_outlier",
    "is_masked",
    "is_imputed",
]
# Codes parfois utilisés pour une valeur supprimée ; un taux pour 100 000 ne peut pas
# dépasser 100 000.
SENTINELLES = {-1.0, -9.0, -99.0, -999.0, 9999.0, 99999.0}
TAUX_MAX = 100_000.0
SEUIL_Z = 3.0
SEUIL_IMPUTATION = 0.02
SEUIL_EXCLUSION_LIGNES = 0.05
SEUIL_COUVERTURE = 0.80
TROU_MAX = 2


@dataclass
class BilanDepartement:
    departement: str
    attendues: int
    presentes: int = 0
    manquantes: list[str] = field(default_factory=list)
    trous: list[tuple[str, str, int]] = field(default_factory=list)
    masquees: int = 0
    part_masquee: float = 0.0
    traitement: str = "aucun"
    outliers: int = 0
    couverture: float = 0.0
    exclu: bool = False


def semaines_entre(debut: str, fin: str) -> list[str]:
    courant = date.fromisocalendar(int(debut[:4]), int(debut[6:]), 1)
    dernier = date.fromisocalendar(int(fin[:4]), int(fin[6:]), 1)
    semaines = []
    while courant <= dernier:
        annee, numero, _ = courant.isocalendar()
        semaines.append(f"{annee}-W{numero:02d}")
        courant = date.fromordinal(courant.toordinal() + 7)
    return semaines


def trous_consecutifs(manquantes: list[str], attendues: list[str]) -> list[tuple[str, str, int]]:
    """Séquences de semaines manquantes consécutives de plus de TROU_MAX semaines."""
    index = {s: i for i, s in enumerate(attendues)}
    trous, debut, precedent = [], None, None
    for semaine in sorted(manquantes, key=index.__getitem__):
        if debut is not None and index[semaine] == index[precedent] + 1:
            precedent = semaine
            continue
        if debut is not None:
            trous.append((debut, precedent, index[precedent] - index[debut] + 1))
        debut = precedent = semaine
    if debut is not None:
        trous.append((debut, precedent, index[precedent] - index[debut] + 1))
    return [t for t in trous if t[2] > TROU_MAX]


def est_masquee(serie: pd.Series) -> pd.Series:
    """Taux absent, nul, sentinelle ou impossible (au-delà de 100 000 pour 100 000)."""
    return serie.isna() | (serie == 0) | serie.isin(SENTINELLES) | (serie > TAUX_MAX)


def nettoyer(
    brut: pd.DataFrame, departements: list[str], debut: str
) -> tuple[pd.DataFrame, list[BilanDepartement], list[str]]:
    """Applique les règles du module et renvoie le tableau propre, les bilans et les semaines."""
    brut = brut[brut["semaine"] >= debut].copy()
    derniere = brut["semaine"].max() if len(brut) else debut
    attendues = semaines_entre(debut, derniere)
    morceaux, bilans = [], []
    for departement in departements:
        df = brut[brut["departement"] == departement].sort_values("semaine").copy()
        bilan = BilanDepartement(departement, attendues=len(attendues), presentes=len(df))
        bilan.manquantes = sorted(set(attendues) - set(df["semaine"]))
        bilan.trous = trous_consecutifs(bilan.manquantes, attendues)

        masque = est_masquee(df[TAUX])
        bilan.masquees = int(masque.sum())
        bilan.part_masquee = bilan.masquees / len(attendues) if attendues else 0.0
        df["is_masked"] = False
        df["is_imputed"] = False
        if bilan.masquees:
            if bilan.part_masquee < SEUIL_IMPUTATION:
                mediane = df.loc[~masque, TAUX].median()
                df.loc[masque, TAUX] = mediane
                df.loc[masque, "is_imputed"] = True
                bilan.traitement = f"imputation par la médiane du département ({mediane:.1f})"
            elif bilan.part_masquee <= SEUIL_EXCLUSION_LIGNES:
                df = df[~masque].copy()
                bilan.traitement = "exclusion des lignes masquées"
            else:
                df.loc[masque, TAUX] = float("nan")
                df.loc[masque, "is_masked"] = True
                bilan.traitement = "conservation avec is_masked"

        observees = df.loc[~df["is_imputed"] & ~df["is_masked"], TAUX]
        bilan.couverture = len(observees) / len(attendues) if attendues else 0.0
        moyenne, ecart = observees.mean(), observees.std(ddof=0)
        df["z_score"] = ((df[TAUX] - moyenne) / ecart).round(4) if ecart > 0 else 0.0
        df["is_outlier"] = df["z_score"].abs() > SEUIL_Z
        bilan.outliers = int(df["is_outlier"].sum())
        bilan.exclu = bilan.couverture < SEUIL_COUVERTURE
        bilans.append(bilan)
        if not bilan.exclu:
            morceaux.append(df)
    propre = pd.concat(morceaux) if morceaux else pd.DataFrame(columns=COLONNES_SORTIE)
    propre = propre.sort_values(["departement", "semaine"])[COLONNES_SORTIE]
    return propre.reset_index(drop=True), bilans, attendues


def en_csv(propre: pd.DataFrame) -> bytes:
    """Sérialisation déterministe (LF, taux en repr, booléens en True/False)."""
    texte = propre.to_csv(index=False, lineterminator="\n", float_format=None)
    return texte.encode("utf-8")


def _pct(valeur: float) -> str:
    return f"{100 * valeur:.2f} %".replace(".", ",")


def rapport(
    propre: pd.DataFrame,
    bilans: list[BilanDepartement],
    attendues: list[str],
    md5_brut: str,
    nb_brut: int,
) -> str:
    """Rapport de qualité Markdown (déterministe : aucune date d'exécution)."""
    nb_outliers = int(propre["is_outlier"].sum()) if len(propre) else 0
    lignes = [
        "# Rapport de qualité des données d'asthme aux urgences (OSCOUR®)",
        "",
        (
            "Rapport généré par `src/processing/clean_oscour.py` (ticket PULMO-008). "
            "Ne pas modifier à la main : relancer le script."
        ),
        "",
        "## Données analysées",
        "",
        "| Élément | Valeur |",
        "|---|---|",
        "| Fichier source | `data/raw/oscour/oscour_brut.csv` |",
        f"| Empreinte MD5 de la source | `{md5_brut}` |",
        f"| Lignes de la source | {nb_brut} |",
        (
            "| Indicateur | `taux_passages_asthme_sau`, taux pour 100 000 passages aux urgences "
            "avec au moins un diagnostic renseigné |"
        ),
        "| Classe d'âge | Tous âges |",
        (
            f"| Semaines attendues | {len(attendues)} ({attendues[0] if attendues else '-'} à "
            f"{attendues[-1] if attendues else '-'}) |"
        ),
        f"| Départements | {len(bilans)} |",
        f"| Lignes du fichier propre | {len(propre)} |",
        "",
        "## Couverture par département",
        "",
        (
            "La couverture est la part des semaines attendues pour lesquelles un taux observé "
            "(ni imputé, ni masqué) est disponible. Seuil d'exclusion : 80 %."
        ),
        "",
        (
            "| Département | Semaines attendues | Semaines présentes | Semaines manquantes | "
            "Trous de plus de 2 semaines | Couverture |"
        ),
        "|---|---|---|---|---|---|",
    ]
    for b in bilans:
        lignes.append(
            f"| {b.departement} | {b.attendues} | {b.presentes} | {len(b.manquantes)} | "
            f"{len(b.trous)} | {_pct(b.couverture)} |"
        )
    trous = [(b.departement, t) for b in bilans for t in b.trous]
    lignes += ["", "### Trous de plus de 2 semaines consécutives", ""]
    if trous:
        lignes += ["| Département | Début | Fin | Semaines |", "|---|---|---|---|"]
        lignes += [f"| {d} | {t[0]} | {t[1]} | {t[2]} |" for d, t in trous]
    else:
        lignes.append("Aucun trou de plus de 2 semaines consécutives.")

    lignes += [
        "",
        "## Valeurs manquantes",
        "",
        (
            "Une valeur manquante est une semaine attendue sans ligne dans la source. Les semaines "
            "manquantes ne sont pas créées dans le fichier propre ; elles sont listées ici."
        ),
        "",
        "| Département | Semaines manquantes | Part | Liste (20 premières) |",
        "|---|---|---|---|",
    ]
    for b in bilans:
        liste = ", ".join(b.manquantes[:20]) or "aucune"
        part = len(b.manquantes) / b.attendues if b.attendues else 0.0
        lignes.append(f"| {b.departement} | {len(b.manquantes)} | {_pct(part)} | {liste} |")

    part_outliers = nb_outliers / len(propre) if len(propre) else 0.0
    lignes += [
        "",
        "## Valeurs aberrantes",
        "",
        (
            "Score Z calculé par département sur les taux observés : (taux − moyenne) / écart type. "
            "Les valeurs dont le score dépasse 3 en valeur absolue sont signalées par "
            "`is_outlier = True` et **conservées** : ce sont en général de vrais pics "
            "épidémiques, que les modèles doivent voir."
        ),
        "",
        (
            f"Part de valeurs signalées : {nb_outliers} sur {len(propre)}, soit {_pct(part_outliers)} "
            f"({'inférieure' if part_outliers < 0.01 else 'supérieure ou égale'} au seuil de 1 %)."
        ),
        "",
        "| Département | Valeurs signalées | Part |",
        "|---|---|---|",
    ]
    for b in bilans:
        part = b.outliers / b.presentes if b.presentes else 0.0
        lignes.append(f"| {b.departement} | {b.outliers} | {_pct(part)} |")
    signalees = propre[propre["is_outlier"]] if len(propre) else propre
    lignes += ["", "### Détail des valeurs signalées", ""]
    if len(signalees):
        lignes += ["| Département | Semaine | Taux | Score Z |", "|---|---|---|---|"]
        for _, r in signalees.iterrows():
            lignes.append(
                f"| {r['departement']} | {r['semaine']} | {r[TAUX]:.1f} | {r['z_score']:.2f} |"
            )
    else:
        lignes.append("Aucune valeur signalée.")

    lignes += [
        "",
        "## Valeurs masquées et traitement",
        "",
        (
            "Le secret statistique masque en amont les effectifs inférieurs à 11. La description "
            "publique du jeu Odissé consultée le 10/12/2026 ne précise pas comment une valeur "
            "masquée est codée. Sont donc comptées comme masquées toutes les lignes dont le taux est "
            "absent, nul, égal à une valeur sentinelle (−1, −9, −99, −999, 9 999, 99 999) ou "
            "supérieur à 100 000 pour 100 000."
        ),
        "",
        "| Département | Valeurs masquées | Part des semaines attendues | Traitement appliqué |",
        "|---|---|---|---|",
    ]
    for b in bilans:
        lignes.append(
            f"| {b.departement} | {b.masquees} | {_pct(b.part_masquee)} | {b.traitement} |"
        )
    lignes += [
        "",
        "### Traitement valeurs masquées",
        "",
        "Règle appliquée département par département, selon la part de valeurs masquées :",
        "",
        "- moins de 2 % : imputation par la médiane du département (`is_imputed = True`) ;",
        "- de 2 à 5 % : exclusion des lignes concernées ;",
        "- plus de 5 % : conservation des lignes, taux vidé et `is_masked = True`.",
        "",
    ]
    total_masquees = sum(b.masquees for b in bilans)
    if total_masquees:
        lignes.append(
            f"Décision : {total_masquees} valeurs masquées au total, traitées "
            "selon le tableau ci-dessus."
        )
    else:
        lignes.append(
            "Décision : aucune valeur masquée n'est observée en Île-de-France pour la "
            "classe « Tous âges ». La règle ne modifie donc aucune ligne ; elle reste "
            "active pour les mises à jour futures et pour les autres classes d'âge."
        )

    exclus = [b for b in bilans if b.exclu]
    lignes += [
        "",
        "## Départements exclus",
        "",
        "Un département est exclu si sa couverture est inférieure à 80 %.",
        "",
    ]
    if exclus:
        lignes += ["| Département | Couverture |", "|---|---|"]
        lignes += [f"| {b.departement} | {_pct(b.couverture)} |" for b in exclus]
    else:
        minimum = min((b.couverture for b in bilans), default=0.0)
        lignes.append(
            f"Aucun département exclu. Couverture la plus basse observée : {_pct(minimum)}."
        )
    lignes += [
        "",
        "## Colonnes du fichier propre",
        "",
        "| Colonne | Contenu |",
        "|---|---|",
        "| semaine | Semaine ISO AAAA-Www |",
        "| date_complet | Lundi de la semaine, AAAA-MM-JJ |",
        "| departement | Code du département sur 2 caractères |",
        "| sursaud_cl_age_gene | Classe d'âge (Tous âges) |",
        f"| {TAUX} | Taux pour 100 000 passages, après traitement des valeurs masquées |",
        "| z_score | Score Z du taux dans son département, arrondi à 4 décimales |",
        "| is_outlier | Vrai si le score Z dépasse 3 en valeur absolue |",
        "| is_masked | Vrai si la valeur était masquée et a été conservée vide |",
        "| is_imputed | Vrai si la valeur masquée a été remplacée par la médiane |",
        "",
    ]
    return "\n".join(lignes)


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    entree = racine / chemins["data_raw"] / ENTREE_RELATIVE
    sortie = racine / chemins["data_clean"] / SORTIE_NOM
    fichier_rapport = racine / chemins["rapports"] / RAPPORT_NOM
    journal("INFO", "début du nettoyage", entree=str(entree))
    if not entree.is_file():
        journal(
            "ERROR",
            "fichier brut introuvable : lancer src/ingestion/fetch_oscour.py",
            entree=str(entree),
        )
        return 1
    octets = entree.read_bytes()
    brut = pd.read_csv(entree, dtype={"departement": str, "semaine": str, "date_complet": str})
    journal.nb_lignes_downloaded = len(brut)
    propre, bilans, attendues = nettoyer(brut, config["departements"], config["periode"]["debut"])
    for b in bilans:
        journal(
            "WARNING" if b.exclu or b.trous else "INFO",
            "bilan du département",
            departement=b.departement,
            couverture=round(b.couverture, 4),
            manquantes=len(b.manquantes),
            trous=len(b.trous),
            masquees=b.masquees,
            traitement=b.traitement,
            outliers=b.outliers,
            exclu=b.exclu,
        )
    ecrire(sortie, en_csv(propre))
    texte = rapport(propre, bilans, attendues, hashlib.md5(octets).hexdigest(), len(brut))
    ecrire(fichier_rapport, texte.encode("utf-8"))
    part = float(propre["is_outlier"].mean()) if len(propre) else 0.0
    journal(
        "INFO",
        "fin du nettoyage",
        nb_lignes_propres=len(propre),
        part_outliers=round(part, 6),
        sortie=str(sortie),
        rapport=str(fichier_rapport),
    )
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
