"""Les règles que la base garantit elle-même, sans dépendre du code Python."""

import pytest
from psycopg2 import errors

from app.db import creer_tables


def ajouter_utilisateur(curseur, email):
    curseur.execute("INSERT INTO utilisateurs (email, nom, mot_de_passe_hache) "
                    "VALUES (%s, 'Test', 'x') RETURNING id", (email,))
    return curseur.fetchone()[0]


def ajouter_import(curseur, utilisateur_id):
    curseur.execute("INSERT INTO imports (utilisateur_id, nom_fichier, format) "
                    "VALUES (%s, 'releve.csv', 'wave') RETURNING id", (utilisateur_id,))
    return curseur.fetchone()[0]


def ajouter_transaction(curseur, utilisateur_id, import_id, reference="WV1", montant=5000):
    curseur.execute(
        "INSERT INTO transactions (utilisateur_id, import_id, source, reference, date_operation,"
        " libelle, montant_fcfa, sens, categorie, confiance, origine_categorie)"
        " VALUES (%s, %s, 'Wave', %s, '2026-03-01 10:00', 'Achat', %s, 'debit', 'ALIM', 0.9, 'modele')"
        " RETURNING id", (utilisateur_id, import_id, reference, montant))
    return curseur.fetchone()[0]


def ajouter_correction(curseur, utilisateur_id, transaction_id):
    curseur.execute(
        "INSERT INTO corrections (utilisateur_id, transaction_id, commerce, categorie_initiale, categorie_corrigee)"
        " VALUES (%s, %s, 'achat', 'ALIM', 'RESTO')", (utilisateur_id, transaction_id))


@pytest.fixture
def awa(curseur):
    return ajouter_utilisateur(curseur, "awa@mail.sn")


@pytest.fixture
def binta(curseur):
    return ajouter_utilisateur(curseur, "binta@mail.sn")


def test_schema_relancable_et_15_categories(base_test, curseur):
    creer_tables(base_test)
    curseur.execute("SELECT type, count(*) FROM categories GROUP BY type")
    assert dict(curseur.fetchall()) == {"depense": 12, "neutre": 2, "revenu": 1}


def test_email_unique_sans_tenir_compte_de_la_casse(curseur, awa):
    with pytest.raises(errors.UniqueViolation):
        ajouter_utilisateur(curseur, "AWA@mail.sn")


def test_meme_reference_refusee_pour_un_utilisateur(curseur, awa):
    releve = ajouter_import(curseur, awa)
    ajouter_transaction(curseur, awa, releve)
    with pytest.raises(errors.UniqueViolation):
        ajouter_transaction(curseur, awa, releve)


def test_meme_reference_acceptee_pour_deux_utilisateurs(curseur, awa, binta):
    ajouter_transaction(curseur, awa, ajouter_import(curseur, awa))
    ajouter_transaction(curseur, binta, ajouter_import(curseur, binta))


def test_montant_negatif_refuse(curseur, awa):
    releve = ajouter_import(curseur, awa)
    with pytest.raises(errors.CheckViolation):
        ajouter_transaction(curseur, awa, releve, montant=-5000)


def test_correction_de_sa_propre_transaction_acceptee(curseur, awa):
    transaction = ajouter_transaction(curseur, awa, ajouter_import(curseur, awa))
    ajouter_correction(curseur, awa, transaction)


def test_correction_de_la_transaction_d_un_autre_refusee(curseur, awa, binta):
    transaction = ajouter_transaction(curseur, awa, ajouter_import(curseur, awa))
    with pytest.raises(errors.ForeignKeyViolation):
        ajouter_correction(curseur, binta, transaction)
