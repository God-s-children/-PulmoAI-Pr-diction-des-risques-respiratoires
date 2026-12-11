-- Schéma de la base DuckDB PulmoAI, maille département × semaine ISO (PULMO-018).
--
-- Usage : duckdb data/pulmoai.duckdb < src/db/schema.sql
--     ou : python -c "import duckdb; duckdb.connect('data/pulmoai.duckdb').execute(open('src/db/schema.sql', encoding='utf-8').read())"
-- Documentation : docs/schema_bdd.md. Le chargement des données relève de PULMO-019.
--
-- Conventions communes aux 8 tables :
-- - id : clé primaire entière, attribuée par une séquence propre à la table ;
-- - departement : VARCHAR(2), l'un des 8 codes d'Île-de-France ;
-- - semaine : DATE du lundi de la semaine ISO (contrôlé par CHECK isodow = 1) ;
-- - semaine_iso : la même semaine au format AAAA-Www, pour les jointures avec les fichiers CSV ;
-- - UNIQUE (departement, semaine) : une seule ligne par département et par semaine ;
-- - FLOAT pour les mesures, BOOLEAN pour les indicateurs, INTEGER pour les effectifs.
-- Le script est rejouable : IF NOT EXISTS partout, aucune donnée n'est effacée.

CREATE SEQUENCE IF NOT EXISTS seq_oscour START 1;
CREATE SEQUENCE IF NOT EXISTS seq_pollution START 1;
CREATE SEQUENCE IF NOT EXISTS seq_meteo START 1;
CREATE SEQUENCE IF NOT EXISTS seq_sentinelles START 1;
CREATE SEQUENCE IF NOT EXISTS seq_vacances START 1;
CREATE SEQUENCE IF NOT EXISTS seq_feries START 1;
CREATE SEQUENCE IF NOT EXISTS seq_covid START 1;
CREATE SEQUENCE IF NOT EXISTS seq_features START 1;

-- Passages aux urgences pour asthme (Odissé, OSCOUR®), après nettoyage (PULMO-008).
-- Table de référence : features la référence par (departement, semaine).
CREATE TABLE IF NOT EXISTS oscour (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_oscour'),
    departement VARCHAR(2) NOT NULL
        CHECK (departement IN ('75', '77', '78', '91', '92', '93', '94', '95')),
    semaine DATE NOT NULL CHECK (isodow(semaine) = 1),
    semaine_iso VARCHAR(8) NOT NULL,
    sursaud_cl_age_gene VARCHAR NOT NULL,
    taux_passages_asthme_sau FLOAT NOT NULL CHECK (taux_passages_asthme_sau >= 0),
    z_score FLOAT,
    is_outlier BOOLEAN NOT NULL,
    is_masked BOOLEAN NOT NULL,
    is_imputed BOOLEAN NOT NULL,
    UNIQUE (departement, semaine)
);

-- Concentrations CAMS de PM2.5, NO2 et O3, moyennes et écarts types hebdomadaires (PULMO-009).
CREATE TABLE IF NOT EXISTS pollution (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_pollution'),
    departement VARCHAR(2) NOT NULL
        CHECK (departement IN ('75', '77', '78', '91', '92', '93', '94', '95')),
    semaine DATE NOT NULL CHECK (isodow(semaine) = 1),
    semaine_iso VARCHAR(8) NOT NULL,
    pm25_mean FLOAT CHECK (pm25_mean >= 0),
    no2_mean FLOAT CHECK (no2_mean >= 0),
    o3_mean FLOAT CHECK (o3_mean >= 0),
    pm25_std FLOAT CHECK (pm25_std >= 0),
    no2_std FLOAT CHECK (no2_std >= 0),
    o3_std FLOAT CHECK (o3_std >= 0),
    UNIQUE (departement, semaine)
);

-- Température et humidité relative ERA5, moyennes et écarts types hebdomadaires (PULMO-010).
CREATE TABLE IF NOT EXISTS meteo (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_meteo'),
    departement VARCHAR(2) NOT NULL
        CHECK (departement IN ('75', '77', '78', '91', '92', '93', '94', '95')),
    semaine DATE NOT NULL CHECK (isodow(semaine) = 1),
    semaine_iso VARCHAR(8) NOT NULL,
    temperature_mean FLOAT,
    temperature_std FLOAT CHECK (temperature_std >= 0),
    humidity_mean FLOAT CHECK (humidity_mean BETWEEN 0 AND 100),
    humidity_std FLOAT CHECK (humidity_std >= 0),
    UNIQUE (departement, semaine)
);

-- Incidence régionale des infections respiratoires aiguës (Réseau Sentinelles, PULMO-011),
-- répliquée sur les 8 départements.
CREATE TABLE IF NOT EXISTS sentinelles (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_sentinelles'),
    departement VARCHAR(2) NOT NULL
        CHECK (departement IN ('75', '77', '78', '91', '92', '93', '94', '95')),
    semaine DATE NOT NULL CHECK (isodow(semaine) = 1),
    semaine_iso VARCHAR(8) NOT NULL,
    ira_incidence_regional FLOAT CHECK (ira_incidence_regional >= 0),
    source VARCHAR NOT NULL,
    UNIQUE (departement, semaine)
);

