"""Audit chiffré des anomalies de transactions_train.csv.

Lancement depuis la racine du dépôt :  python -m ml.audit
Écrit docs/audit_anomalies.md et affiche le même tableau.
"""

import pandas as pd

from ml.cleaning import (
    CATEGORIE_IMPOSEE,
    DOSSIER_DONNEES,
    RACINE,
    SEUIL_ABERRANT,
    charger_brut,
    nettoyer,
)

# (clé du compte, anomalie, règle de détection, traitement)
LIGNES = [
    ("doublons", "Ligne répétée à l'identique, identifiant compris",
     "toutes les colonnes égales", "Exclure (on garde la première)"),
    ("source_mal_ecrite", "Source mal écrite (WAVE, OM, banque, especes)",
     "graphie différente des 4 valeurs officielles", "Corriger vers la graphie officielle"),
    ("date_format_fr", "Date au format JJ/MM/AAAA HH:MM",
     "illisible en ISO, lisible en jour/mois", "Corriger (lecture jour/mois)"),
    ("montant_negatif", "Montant négatif",
     "montant_fcfa < 0 alors que sens porte le sens", "Corriger (valeur absolue)"),
    ("categorie_manquante", "Catégorie vide",
     "categorie = ''", "Exclure de l'entraînement ; conserver pour la prévision"),
    ("libelle_vide", "Libellé vide",
     "libelle = '' après retrait des espaces", "Conserver (type d'opération et montant restent utiles)"),
    ("categorie_incoherente", "Catégorie incompatible avec le type d'opération",
     "type à catégorie imposée, catégorie différente", "Corriger vers la catégorie imposée"),
    ("montant_aberrant", "Montant aberrant",
     f">= {SEUIL_ABERRANT} x la médiane utilisateur et catégorie",
     "Conserver pour la catégorisation ; plafonner pour la prévision"),
]


def estimer_bruit_residuel(df: pd.DataFrame) -> tuple[float, int]:
    """Taux d'étiquettes fausses observé sur les types à catégorie imposée,
    puis extrapolé aux autres types, où la règle ne peut pas le détecter."""
    etiquetees = df[~df["categorie_manquante"]]
    imposes = etiquetees["type_operation"].isin(CATEGORIE_IMPOSEE)
    taux = etiquetees.loc[imposes, "categorie_corrigee"].mean()
    return float(taux), int(round(taux * (~imposes).sum()))


def verifier_test() -> dict[str, int]:
    """Les mêmes contrôles sur le fichier de test, pour savoir s'il est touché."""
    test = pd.read_csv(DOSSIER_DONNEES / "transactions_test.csv", dtype=str, keep_default_na=False)
    return {
        "doublons": int(test.duplicated().sum()),
        "source_mal_ecrite": int((~test["source"].isin(["Wave", "Orange Money", "Banque", "Espèces"])).sum()),
        "date_format_fr": int(test["date_heure"].str.contains("/").sum()),
        "montant_negatif": int((test["montant_fcfa"].astype(int) < 0).sum()),
        "libelle_vide": int((test["libelle"].str.strip() == "").sum()),
    }


def milliers(n: int) -> str:
    """12579 -> '12 579'."""
    return f"{n:,}".replace(",", " ")


def rediger(comptes: dict[str, int], taux: float, residuel: int, test: dict[str, int]) -> str:
    total = comptes["lignes_brutes"]
    lignes = [
        "# Audit des anomalies de transactions_train.csv",
        "",
        f"Lignes brutes : {milliers(total)}. Lignes après retrait des doublons : {milliers(comptes['lignes_propres'])}.",
        "",
        "| Anomalie | Règle de détection | Lignes | % | Traitement |",
        "|---|---|---:|---:|---|",
    ]
    for cle, nom, regle, traitement in LIGNES:
        n = comptes[cle]
        lignes.append(f"| {nom} | {regle} | {milliers(n)} | {100 * n / total:.2f} | {traitement} |")
    lignes += [
        "",
        f"Parmi les catégories corrigées, {comptes['credit_classe_en_depense']} sont des crédits"
        " (transfert ou virement reçu) classés dans une catégorie de dépense.",
        "",
        "## Bruit d'étiquettes non détectable par règle",
        "",
        f"Sur les types à catégorie imposée, {100 * taux:.2f} % des étiquettes sont fausses."
        f" Si le même taux touche les autres types (paiement marchand, transferts et virements émis),"
        f" environ {milliers(residuel)} étiquettes fausses y restent."
        " Elles ne se distinguent pas d'un vrai choix de l'utilisateur par une règle ;"
        " elles seront traitées à l'entraînement (validation croisée).",
        "",
        "## Fichier de test",
        "",
        "| Contrôle | Lignes |",
        "|---|---:|",
    ]
    lignes += [f"| {cle} | {n} |" for cle, n in test.items()]
    if comptes["date_illisible"]:
        lignes += ["", f"Attention : {comptes['date_illisible']} dates restent illisibles."]
    return "\n".join(lignes) + "\n"


def main() -> None:
    propre, comptes = nettoyer(charger_brut())
    taux, residuel = estimer_bruit_residuel(propre)
    texte = rediger(comptes, taux, residuel, verifier_test())
    sortie = RACINE / "docs" / "audit_anomalies.md"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_text(texte, encoding="utf-8")
    print(texte)
    print(f"Écrit : {sortie}")


if __name__ == "__main__":
    main()
