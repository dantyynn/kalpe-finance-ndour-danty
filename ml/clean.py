"""Produit data/train_clean.parquet à partir de transactions_train.csv.

Lancement depuis la racine du dépôt :  python -m ml.clean
Le fichier produit est dans data/, donc ignoré par Git.
"""

from ml.cleaning import RACINE, charger_brut, nettoyer


def main() -> None:
    propre, comptes = nettoyer(charger_brut())
    sortie = RACINE / "data" / "train_clean.parquet"
    propre.to_parquet(sortie, index=False)
    for cle, n in comptes.items():
        print(f"{cle:28} {n:>8}")
    print(f"Écrit : {sortie}")


if __name__ == "__main__":
    main()
