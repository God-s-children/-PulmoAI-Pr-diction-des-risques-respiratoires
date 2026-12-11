"""Import des fichiers CSV nettoyés dans la base DuckDB (PULMO-019).

Remplit les 8 tables du schéma (src/db/schema.sql, créé s'il manque) avec read_csv :

| Table       | Fichier source                       |
|-------------|--------------------------------------|
| oscour      | data/clean/oscour_clean.csv          |
| pollution   | data/clean/pollution_semaine.csv     |
| meteo       | data/clean/meteo_semaine.csv         |
| sentinelles | data/clean/sentinelles_semaine.csv   |
| vacances    | data/clean/vacances_semaine.csv      |
| feries      | data/clean/feries_semaine.csv        |
| covid       | data/clean/covid_semaine.csv         |
| features    | data/features/features.csv           |

Chaque import reconstruit la base entière dans un fichier temporaire, qui ne remplace l'ancienne
base qu'une fois tous les contrôles passés (tout ou rien) :
- les fichiers sont lus en texte puis convertis explicitement vers les types du schéma ;
- semaine (AAAA-Www) devient la date du lundi, semaine_iso garde le texte d'origine ;
- id est le rang de la ligne triée par departement puis semaine : une nouvelle exécution sur les
  mêmes fichiers donne exactement la même base ;
- le nombre de lignes de chaque table est comparé à celui du fichier (lignes moins l'en-tête,
  comme wc -l) ; un écart de 1 % ou plus annule tout l'import.
Journal : logs/import_data.log (JSON Lines).

Usage (à la racine du projet) : python src/db/import_data.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/db/import_data.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config
from src.db.create_schema import SCHEMA
from src.utils.journal import Journal

# table -> (clé de chemins dans la configuration, fichier)
SOURCES = {
    "oscour": ("data_clean", "oscour_clean.csv"),
    "pollution": ("data_clean", "pollution_semaine.csv"),
    "meteo": ("data_clean", "meteo_semaine.csv"),
    "sentinelles": ("data_clean", "sentinelles_semaine.csv"),
    "vacances": ("data_clean", "vacances_semaine.csv"),
    "feries": ("data_clean", "feries_semaine.csv"),
    "covid": ("data_clean", "covid_semaine.csv"),
    "features": ("features", "features.csv"),
}
ECART_MAX = 0.01
JOURNAL_NOM = "import_data.log"
# Lundi de la semaine ISO AAAA-Www : lundi de la semaine du 4 janvier, plus (ww - 1) semaines.
LUNDI = (
    "(make_date(CAST(substr(src.semaine, 1, 4) AS INTEGER), 1, 4)"
    " - CAST(isodow(make_date(CAST(substr(src.semaine, 1, 4) AS INTEGER), 1, 4)) - 1 AS INTEGER)"
    " + 7 * (CAST(substr(src.semaine, 7, 2) AS INTEGER) - 1))"
)


class ErreurImport(Exception):
    """Fichier absent, colonne manquante ou écart de lignes trop grand."""


def chemin_source(racine: Path, config: dict, table: str) -> Path:
    cle, fichier = SOURCES[table]
    chemins = config["chemins"]
    dossier = (
        racine / chemins["data_clean"]
        if cle == "data_clean"
        else racine / Path(chemins["data_clean"]).parent / cle
    )
    return dossier / fichier


def lignes_fichier(chemin: Path) -> int:
    """Nombre de lignes de données (comme wc -l, moins la ligne d'en-tête)."""
    with chemin.open("rb") as fichier:
        return max(sum(1 for _ in fichier) - 1, 0)


def colonnes_table(connexion, table: str) -> list[tuple[str, str]]:
    return connexion.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name = ? ORDER BY ordinal_position",
        [table],
    ).fetchall()


