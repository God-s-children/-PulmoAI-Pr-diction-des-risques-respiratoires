"""Validation croisée spatiale, un département exclu à la fois (PULMO-046).

Le script ne change pas les hyperparamètres. Il réentraîne, pour chaque département, un
XGBoost avec ceux de PULMO-038 (models/xgboost_best_params.json).

Deux protocoles :

- spatio_temporel, le protocole principal : entraînement sur les 7 autres départements et
  sur la seule période d'entraînement (PULMO-035), test sur le département exclu et la
  période de test. Aucune semaine de test n'entre dans l'entraînement. Les indicatrices de
  département sont retirées, le département exclu n'ayant pas de modalité apprise.
- spatial, en complément : entraînement et test sur toutes les semaines. Il est optimiste,
  parce que les mêmes semaines sont vues dans les départements voisins (infections
  respiratoires régionales, vacances, météo proche).

La validation temporelle de PULMO-039 (models/xgboost_optimized_v1.pkl, indicatrices
conservées) est recalculée sur le même département et la même période de test que chaque
découpage spatio-temporel. Les trois validations sont comparées par la moyenne non pondérée
des 8 départements.

Sorties :
- models/spatial_cv_metrics_by_fold.csv (16 lignes : 8 par protocole) ;
- models/spatial_cv_metrics_summary.csv ;
- docs/validation_spatiale.md ;
- journal logs/validate_spatial.log.

Usage (à la racine du projet) :
    python src/models/validate_spatial.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import xgboost

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/models/validate_spatial.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.models import baselines as bl
from src.models import optimize_xgboost as ox
from src.models import split_data as sd
from src.models import train_xgboost as tx
from src.utils.journal import Journal

JOURNAL_NOM = "validate_spatial.log"
RAPPORT_NOM = "validation_spatiale.md"
PROTO_ST = "spatio_temporel"
PROTO_SP = "spatial"
COLONNES_PLI = ["fold_dept", "protocole", "MAE", "RMSE", "R2", "n_samples"]
VALIDATION_ST = "spatio_temporelle"
VALIDATION_SP = "spatiale"
VALIDATION_TEMP = "temporelle"


class ErreurValidation(Exception):
    """Découpage incohérent, fichiers absents ou métriques impossibles."""


def fr(valeur: float, decimales: int = 1) -> str:
    return f"{valeur:,.{decimales}f}".replace(",", " ").replace(".", ",")


def variables_sans_departement(colonnes: list[str]) -> list[str]:
    """Variables de PULMO-037 sans les indicatrices dep_*, dans le même ordre."""
    variables = [v for v in tx.liste_variables(colonnes) if not v.startswith("dep_")]
    tx.verifier_sans_fuite(variables)
    if not variables or any(v.startswith("dep_") for v in variables):
        raise ErreurValidation("liste de variables spatiale incohérente")
    return variables


def parametres_xgboost(bruts: dict) -> dict:
    inconnus = set(bruts) - set(ox.GRILLE)
    if inconnus:
        raise ErreurValidation(f"hyperparamètres inattendus : {sorted(inconnus)}")
    manquants = set(ox.GRILLE) - set(bruts)
    if manquants:
        raise ErreurValidation(f"hyperparamètres manquants : {sorted(manquants)}")
    return {**ox.FIXES, **bruts}


def _departement(table: pd.DataFrame, code: str, tenir: bool) -> pd.DataFrame:
    masque = table["departement"].astype(str) == str(code)
    return table.loc[masque if tenir else ~masque].reset_index(drop=True)


def verifier_separation(train: pd.DataFrame, test: pd.DataFrame) -> None:
    """Aucune semaine du test dans l'entraînement, et l'entraînement est antérieur."""
    if train.empty or test.empty:
        raise ErreurValidation("découpage vide")
    communes = set(train["semaine"].astype(str)) & set(test["semaine"].astype(str))
    if communes:
        raise ErreurValidation(f"semaines de test dans l'entraînement : {sorted(communes)[:5]}")
    fin = max(train["semaine"].map(sd.lundi))
    debut = min(test["semaine"].map(sd.lundi))
    if not fin < debut:
        raise ErreurValidation(f"entraînement jusqu'au {fin}, test dès le {debut}")


def decouper(
    train: pd.DataFrame, test: pd.DataFrame, dept: str, spatial: bool
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Jeu d'entraînement (7 départements) et jeu de test (département exclu)."""
    source = pd.concat([train, test], ignore_index=True) if spatial else None
    appris = _departement(source if spatial else train, dept, tenir=False)
    evalue = _departement(source if spatial else test, dept, tenir=True)
    if appris.empty or evalue.empty:
        raise ErreurValidation(f"découpage vide pour le département {dept}")
    if str(dept) in set(appris["departement"].astype(str)):
        raise ErreurValidation(f"département {dept} encore présent dans l'entraînement")
    if set(evalue["departement"].astype(str)) != {str(dept)}:
        raise ErreurValidation(f"le test du département {dept} contient d'autres départements")
    if spatial:
        if not (set(appris["semaine"].astype(str)) & set(evalue["semaine"].astype(str))):
            raise ErreurValidation(f"aucune semaine partagée pour le département {dept}")
    else:
        verifier_separation(appris, evalue)
    return appris, evalue


