"""Règles de nettoyage de transactions_train.csv.

Chaque fonction traite une seule anomalie et renvoie le résultat corrigé
avec un masque booléen des lignes concernées, pour que l'audit puisse compter
exactement ce que le nettoyage modifie.
"""

import os
import unicodedata
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_DONNEES = Path(os.environ.get("KALPE_DATA_DIR", RACINE / "data" / "kalpe_datasets"))

# Graphie officielle des sources, indexée par la forme simplifiée (minuscules, sans accent).
SOURCES = {
    "wave": "Wave",
    "orange money": "Orange Money",
    "om": "Orange Money",
    "banque": "Banque",
    "especes": "Espèces",
}

# Types d'opération dont la catégorie ne dépend pas du libellé : sur les lignes
# propres, plus de 98 % des lignes de chacun de ces types ont cette catégorie.
CATEGORIE_IMPOSEE = {
    "retrait": "RETRAIT",
    "transfert_recu": "REVENU",
    "virement_recu": "REVENU",
    "frais": "FRAIS",
    "paiement_facture": "FACTURE",
    "achat_credit": "TELECOM",
}

# Un montant est aberrant s'il vaut au moins 30 fois la médiane de l'utilisateur
# pour la même catégorie. La queue naturelle s'éteint vers 20 ; au-delà de 30
# apparaît une seconde bosse, celle des montants injectés.
SEUIL_ABERRANT = 30

FORMAT_ISO = "%Y-%m-%d %H:%M:%S"
FORMAT_FR = "%d/%m/%Y %H:%M"


def sans_accent(texte: str) -> str:
    """Minuscules, sans accent, espaces superflus retirés."""
    texte = unicodedata.normalize("NFKD", str(texte).strip().lower())
    return "".join(c for c in texte if not unicodedata.combining(c))


def charger_brut(chemin: Path | None = None) -> pd.DataFrame:
    """Lit le CSV tel quel, en texte, pour ne rien perdre avant l'audit."""
    chemin = chemin or DOSSIER_DONNEES / "transactions_train.csv"
    return pd.read_csv(chemin, dtype=str, keep_default_na=False, encoding="utf-8")


def retirer_doublons(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Anomalie 1 : lignes répétées à l'identique, identifiant compris."""
    masque = df.duplicated(keep="first")
    return df[~masque].copy(), masque


def normaliser_sources(sources: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Anomalie 2 : graphies non officielles (WAVE, OM, banque, especes)."""
    officielles = sources.map(lambda s: SOURCES.get(sans_accent(s), s))
    return officielles, officielles != sources


def lire_dates(dates: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Anomalie 3 : dates JJ/MM/AAAA HH:MM au lieu du format ISO.

    Le format ISO est essayé d'abord ; les lignes restantes sont lues en
    jour/mois. Une date illisible dans les deux formats reste NaT.
    """
    iso = pd.to_datetime(dates, format=FORMAT_ISO, errors="coerce")
    fr = pd.to_datetime(dates, format=FORMAT_FR, errors="coerce")
    return iso.fillna(fr), iso.isna() & fr.notna()


def corriger_signes(montants: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Anomalie 4 : montant négatif alors que la colonne sens porte déjà le sens."""
    valeurs = montants.astype(int)
    return valeurs.abs(), valeurs < 0


def corriger_categories_imposees(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Anomalie 8 : catégorie incompatible avec le type d'opération.

    Seuls les types de CATEGORIE_IMPOSEE sont corrigés ; une ligne sans
    catégorie reste sans catégorie.
    """
    attendue = df["type_operation"].map(CATEGORIE_IMPOSEE)
    masque = attendue.notna() & (df["categorie"] != "") & (df["categorie"] != attendue)
    return df["categorie"].where(~masque, attendue), masque


def ratio_a_la_mediane(df: pd.DataFrame) -> pd.Series:
    """Montant divisé par la médiane de l'utilisateur pour la même catégorie."""
    mediane = df.groupby(["user_id", "categorie"])["montant_fcfa"].transform("median")
    return (df["montant_fcfa"] / mediane).where(df["categorie"] != "")


def nettoyer(brut: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Applique toutes les règles et renvoie le tableau propre et les comptes.

    Les lignes en double sont retirées ; les autres anomalies sont corrigées
    ou signalées par une colonne booléenne, sans supprimer la ligne.
    """
    comptes = {"lignes_brutes": len(brut)}

    df, doublons = retirer_doublons(brut)
    comptes["doublons"] = int(doublons.sum())

    df["source"], masque = normaliser_sources(df["source"])
    comptes["source_mal_ecrite"] = int(masque.sum())

    df["date_heure"], masque = lire_dates(df["date_heure"])
    comptes["date_format_fr"] = int(masque.sum())
    comptes["date_illisible"] = int(df["date_heure"].isna().sum())

    df["montant_fcfa"], masque = corriger_signes(df["montant_fcfa"])
    comptes["montant_negatif"] = int(masque.sum())

    df["categorie_manquante"] = df["categorie"] == ""
    comptes["categorie_manquante"] = int(df["categorie_manquante"].sum())

    df["libelle_vide"] = df["libelle"].str.strip() == ""
    comptes["libelle_vide"] = int(df["libelle_vide"].sum())

    df["categorie_origine"] = df["categorie"]
    df["categorie"], masque = corriger_categories_imposees(df)
    df["categorie_corrigee"] = masque
    comptes["categorie_incoherente"] = int(masque.sum())
    comptes["credit_classe_en_depense"] = int(
        (masque & (df["sens"] == "credit")).sum()
    )

    df["ratio_mediane"] = ratio_a_la_mediane(df)
    df["montant_aberrant"] = df["ratio_mediane"] >= SEUIL_ABERRANT
    comptes["montant_aberrant"] = int(df["montant_aberrant"].sum())

    comptes["lignes_propres"] = len(df)
    return df.reset_index(drop=True), comptes
