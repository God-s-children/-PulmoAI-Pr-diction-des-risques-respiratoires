"""Création de la base DuckDB vide à partir de src/db/schema.sql (PULMO-018).

Équivalent Python de « duckdb data/pulmoai.duckdb < src/db/schema.sql », pour les postes où
l'interface en ligne de commande de DuckDB n'est pas installée. Le chemin de la base est lu dans
config/config.yaml (chemins.database). Le script est rejouable : il ne supprime aucune donnée.

Usage (à la racine du projet) : python src/db/create_schema.py --config config/config.yaml
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:  # exécution directe : python src/db/create_schema.py
    sys.path.insert(0, str(RACINE))

from src.config.load_config import ConfigError, load_config

SCHEMA = Path(__file__).with_name("schema.sql")
TABLES = ("oscour", "pollution", "meteo", "sentinelles", "vacances", "feries", "covid", "features")


def creer_schema(base: Path, schema: Path = SCHEMA) -> list[str]:
    """Exécute le script SQL sur la base (créée si absente) et renvoie la liste des tables."""
    import duckdb

    base.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(base)) as connexion:
        connexion.execute(schema.read_text(encoding="utf-8"))
        return sorted(nom for (nom,) in connexion.execute("SHOW TABLES").fetchall())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config",
        default=str(RACINE / "config" / "config.yaml"),
        help="chemin du fichier de configuration",
    )
    parser.add_argument("--base", help="chemin de la base, à la place de chemins.database")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration invalide : {exc}", file=sys.stderr)
        return 2
    base = Path(args.base) if args.base else RACINE / config["chemins"]["database"]
    tables = creer_schema(base)
    manquantes = sorted(set(TABLES) - set(tables))
    if manquantes:
        print(f"Tables absentes après création : {manquantes}", file=sys.stderr)
        return 1
    taille = base.stat().st_size / 1024
    print(f"{base} : {len(tables)} tables ({', '.join(tables)}), {taille:.0f} Ko")
    return 0


if __name__ == "__main__":
    sys.exit(main())