def lignes_evaluees(table: pd.DataFrame) -> pd.DataFrame:
    """Même filtre que PULMO-039 : taux strictement positif et variables du GLM renseignées."""
    masque = (
        table[tx.CIBLE].notna()
        & bl.matrice_glm(table).notna().all(axis=1)
        & (table[tx.CIBLE] > 0)
    )
    return table.loc[masque].reset_index(drop=True)


def scores(modele, table: pd.DataFrame, variables: list[str]) -> dict:
    evaluees = lignes_evaluees(table)
    if evaluees.empty:
        raise ErreurValidation("aucune ligne évaluable")
    predit = tx.inverse(modele.predict(tx.matrice(evaluees, variables)))
    metriques = bl.metriques(evaluees[tx.CIBLE], predit)
    return {
        "MAE": metriques["MAE"],
        "RMSE": metriques["RMSE"],
        "R2": metriques["R2"],
        "n_samples": len(evaluees),
    }


def entrainer(table: pd.DataFrame, variables: list[str], parametres: dict) -> xgboost.XGBRegressor:
    garder = table[tx.CIBLE].notna()
    if int(garder.sum()) < 2:
        raise ErreurValidation("pas assez de lignes pour entraîner")
    modele = xgboost.XGBRegressor(**parametres)
    modele.fit(tx.matrice(table.loc[garder], variables), tx.cible_log(table.loc[garder, tx.CIBLE]))
    return modele


def evaluer_plis(
    train: pd.DataFrame,
    test: pd.DataFrame,
    departements: list[str],
    variables: list[str],
    parametres: dict,
) -> pd.DataFrame:
    """16 lignes : 8 découpages spatio-temporels, puis 8 découpages purement spatiaux."""
    lignes = []
    for spatial, protocole in ((False, PROTO_ST), (True, PROTO_SP)):
        for dept in departements:
            appris, evalue = decouper(train, test, dept, spatial=spatial)
            modele = entrainer(appris, variables, parametres)
            if any(nom.startswith("dep_") for nom in modele.feature_names_in_):
                raise ErreurValidation("indicatrice de département utilisée dans le protocole spatial")
            lignes.append({"fold_dept": str(dept), "protocole": protocole, **scores(modele, evalue, variables)})
    return pd.DataFrame(lignes)[COLONNES_PLI]


def metriques_temporelles(modele, test: pd.DataFrame, variables: list[str], departements: list[str]):
    """PULMO-039 restreint à chaque département sur la période de test."""
    lignes = []
    for dept in departements:
        partie = _departement(test, dept, tenir=True)
        lignes.append({"fold_dept": str(dept), **scores(modele, partie, variables)})
    return pd.DataFrame(lignes)


