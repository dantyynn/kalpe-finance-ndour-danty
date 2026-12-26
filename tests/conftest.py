"""Base de test : kalpe_test, distincte de la base de l'application."""

import psycopg2
import pytest

from app.db import connecter, creer_tables

BASE_TEST = "kalpe_test"


@pytest.fixture(scope="session")
def base_test():
    """Recrée une base de test vide, une fois par lancement de pytest."""
    try:
        admin = connecter("postgres")
    except (psycopg2.OperationalError, KeyError) as erreur:
        pytest.fail(f"PostgreSQL injoignable : créer .env puis lancer « docker compose up -d --wait ». {erreur!r}")
    admin.autocommit = True  # CREATE DATABASE est interdit dans une transaction
    with admin.cursor() as curseur:
        curseur.execute(f"DROP DATABASE IF EXISTS {BASE_TEST} WITH (FORCE)")
        curseur.execute(f"CREATE DATABASE {BASE_TEST}")
    admin.close()

    connexion = connecter(BASE_TEST)
    creer_tables(connexion)
    yield connexion
    connexion.close()


@pytest.fixture
def curseur(base_test):
    """Curseur dont toutes les écritures sont annulées à la fin du test."""
    with base_test.cursor() as c:
        yield c
    base_test.rollback()