def requete_insertion(connexion, table: str, chemin: Path) -> tuple[str, list]:
    """INSERT ... SELECT depuis read_csv, avec conversions explicites vers le schéma."""
    entete = connexion.execute(
        "SELECT * FROM read_csv(?, header = true, all_varchar = true) LIMIT 0", [str(chemin)]
    ).description
    disponibles = {d[0] for d in entete}
    cibles, expressions = [], []
    for colonne, type_ in colonnes_table(connexion, table):
        if colonne == "id":
            expression = "row_number() OVER (ORDER BY src.departement, src.semaine)"
        elif colonne == "semaine":
            expression = LUNDI
        elif colonne == "semaine_iso":
            expression = "src.semaine"
        elif colonne == "departement":
            expression = "lpad(trim(src.departement), 2, '0')"
        elif colonne in disponibles:
            expression = f'CAST(src."{colonne}" AS {type_})'
        else:
            raise ErreurImport(f"{chemin.name} : colonne {colonne} absente (table {table})")
        cibles.append(f'"{colonne}"')
        expressions.append(expression)
    requete = (
        f"INSERT INTO {table} ({', '.join(cibles)}) SELECT {', '.join(expressions)} "
        "FROM read_csv(?, header = true, all_varchar = true) AS src"
    )
    return requete, [str(chemin)]


def importer(base: Path, sources: dict[str, Path], journal: Journal) -> dict[str, dict]:
    """Construit la base complète dans un fichier temporaire, contrôle les comptes, puis
    remplace l'ancienne base : en cas d'erreur, la base existante reste intacte."""
    import duckdb

    manquants = [str(c) for c in sources.values() if not c.is_file()]
    if manquants:
        raise ErreurImport(f"fichiers sources introuvables : {manquants}")
    base.parent.mkdir(parents=True, exist_ok=True)
    temporaire = base.with_name(base.name + ".tmp")
    for fichier in (temporaire, temporaire.with_name(temporaire.name + ".wal")):
        fichier.unlink(missing_ok=True)
    resultats: dict[str, dict] = {}
    try:
        with duckdb.connect(str(temporaire)) as connexion:
            connexion.execute(SCHEMA.read_text(encoding="utf-8"))
            for table, chemin in sources.items():  # oscour avant features (clé étrangère)
                requete, parametres = requete_insertion(connexion, table, chemin)
                connexion.execute(requete, parametres)
                importees = connexion.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                attendues = lignes_fichier(chemin)
                ecart = abs(importees - attendues) / attendues if attendues else 0.0
                resultats[table] = {
                    "fichier": chemin.name,
                    "lignes_importees": importees,
                    "lignes_fichier_wc": attendues,
                    "ecart_pct": round(100 * ecart, 3),
                }
                journal(
                    "INFO" if ecart < ECART_MAX else "ERROR",
                    "table importée",
                    table=table,
                    **resultats[table],
                )
                if ecart >= ECART_MAX:
                    raise ErreurImport(
                        f"{table} : {importees} lignes importées pour {attendues} dans le fichier"
                    )
            departements = [
                d
                for (d,) in connexion.execute(
                    "SELECT DISTINCT departement FROM features ORDER BY departement"
                ).fetchall()
            ]
            connexion.execute("CHECKPOINT")
        temporaire.replace(base)
    finally:
        temporaire.unlink(missing_ok=True)
    resultats["features"]["departements"] = departements
    return resultats


def executer(config: dict, racine: Path = RACINE, base: Path | None = None) -> int:
    journal = Journal(racine / config["chemins"]["logs"] / JOURNAL_NOM)
    base = base or racine / config["chemins"]["database"]
    sources = {table: chemin_source(racine, config, table) for table in SOURCES}
    journal("INFO", "début de l'import", base=str(base))
    try:
        resultats = importer(base, sources, journal)
    except Exception as exc:  # noqa: BLE001 (erreur DuckDB ou ErreurImport, journalisée)
        journal("ERROR", "import annulé", erreur=str(exc)[:600])
        print(f"Import annulé : {exc}", file=sys.stderr)
        return 1
    journal.nb_lignes_downloaded = sum(r["lignes_importees"] for r in resultats.values())
    taille = base.stat().st_size / 1024**2
    departements = resultats["features"]["departements"]
    journal(
        "INFO",
        "fin de l'import",
        tables=len(resultats),
        lignes=journal.nb_lignes_downloaded,
        taille_mo=round(taille, 2),
        departements_features=departements,
    )
    for table, r in resultats.items():
        print(
            f"{table:12s} {r['lignes_importees']:6d} lignes (fichier : {r['lignes_fichier_wc']}, "
            f"écart {r['ecart_pct']} %)"
        )
    print(f"{base} : {taille:.1f} Mo, départements de features : {', '.join(departements)}")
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
