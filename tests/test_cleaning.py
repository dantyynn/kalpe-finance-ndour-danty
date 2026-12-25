import pandas as pd

from ml.cleaning import (
    corriger_categories_imposees,
    corriger_signes,
    lire_dates,
    nettoyer,
    normaliser_sources,
    retirer_doublons,
)

COLONNES = ["transaction_id", "user_id", "date_heure", "source", "type_operation",
            "libelle", "montant_fcfa", "sens", "categorie"]


def tableau(*lignes):
    return pd.DataFrame(lignes, columns=COLONNES)


def test_doublons_exacts_retires():
    ligne = ("T1", "U1", "2025-01-01 10:00:00", "Wave", "paiement_marchand", "Auchan", "5000", "debit", "ALIM")
    df, masque = retirer_doublons(tableau(ligne, ligne))
    assert len(df) == 1 and masque.sum() == 1


def test_sources_normalisees():
    sources, masque = normaliser_sources(pd.Series(["WAVE", "OM", "banque", "especes", "Wave"]))
    assert sources.tolist() == ["Wave", "Orange Money", "Banque", "Espèces", "Wave"]
    assert masque.tolist() == [True, True, True, True, False]


def test_dates_iso_et_jour_mois():
    dates, masque = lire_dates(pd.Series(["2025-03-04 10:00:00", "04/03/2025 10:00"]))
    assert dates.iloc[0] == dates.iloc[1] == pd.Timestamp("2025-03-04 10:00")
    assert masque.tolist() == [False, True]


def test_montants_negatifs_mis_en_valeur_absolue():
    montants, masque = corriger_signes(pd.Series(["-2900", "1500"]))
    assert montants.tolist() == [2900, 1500]
    assert masque.tolist() == [True, False]


def test_categorie_imposee_par_le_type():
    df = tableau(
        ("T1", "U1", "", "Wave", "retrait", "Retrait DAB", "10000", "debit", "LOISIR"),
        ("T2", "U1", "", "Wave", "retrait", "Retrait DAB", "10000", "debit", ""),
        ("T3", "U1", "", "Wave", "paiement_marchand", "Auchan", "5000", "debit", "LOISIR"),
    )
    categories, masque = corriger_categories_imposees(df)
    assert categories.tolist() == ["RETRAIT", "", "LOISIR"]
    assert masque.tolist() == [True, False, False]


def test_nettoyer_signale_montant_aberrant_sans_supprimer():
    lignes = [("T%d" % i, "U1", "2025-01-01 10:00:00", "Wave", "paiement_marchand",
               "Auchan", "1000", "debit", "ALIM") for i in range(5)]
    lignes.append(("T9", "U1", "2025-01-02 10:00:00", "Wave", "paiement_marchand",
                   "Auchan", "100000", "debit", "ALIM"))
    df, comptes = nettoyer(tableau(*lignes))
    assert len(df) == 6
    assert comptes["montant_aberrant"] == 1
    assert df.loc[df.transaction_id == "T9", "montant_aberrant"].item()
