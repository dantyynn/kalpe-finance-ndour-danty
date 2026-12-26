"""Connexion à PostgreSQL et création des tables.

Lancement depuis la racine du dépôt :  python -m app.db
"""

import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent.parent
SCHEMA = Path(__file__).with_name("schema.sql")

load_dotenv(RACINE / ".env")


def connecter(nom_base: str | None = None):
    """Ouvre une connexion ; les identifiants viennent du fichier .env."""
    return psycopg2.connect(
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=os.environ.get("POSTGRES_PORT", "5433"),
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=nom_base or os.environ["POSTGRES_DB"],
        connect_timeout=5,
    )


def creer_tables(connexion) -> None:
    """Exécute schema.sql ; sans effet si les tables existent déjà."""
    with connexion.cursor() as curseur:
        curseur.execute(SCHEMA.read_text(encoding="utf-8"))
    connexion.commit()


def main() -> None:
    connexion = connecter()
    try:
        creer_tables(connexion)
        with connexion.cursor() as curseur:
            curseur.execute("SELECT table_name FROM information_schema.tables "
                            "WHERE table_schema = 'public' ORDER BY table_name")
            print("Tables :", ", ".join(nom for (nom,) in curseur.fetchall()))
    finally:
        connexion.close()


if __name__ == "__main__":
    main()
