-- Schéma PostgreSQL de Kalpé Finance.
-- Le script peut être relancé sans risque : il ne crée que ce qui manque.

CREATE TABLE IF NOT EXISTS utilisateurs (
    id                 SERIAL PRIMARY KEY,
    email              TEXT NOT NULL,
    nom                TEXT NOT NULL,
    mot_de_passe_hache TEXT NOT NULL,          -- jamais le mot de passe en clair
    cree_le            TIMESTAMP NOT NULL DEFAULT now()
);
-- Awa@mail.sn et awa@mail.sn désignent le même compte.
CREATE UNIQUE INDEX IF NOT EXISTS utilisateurs_email_unique ON utilisateurs (lower(email));

CREATE TABLE IF NOT EXISTS categories (
    code    TEXT PRIMARY KEY,
    libelle TEXT NOT NULL,
    type    TEXT NOT NULL CHECK (type IN ('depense', 'neutre', 'revenu'))
);

-- Un import = un fichier de relevé envoyé par un utilisateur.
CREATE TABLE IF NOT EXISTS imports (
    id             SERIAL PRIMARY KEY,
    utilisateur_id INTEGER NOT NULL REFERENCES utilisateurs (id) ON DELETE CASCADE,
    nom_fichier    TEXT NOT NULL,
    format         TEXT NOT NULL CHECK (format IN ('wave', 'orange_money', 'banque')),
    nb_importees   INTEGER NOT NULL DEFAULT 0,
    nb_doublons    INTEGER NOT NULL DEFAULT 0,
    importe_le     TIMESTAMP NOT NULL DEFAULT now(),
    UNIQUE (id, utilisateur_id)                -- cible de la clé étrangère de transactions
);

-- Lignes refusées à l'import, montrées à l'utilisateur avec leur motif (EF3).
CREATE TABLE IF NOT EXISTS lignes_rejetees (
    id           SERIAL PRIMARY KEY,
    import_id    INTEGER NOT NULL REFERENCES imports (id) ON DELETE CASCADE,
    numero_ligne INTEGER NOT NULL,
    contenu      TEXT NOT NULL,
    motif        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS lignes_rejetees_import ON lignes_rejetees (import_id);

CREATE TABLE IF NOT EXISTS transactions (
    id                SERIAL PRIMARY KEY,
    utilisateur_id    INTEGER NOT NULL REFERENCES utilisateurs (id) ON DELETE CASCADE,
    import_id         INTEGER NOT NULL,
    source            TEXT NOT NULL CHECK (source IN ('Wave', 'Orange Money', 'Banque')),
    reference         TEXT NOT NULL,           -- identifiant du relevé, ou empreinte pour la banque
    date_operation    TIMESTAMP NOT NULL,
    type_operation    TEXT,                    -- fourni par Orange Money seulement
    libelle           TEXT NOT NULL,
    montant_fcfa      INTEGER NOT NULL CHECK (montant_fcfa > 0),
    sens              TEXT NOT NULL CHECK (sens IN ('debit', 'credit')),
    categorie         TEXT NOT NULL REFERENCES categories (code),
    confiance         REAL NOT NULL CHECK (confiance BETWEEN 0 AND 1),
    origine_categorie TEXT NOT NULL CHECK (origine_categorie IN ('regle', 'modele', 'correction')),
    UNIQUE (utilisateur_id, source, reference),  -- import sans doublon (EF4)
    UNIQUE (id, utilisateur_id),                 -- cible de la clé étrangère de corrections
    FOREIGN KEY (import_id, utilisateur_id) REFERENCES imports (id, utilisateur_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS transactions_utilisateur_date ON transactions (utilisateur_id, date_operation);

-- Corrections de l'utilisateur, consultées avant le modèle (EF6).
CREATE TABLE IF NOT EXISTS corrections (
    id                 SERIAL PRIMARY KEY,
    utilisateur_id     INTEGER NOT NULL,
    transaction_id     INTEGER NOT NULL,
    commerce           TEXT NOT NULL,          -- libellé normalisé
    categorie_initiale TEXT NOT NULL REFERENCES categories (code),
    categorie_corrigee TEXT NOT NULL REFERENCES categories (code),
    corrige_le         TIMESTAMP NOT NULL DEFAULT now(),
    -- Clé double : on ne peut corriger que sa propre transaction (EF2).
    FOREIGN KEY (transaction_id, utilisateur_id)
        REFERENCES transactions (id, utilisateur_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS corrections_utilisateur_commerce
    ON corrections (utilisateur_id, commerce, corrige_le DESC);

-- Un seul plafond par utilisateur et par catégorie (EF8).
CREATE TABLE IF NOT EXISTS budgets (
    utilisateur_id INTEGER NOT NULL REFERENCES utilisateurs (id) ON DELETE CASCADE,
    categorie      TEXT NOT NULL REFERENCES categories (code),
    plafond_fcfa   INTEGER NOT NULL CHECK (plafond_fcfa > 0),
    PRIMARY KEY (utilisateur_id, categorie)
);

INSERT INTO categories (code, libelle, type) VALUES
    ('ALIM', 'Alimentation', 'depense'),
    ('RESTO', 'Restauration', 'depense'),
    ('TRANSP', 'Transport', 'depense'),
    ('LOGEM', 'Logement', 'depense'),
    ('FACTURE', 'Eau et électricité', 'depense'),
    ('TELECOM', 'Téléphone et internet', 'depense'),
    ('SANTE', 'Santé', 'depense'),
    ('EDUC', 'Éducation et formation', 'depense'),
    ('LOISIR', 'Loisirs et abonnements', 'depense'),
    ('HABILL', 'Habillement et beauté', 'depense'),
    ('FAMILLE', 'Famille et cérémonies', 'depense'),
    ('FRAIS', 'Frais financiers', 'depense'),
    ('EPARGNE', 'Épargne et tontine', 'neutre'),
    ('RETRAIT', 'Retrait d''espèces', 'neutre'),
    ('REVENU', 'Revenus', 'revenu')
ON CONFLICT (code) DO NOTHING;