def synthetiser(par_pli: pd.DataFrame) -> pd.DataFrame:
    lignes = []
    for protocole in (PROTO_ST, PROTO_SP):
        groupe = par_pli[par_pli["protocole"] == protocole]
        if len(groupe) != 8:
            raise ErreurValidation(f"{protocole} : {len(groupe)} découpages au lieu de 8")
        ligne = {"protocole": protocole, "n_decoupages": len(groupe)}
        for mesure in ("MAE", "RMSE", "R2"):
            ligne[f"{mesure}_moyenne"] = float(groupe[mesure].mean())
            ligne[f"{mesure}_ecart_type"] = float(groupe[mesure].std(ddof=1))
        lignes.append(ligne)
    return pd.DataFrame(lignes)


def comparer(temporel: pd.DataFrame, synthese: pd.DataFrame) -> pd.DataFrame:
    """Moyenne non pondérée des 8 départements, pour les trois validations."""
    lignes = [
        {
            "validation_type": VALIDATION_TEMP,
            "MAE": float(temporel["MAE"].mean()),
            "RMSE": float(temporel["RMSE"].mean()),
            "R2": float(temporel["R2"].mean()),
        }
    ]
    index = synthese.set_index("protocole")
    for protocole, nom in ((PROTO_ST, VALIDATION_ST), (PROTO_SP, VALIDATION_SP)):
        lignes.append(
            {
                "validation_type": nom,
                "MAE": float(index.loc[protocole, "MAE_moyenne"]),
                "RMSE": float(index.loc[protocole, "RMSE_moyenne"]),
                "R2": float(index.loc[protocole, "R2_moyenne"]),
            }
        )
    return pd.DataFrame(lignes)


def _ecart(nouveau: float, reference: float) -> float:
    if reference == 0:
        raise ErreurValidation("MAE de référence nulle")
    return 100.0 * (nouveau - reference) / reference


def _lecture_ecart(ecart: float, ecart_type: float) -> str:
    if abs(ecart) < 10:
        return (
            f"L'écart ({fr(ecart)} %) reste faible devant l'écart type entre départements "
            f"({fr(ecart_type, 0)}). Le niveau local est déjà porté par les retards du taux "
            "et par les expositions : retirer l'indicatrice de département ne change presque pas l'erreur."
        )
    return (
        "L'écart est large : l'indicatrice de département, absente de ce protocole, portait "
        "une part du niveau local que les autres variables ne remplacent pas."
    )


def _phrase_ecart(ecart: float) -> str:
    if ecart < 0:
        return (
            f"L'erreur spatio-temporelle est inférieure de {fr(abs(ecart))} % à l'erreur temporelle. "
            "L'hypothèse d'une hausse de 10 à 30 % n'est pas observée."
        )
    if ecart < 10:
        return (
            f"La hausse est de {fr(ecart)} %, en dessous de la fourchette de 10 à 30 % "
            "qui servait d'hypothèse de travail."
        )
    if ecart <= 30:
        return f"La hausse est de {fr(ecart)} %, dans la fourchette de 10 à 30 % de l'hypothèse de travail."
    return (
        f"La hausse est de {fr(ecart)} %, au-dessus de la fourchette de 10 à 30 % "
        "qui servait d'hypothèse de travail."
    )


