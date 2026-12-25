# Audit des anomalies de transactions_train.csv

Lignes brutes : 423 495. Lignes après retrait des doublons : 419 302.

| Anomalie | Règle de détection | Lignes | % | Traitement |
|---|---|---:|---:|---|
| Ligne répétée à l'identique, identifiant compris | toutes les colonnes égales | 4 193 | 0.99 | Exclure (on garde la première) |
| Source mal écrite (WAVE, OM, banque, especes) | graphie différente des 4 valeurs officielles | 16 772 | 3.96 | Corriger vers la graphie officielle |
| Date au format JJ/MM/AAAA HH:MM | illisible en ISO, lisible en jour/mois | 12 579 | 2.97 | Corriger (lecture jour/mois) |
| Montant négatif | montant_fcfa < 0 alors que sens porte le sens | 1 677 | 0.40 | Corriger (valeur absolue) |
| Catégorie vide | categorie = '' | 8 386 | 1.98 | Exclure de l'entraînement ; conserver pour la prévision |
| Libellé vide | libelle = '' après retrait des espaces | 2 096 | 0.49 | Conserver (type d'opération et montant restent utiles) |
| Catégorie incompatible avec le type d'opération | type à catégorie imposée, catégorie différente | 1 725 | 0.41 | Corriger vers la catégorie imposée |
| Montant aberrant | >= 30 x la médiane utilisateur et catégorie | 418 | 0.10 | Conserver pour la catégorisation ; plafonner pour la prévision |

Parmi les catégories corrigées, 358 sont des crédits (transfert ou virement reçu) classés dans une catégorie de dépense.

## Bruit d'étiquettes non détectable par règle

Sur les types à catégorie imposée, 1.41 % des étiquettes sont fausses. Si le même taux touche les autres types (paiement marchand, transferts et virements émis), environ 4 089 étiquettes fausses y restent. Elles ne se distinguent pas d'un vrai choix de l'utilisateur par une règle ; elles seront traitées à l'entraînement (validation croisée).

## Fichier de test

| Contrôle | Lignes |
|---|---:|
| doublons | 0 |
| source_mal_ecrite | 0 |
| date_format_fr | 0 |
| montant_negatif | 0 |
| libelle_vide | 0 |