-- Vacances scolaires de la zone C (PULMO-012).
CREATE TABLE IF NOT EXISTS vacances (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_vacances'),
    departement VARCHAR(2) NOT NULL
        CHECK (departement IN ('75', '77', '78', '91', '92', '93', '94', '95')),
    semaine DATE NOT NULL CHECK (isodow(semaine) = 1),
    semaine_iso VARCHAR(8) NOT NULL,
    zone VARCHAR(1) NOT NULL,
    vacances BOOLEAN NOT NULL,
    UNIQUE (departement, semaine)
);

-- Jours fériés nationaux (PULMO-013).
CREATE TABLE IF NOT EXISTS feries (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_feries'),
    departement VARCHAR(2) NOT NULL
        CHECK (departement IN ('75', '77', '78', '91', '92', '93', '94', '95')),
    semaine DATE NOT NULL CHECK (isodow(semaine) = 1),
    semaine_iso VARCHAR(8) NOT NULL,
    ferie BOOLEAN NOT NULL,
    UNIQUE (departement, semaine)
);

-- Indicateur de la période Covid, années ISO 2020 et 2021 (PULMO-015). Commence en 2020-W01,
-- avant les autres tables.
CREATE TABLE IF NOT EXISTS covid (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_covid'),
    departement VARCHAR(2) NOT NULL
        CHECK (departement IN ('75', '77', '78', '91', '92', '93', '94', '95')),
    semaine DATE NOT NULL CHECK (isodow(semaine) = 1),
    semaine_iso VARCHAR(8) NOT NULL,
    periode_covid BOOLEAN NOT NULL,
    UNIQUE (departement, semaine)
);

-- Jeu de modélisation : table fusionnée (PULMO-016, dont pollen PULMO-077 et population
-- PULMO-014) et variables dérivées (PULMO-017). Chaque ligne correspond à une semaine de oscour.
CREATE TABLE IF NOT EXISTS features (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_features'),
    departement VARCHAR(2) NOT NULL
        CHECK (departement IN ('75', '77', '78', '91', '92', '93', '94', '95')),
    semaine DATE NOT NULL CHECK (isodow(semaine) = 1),
    semaine_iso VARCHAR(8) NOT NULL,
    taux_asthme FLOAT NOT NULL CHECK (taux_asthme >= 0),
    pm25_mean FLOAT,
    no2_mean FLOAT,
    o3_mean FLOAT,
    pollen_total FLOAT CHECK (pollen_total >= 0),
    temperature_mean FLOAT,
    humidity_mean FLOAT,
    ira_incidence_regional FLOAT,
    vacances BOOLEAN NOT NULL,
    ferie BOOLEAN NOT NULL,
    periode_covid BOOLEAN NOT NULL,
    population INTEGER,
    date_complet DATE,
    sursaud_cl_age_gene VARCHAR,
    z_score FLOAT,
    is_outlier BOOLEAN NOT NULL,
    is_masked BOOLEAN NOT NULL,
    is_imputed BOOLEAN NOT NULL,
    pm25_std FLOAT,
    no2_std FLOAT,
    o3_std FLOAT,
    pollen_aulne FLOAT,
    pollen_bouleau FLOAT,
    pollen_graminees FLOAT,
    pollen_armoise FLOAT,
    pollen_olivier FLOAT,
    pollen_ambroisie FLOAT,
    temperature_std FLOAT,
    humidity_std FLOAT,
    source_ira VARCHAR,
    zone_vacances VARCHAR(1),
    annee_population SMALLINT,
    pm25_lag0 FLOAT,
    pm25_lag1 FLOAT,
    pm25_lag2 FLOAT,
    pm25_lag3 FLOAT,
    pm25_lag4 FLOAT,
    no2_lag0 FLOAT,
    no2_lag1 FLOAT,
    no2_lag2 FLOAT,
    no2_lag3 FLOAT,
    no2_lag4 FLOAT,
    o3_lag0 FLOAT,
    o3_lag1 FLOAT,
    o3_lag2 FLOAT,
    o3_lag3 FLOAT,
    o3_lag4 FLOAT,
    temperature_lag0 FLOAT,
    temperature_lag1 FLOAT,
    temperature_lag2 FLOAT,
    temperature_lag3 FLOAT,
    temperature_lag4 FLOAT,
    humidity_lag0 FLOAT,
    humidity_lag1 FLOAT,
    humidity_lag2 FLOAT,
    humidity_lag3 FLOAT,
    humidity_lag4 FLOAT,
    ira_lag0 FLOAT,
    ira_lag1 FLOAT,
    pollen_lag0 FLOAT,
    pollen_lag1 FLOAT,
    taux_asthme_lag1 FLOAT,
    taux_asthme_lag2 FLOAT,
    taux_asthme_lag3 FLOAT,
    taux_asthme_lag4 FLOAT,
    week_of_year SMALLINT CHECK (week_of_year BETWEEN 1 AND 53),
    week_of_year_sin FLOAT,
    week_of_year_cos FLOAT,
    pm25_ma2 FLOAT,
    pm25_ma4 FLOAT,
    no2_ma2 FLOAT,
    no2_ma4 FLOAT,
    o3_ma2 FLOAT,
    o3_ma4 FLOAT,
    UNIQUE (departement, semaine),
    FOREIGN KEY (departement, semaine) REFERENCES oscour (departement, semaine)
);