def rapport(
    par_pli: pd.DataFrame,
    synthese: pd.DataFrame,
    comparatif: pd.DataFrame,
    temporel: pd.DataFrame,
    periode: tuple[str, str],
    mae_pool: float,
) -> str:
    index = comparatif.set_index("validation_type")
    ecart_st = _ecart(float(index.loc[VALIDATION_ST, "MAE"]), float(index.loc[VALIDATION_TEMP, "MAE"]))
    ecart_sp = _ecart(float(index.loc[VALIDATION_SP, "MAE"]), float(index.loc[VALIDATION_ST, "MAE"]))
    st = par_pli[par_pli["protocole"] == PROTO_ST].set_index("fold_dept")
    sp = par_pli[par_pli["protocole"] == PROTO_SP].set_index("fold_dept")
    tp = temporel.set_index("fold_dept")
    moyenne = float(st["MAE"].mean())
    difficiles = [dep for dep in st.index if st.loc[dep, "MAE"] > moyenne]
    pire = st["MAE"].idxmax()
    if ecart_sp < 0:
        lecture_spatiale = (
            f"Sur ces données, sa MAE moyenne est inférieure de {fr(abs(ecart_sp))} % "
            "à celle du protocole spatio-temporel : le chiffre est trop favorable."
        )
    else:
        lecture_spatiale = (
            f"Sur ces données, sa MAE moyenne est supérieure de {fr(ecart_sp)} % "
            "à celle du protocole spatio-temporel. Le biais d'optimisme reste théorique, "
            "et ce protocole ne sert pas à conclure."
        )
    lignes = [
        "# Validation croisée spatiale",
        "",
        (
            f"Produit par `python src/models/validate_spatial.py` le {datetime.now(UTC):%d/%m/%Y} "
            "(ticket PULMO-046). Ne pas modifier à la main."
        ),
        "",
        (
            "Chaque découpage exclut un département d'Île-de-France. Le modèle est un XGBoost "
            "réentraîné avec les hyperparamètres de PULMO-038. Les indicatrices de département "
            "sont retirées : le département exclu n'a pas de modalité apprise."
        ),
        "",
        "## Deux protocoles",
        "",
        (
            f"**Spatio-temporel** (`{PROTO_ST}`), protocole principal. L'entraînement utilise les "
            f"7 autres départements et les semaines jusqu'à {periode[0]}. Le test est le département "
            f"exclu, à partir de {periode[1]}. Aucune semaine de test n'est présente dans l'entraînement."
        ),
        (
            "Ce protocole répond à la question : le modèle sait-il prévoir un département qu'il n'a "
            "jamais vu, sur une période future ?"
        ),
        "",
        (
            f"**Purement spatial** (`{PROTO_SP}`), en complément. L'entraînement et le test utilisent "
            "toutes les semaines. Ce protocole est optimiste : les 8 départements partagent les mêmes "
            "semaines, la même incidence régionale d'infections respiratoires, les mêmes vacances et "
            "une météo voisine. Un modèle entraîné sur les voisins a déjà vu la semaine qu'il prédit."
        ),
        lecture_spatiale,
        "",
        "## Métriques par département",
        "",
        (
            "MAE, RMSE et R² sont calculés sur l'échelle du taux, pour 100 000 passages. "
            "La validation temporelle est le modèle de PULMO-039, qui a vu le département pendant "
            "l'entraînement, restreint aux mêmes lignes de test que le protocole spatio-temporel."
        ),
        "",
        "| Département | n test | MAE temporelle | MAE spatio-temporelle | MAE spatiale | Écart relatif |",
        "|---|---|---|---|---|---|",
        *[
            (
                f"| {dep} | {int(st.loc[dep, 'n_samples'])} | {fr(tp.loc[dep, 'MAE'], 0)} | "
                f"{fr(st.loc[dep, 'MAE'], 0)} | {fr(sp.loc[dep, 'MAE'], 0)} | "
                f"{fr(_ecart(float(st.loc[dep, 'MAE']), float(tp.loc[dep, 'MAE'])))} % |"
            )
            for dep in st.index
        ],
        "",
        (
            f"Le département {pire} a la MAE spatio-temporelle la plus élevée "
            f"({fr(float(st.loc[pire, 'MAE']), 0)})."
        ),
        (
            "Départements dont la MAE spatio-temporelle dépasse la moyenne des huit : "
            + (", ".join(difficiles) if difficiles else "aucun")
            + "."
        ),
        (
            "Le protocole spatial compte davantage de lignes, puisqu'il évalue toutes les semaines. "
            f"Effectifs : {int(sp['n_samples'].sum())} contre {int(st['n_samples'].sum())} "
            "pour le protocole spatio-temporel."
        ),
        "",
        "## Moyennes et écarts types",
        "",
        "Chaque département pèse autant. L'écart type est celui de l'échantillon (diviseur 7).",
        "",
        "| Protocole | MAE moyenne | MAE écart type | RMSE moyenne | RMSE écart type | R² moyenne | R² écart type |",
        "|---|---|---|---|---|---|---|",
        *[
            (
                f"| {r.protocole} | {fr(r.MAE_moyenne, 0)} | {fr(r.MAE_ecart_type, 0)} | "
                f"{fr(r.RMSE_moyenne, 0)} | {fr(r.RMSE_ecart_type, 0)} | "
                f"{fr(r.R2_moyenne, 3)} | {fr(r.R2_ecart_type, 3)} |"
            )
            for r in synthese.itertuples(index=False)
        ],
        "",
        (
            f"L'écart type de la MAE spatio-temporelle vaut {fr(float(st['MAE'].std(ddof=1)), 0)}, "
            f"soit {fr(100 * float(st['MAE'].std(ddof=1)) / moyenne)} % de la moyenne. "
            "Cet écart mesure l'hétérogénéité spatiale : les départements ne sont pas également difficiles."
        ),
        "",
        "## Comparaison des trois validations",
        "",
        (
            f"La MAE temporelle poolée sur l'ensemble du jeu de test vaut {fr(mae_pool, 0)} "
            "(PULMO-039). Le tableau ci-dessous utilise la moyenne des MAE départementales, "
            "pour que les trois lignes soient comparables."
        ),
        "",
        "| validation_type | MAE | RMSE | R2 |",
        "|---|---|---|---|",
        *[
            f"| {r.validation_type} | {fr(r.MAE, 1)} | {fr(r.RMSE, 1)} | {fr(r.R2, 3)} |"
            for r in comparatif.itertuples(index=False)
        ],
        "",
        (
            "L'hypothèse de travail était une erreur spatio-temporelle supérieure de 10 à 30 % "
            "à la validation temporelle. Le résultat ci-dessous est celui qui a été mesuré."
        ),
        _phrase_ecart(ecart_st),
        _lecture_ecart(ecart_st, float(st["MAE"].std(ddof=1))),
        "",
        "## Recommandations",
        "",
        (
            "Le chiffre à retenir pour un département non vu est la MAE spatio-temporelle, "
            "pas celle du protocole spatial."
        ),
        (
            "Avant un déploiement dans un nouveau département, un recalibrage local sur les "
            "premières semaines observées reste la précaution utile pour les territoires dont "
            "l'erreur dépasse la moyenne."
        ),
        (
            "Les départements listés plus haut, dont la MAE dépasse la moyenne, sont les premiers "
            "candidats à ce recalibrage."
        ),
        "L'explication des écarts entre départements est hors de ce ticket (PULMO-047).",
        "",
        "Tableau produit par `src/models/validate_spatial.py`.",
        "",
    ]
    return "\n".join(lignes)


def ecrire(chemin: Path, contenu: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
    temporaire.write_bytes(contenu)
    temporaire.replace(chemin)


def csv_bytes(table: pd.DataFrame) -> bytes:
    return table.to_csv(index=False, lineterminator="\n").encode("utf-8")


def _controler_effectifs(par_pli: pd.DataFrame, temporel: pd.DataFrame) -> None:
    if list(par_pli.columns) != COLONNES_PLI:
        raise ErreurValidation("colonnes du fichier par découpage inattendues")
    if par_pli[["MAE", "RMSE", "R2", "n_samples"]].isna().any().any():
        raise ErreurValidation("métrique manquante")
    for dept in temporel["fold_dept"]:
        n_temp = int(temporel.loc[temporel["fold_dept"] == dept, "n_samples"].iloc[0])
        n_st = int(
            par_pli.loc[
                (par_pli["fold_dept"] == dept) & (par_pli["protocole"] == PROTO_ST), "n_samples"
            ].iloc[0]
        )
        if n_temp != n_st:
            raise ErreurValidation(
                f"département {dept} : {n_temp} lignes temporelles et {n_st} lignes spatio-temporelles"
            )


def executer(config: dict, racine: Path = RACINE) -> int:
    chemins = config["chemins"]
    journal = Journal(racine / chemins["logs"] / JOURNAL_NOM)
    modeles = racine / chemins["models"]
    jeux = racine / Path(chemins["data_clean"]).parent / bl.JEUX_RELATIFS
    requis = [
        jeux / "train.csv",
        jeux / "test.csv",
        modeles / "xgboost_best_params.json",
        modeles / "xgboost_optimized_v1.pkl",
        modeles / "xgboost_optimized_metadata.json",
    ]
    absents = [str(c) for c in requis if not c.is_file()]
    if absents:
        journal(
            "ERROR",
            "fichiers introuvables : lancer split_data.py et optimize_xgboost.py",
            fichiers=absents,
        )
        print(f"Fichiers introuvables : {absents}", file=sys.stderr)
        return 1
    departements = [str(d) for d in config["departements"]]
    train = pd.read_csv(requis[0], dtype={"departement": str, "semaine": str})
    test = pd.read_csv(requis[1], dtype={"departement": str, "semaine": str})
    bruts = json.loads(requis[2].read_text(encoding="utf-8"))
    meta = json.loads(requis[4].read_text(encoding="utf-8"))
    debut = time.perf_counter()
    try:
        if len(set(departements)) != 8:
            raise ErreurValidation("le protocole demande 8 départements")
        bl.verifier_colonnes(train, "train.csv")
        bl.verifier_colonnes(test, "test.csv")
        sd.verifier_sans_fuite(train, test)
        variables = variables_sans_departement(list(train.columns))
        temporelles = list(meta["features"])
        if [v for v in temporelles if not v.startswith("dep_")] != variables:
            raise ErreurValidation(
                "les variables du modèle temporel, hors département, diffèrent du protocole spatial"
            )
        parametres = parametres_xgboost(bruts)
        par_pli = evaluer_plis(train, test, departements, variables, parametres)
        temporel = metriques_temporelles(
            pickle.loads(requis[3].read_bytes()), test, temporelles, departements
        )
        _controler_effectifs(par_pli, temporel)
        synthese = synthetiser(par_pli)
        comparatif = comparer(temporel, synthese)
        pool = scores(pickle.loads(requis[3].read_bytes()), test, temporelles)
    except (ErreurValidation, bl.ErreurReference, tx.ErreurXgboost, sd.ErreurDecoupage) as exc:
        journal("ERROR", "validation spatiale impossible", erreur=str(exc))
        print(f"Validation spatiale impossible : {exc}", file=sys.stderr)
        return 1
    duree = time.perf_counter() - debut
    periode = (config["decoupage"]["fin_entrainement"], config["decoupage"]["debut_test"])
    texte = rapport(par_pli, synthese, comparatif, temporel, periode, pool["MAE"])
    ecrire(modeles / "spatial_cv_metrics_by_fold.csv", csv_bytes(par_pli))
    ecrire(modeles / "spatial_cv_metrics_summary.csv", csv_bytes(synthese))
    ecrire(racine / "docs" / RAPPORT_NOM, texte.encode("utf-8"))
    ecart = _ecart(
        float(comparatif.loc[comparatif["validation_type"] == VALIDATION_ST, "MAE"].iloc[0]),
        float(comparatif.loc[comparatif["validation_type"] == VALIDATION_TEMP, "MAE"].iloc[0]),
    )
    journal(
        "SUCCESS",
        "validation spatiale terminée",
        duree_secondes=round(duree, 1),
        ecart_mae_spatio_temporel_pct=round(ecart, 2),
        mae=comparatif.round(2).to_dict(orient="records"),
    )
    print(comparatif.round(2).to_string(index=False))
    print(f"Écart de MAE spatio-temporelle : {ecart:+.1f} % ; {duree:.1f} s")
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
