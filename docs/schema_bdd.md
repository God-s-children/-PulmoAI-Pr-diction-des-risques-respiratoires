# Schéma de la base DuckDB

- **Ticket** : PULMO-018 (#18)
- **Script** : [`src/db/schema.sql`](../src/db/schema.sql), rejouable (`IF NOT EXISTS`, aucune donnée effacée)
- **Fichier de base** : `data/pulmoai.duckdb` (`chemins.database` dans `config/config.yaml`), hors du dépôt
- **Chargement des données** : `python src/db/import_data.py --config config/config.yaml` (PULMO-019), qui reconstruit la base entière dans un fichier temporaire puis remplace l'ancienne, ce qui contourne la limite de DuckDB sur les clés étrangères décrite plus bas

## Création

Avec l'interface en ligne de commande de DuckDB :

```bash
duckdb data/pulmoai.duckdb < src/db/schema.sql
duckdb data/pulmoai.duckdb -c ".tables"
```

Sans elle, avec le paquet Python `duckdb` (dans `requirements.txt`) :

```powershell
python src/db/create_schema.py --config config/config.yaml
```

La base vide pèse environ 270 Ko.

## Conventions communes aux 8 tables

| Élément | Choix | Raison |
|---|---|---|
| Clé primaire | `id INTEGER PRIMARY KEY`, valeur par défaut tirée d'une séquence propre à la table (`seq_<table>`) | DuckDB n'a pas d'auto-incrément ; la séquence en tient lieu |
| Unicité | `UNIQUE (departement, semaine)` | Une seule ligne par département et par semaine : un doublon est refusé à l'insertion |
| `departement` | `VARCHAR(2)`, `CHECK` dans les 8 codes 75, 77, 78, 91, 92, 93, 94, 95 | Codes en texte (le zéro initial compte ailleurs en France) |
| `semaine` | `DATE` du **lundi** de la semaine ISO, `CHECK (isodow(semaine) = 1)` | Type date pour les calculs et les tris ; le contrôle refuse un autre jour |
| `semaine_iso` | `VARCHAR(8)` au format AAAA-Www | Jointure directe avec les fichiers CSV du pipeline |
| Mesures | `FLOAT` (réel simple précision), `CHECK >= 0` pour les concentrations et les taux | Précision suffisante pour des moyennes hebdomadaires |
| Indicateurs | `BOOLEAN NOT NULL` | `vacances`, `ferie`, `periode_covid`, `is_outlier`… |
| Effectifs | `INTEGER` (`population`), `SMALLINT` (année, numéro de semaine) | Valeurs entières exactes |

## Diagramme entité relation

Les 7 tables sources sont indépendantes : elles partagent la clé (`departement`, `semaine`) sans dépendre les unes des autres. La seule clé étrangère va de `features` vers `oscour`, car chaque ligne du jeu de modélisation correspond à une semaine sanitaire observée (jointure à gauche depuis `oscour_clean`, PULMO-016). Il faut donc charger `oscour` avant `features`.

```mermaid
erDiagram
    oscour ||--o| features : "departement, semaine"
    oscour {
        INTEGER id PK
        VARCHAR departement UK
        DATE semaine UK
        FLOAT taux_passages_asthme_sau
    }
    pollution {
        INTEGER id PK
        VARCHAR departement UK
        DATE semaine UK
        FLOAT pm25_mean
        FLOAT no2_mean
        FLOAT o3_mean
    }
    meteo {
        INTEGER id PK
        VARCHAR departement UK
        DATE semaine UK
        FLOAT temperature_mean
        FLOAT humidity_mean
    }
    sentinelles {
        INTEGER id PK
        VARCHAR departement UK
        DATE semaine UK
        FLOAT ira_incidence_regional
    }
    vacances {
        INTEGER id PK
        VARCHAR departement UK
        DATE semaine UK
        BOOLEAN vacances
    }
    feries {
        INTEGER id PK
        VARCHAR departement UK
        DATE semaine UK
        BOOLEAN ferie
    }
    covid {
        INTEGER id PK
        VARCHAR departement UK
        DATE semaine UK
        BOOLEAN periode_covid
    }
    features {
        INTEGER id PK
        VARCHAR departement FK
        DATE semaine FK
        FLOAT taux_asthme
        FLOAT pm25_lag0
        FLOAT taux_asthme_lag1
    }
```

Les tables `pollution`, `meteo`, `sentinelles`, `vacances`, `feries` et `covid` n'ont pas de clé étrangère vers `oscour` : elles couvrent parfois des semaines sans donnée sanitaire (par exemple `covid` commence en 2020-W01, `oscour` en 2021-W01), et une contrainte les empêcherait d'être chargées en entier.

Le pollen (PULMO-077) et la population (PULMO-014) n'ont pas de table propre parmi les 8 tables du ticket : leurs colonnes sont dans `features` (`pollen_total`, `pollen_<espece>`, `population`, `annee_population`).

## Tables

### `oscour`

Passages aux urgences pour asthme après nettoyage (`data/clean/oscour_clean.csv`, PULMO-008). Table de référence de la clé étrangère de `features`.

| Colonne | Type | Contraintes | Description |
|---|---|---|---|
| `id` | INTEGER | clé primaire ; DEFAULT nextval('seq_oscour') | Identifiant technique de la ligne |
| `departement` | VARCHAR(2) | NOT NULL ; CHECK dans les 8 codes | Code du département |
| `semaine` | DATE | NOT NULL ; CHECK isodow(semaine) = 1 | Lundi de la semaine ISO |
| `semaine_iso` | VARCHAR(8) | NOT NULL | Semaine au format AAAA-Www (clé des fichiers CSV) |
| `sursaud_cl_age_gene` | VARCHAR | NOT NULL | Classe d'âge Odissé (Tous âges) |
| `taux_passages_asthme_sau` | FLOAT | NOT NULL ; CHECK taux_passages_asthme_sau >= 0 | Taux de passages aux urgences pour asthme, pour 100 000 passages |
| `z_score` | FLOAT | — | Score z robuste dans le département |
| `is_outlier` | BOOLEAN | NOT NULL | Valeur atypique signalée |
| `is_masked` | BOOLEAN | NOT NULL | Taux masqué par la source |
| `is_imputed` | BOOLEAN | NOT NULL | Taux imputé au nettoyage |

### `pollution`

Concentrations CAMS hebdomadaires (`data/clean/pollution_semaine.csv`, PULMO-009).

| Colonne | Type | Contraintes | Description |
|---|---|---|---|
| `id` | INTEGER | clé primaire ; DEFAULT nextval('seq_pollution') | Identifiant technique de la ligne |
| `departement` | VARCHAR(2) | NOT NULL ; CHECK dans les 8 codes | Code du département |
| `semaine` | DATE | NOT NULL ; CHECK isodow(semaine) = 1 | Lundi de la semaine ISO |
| `semaine_iso` | VARCHAR(8) | NOT NULL | Semaine au format AAAA-Www (clé des fichiers CSV) |
| `pm25_mean` | FLOAT | CHECK pm25_mean >= 0 | PM2.5 moyenne hebdomadaire (µg/m³) |
| `no2_mean` | FLOAT | CHECK no2_mean >= 0 | NO2 moyenne hebdomadaire (µg/m³) |
| `o3_mean` | FLOAT | CHECK o3_mean >= 0 | O3 moyenne hebdomadaire (µg/m³) |
| `pm25_std` | FLOAT | CHECK pm25_std >= 0 | Écart type journalier de PM2.5 (µg/m³) |
| `no2_std` | FLOAT | CHECK no2_std >= 0 | Écart type journalier de NO2 (µg/m³) |
| `o3_std` | FLOAT | CHECK o3_std >= 0 | Écart type journalier d'O3 (µg/m³) |

### `meteo`

Température et humidité ERA5 hebdomadaires (`data/clean/meteo_semaine.csv`, PULMO-010).

| Colonne | Type | Contraintes | Description |
|---|---|---|---|
| `id` | INTEGER | clé primaire ; DEFAULT nextval('seq_meteo') | Identifiant technique de la ligne |
| `departement` | VARCHAR(2) | NOT NULL ; CHECK dans les 8 codes | Code du département |
| `semaine` | DATE | NOT NULL ; CHECK isodow(semaine) = 1 | Lundi de la semaine ISO |
| `semaine_iso` | VARCHAR(8) | NOT NULL | Semaine au format AAAA-Www (clé des fichiers CSV) |
| `temperature_mean` | FLOAT | — | Température moyenne à 2 m (°C) |
| `temperature_std` | FLOAT | CHECK temperature_std >= 0 | Écart type journalier de température (°C) |
| `humidity_mean` | FLOAT | CHECK humidity_mean BETWEEN 0 AND 100 | Humidité relative moyenne (%) |
| `humidity_std` | FLOAT | CHECK humidity_std >= 0 | Écart type journalier d'humidité (%) |

### `sentinelles`

Infections respiratoires aiguës, incidence régionale répliquée par département (`data/clean/sentinelles_semaine.csv`, PULMO-011).

| Colonne | Type | Contraintes | Description |
|---|---|---|---|
| `id` | INTEGER | clé primaire ; DEFAULT nextval('seq_sentinelles') | Identifiant technique de la ligne |
| `departement` | VARCHAR(2) | NOT NULL ; CHECK dans les 8 codes | Code du département |
| `semaine` | DATE | NOT NULL ; CHECK isodow(semaine) = 1 | Lundi de la semaine ISO |
| `semaine_iso` | VARCHAR(8) | NOT NULL | Semaine au format AAAA-Www (clé des fichiers CSV) |
| `ira_incidence_regional` | FLOAT | CHECK ira_incidence_regional >= 0 | Incidence des infections respiratoires aiguës en Île-de-France (cas pour 100 000 habitants) |
| `source` | VARCHAR | NOT NULL | Source (Sentinelles) |

### `vacances`

Vacances scolaires de la zone C (`data/clean/vacances_semaine.csv`, PULMO-012).

| Colonne | Type | Contraintes | Description |
|---|---|---|---|
| `id` | INTEGER | clé primaire ; DEFAULT nextval('seq_vacances') | Identifiant technique de la ligne |
| `departement` | VARCHAR(2) | NOT NULL ; CHECK dans les 8 codes | Code du département |
| `semaine` | DATE | NOT NULL ; CHECK isodow(semaine) = 1 | Lundi de la semaine ISO |
| `semaine_iso` | VARCHAR(8) | NOT NULL | Semaine au format AAAA-Www (clé des fichiers CSV) |
| `zone` | VARCHAR(1) | NOT NULL | Zone de vacances (C) |
| `vacances` | BOOLEAN | NOT NULL | Au moins un jour de vacances scolaires dans la semaine |

### `feries`

Jours fériés nationaux (`data/clean/feries_semaine.csv`, PULMO-013).

| Colonne | Type | Contraintes | Description |
|---|---|---|---|
| `id` | INTEGER | clé primaire ; DEFAULT nextval('seq_feries') | Identifiant technique de la ligne |
| `departement` | VARCHAR(2) | NOT NULL ; CHECK dans les 8 codes | Code du département |
| `semaine` | DATE | NOT NULL ; CHECK isodow(semaine) = 1 | Lundi de la semaine ISO |
| `semaine_iso` | VARCHAR(8) | NOT NULL | Semaine au format AAAA-Www (clé des fichiers CSV) |
| `ferie` | BOOLEAN | NOT NULL | Au moins un jour férié national dans la semaine |

### `covid`

Indicateur de la période Covid (`data/clean/covid_semaine.csv`, PULMO-015), de 2020-W01 à la fin de la période.

| Colonne | Type | Contraintes | Description |
|---|---|---|---|
| `id` | INTEGER | clé primaire ; DEFAULT nextval('seq_covid') | Identifiant technique de la ligne |
| `departement` | VARCHAR(2) | NOT NULL ; CHECK dans les 8 codes | Code du département |
| `semaine` | DATE | NOT NULL ; CHECK isodow(semaine) = 1 | Lundi de la semaine ISO |
| `semaine_iso` | VARCHAR(8) | NOT NULL | Semaine au format AAAA-Www (clé des fichiers CSV) |
| `periode_covid` | BOOLEAN | NOT NULL | Semaine des années ISO 2020 ou 2021 |

### `features`

Jeu de modélisation (`data/features/features.csv`, PULMO-016 et PULMO-017) : 76 colonnes du fichier, plus `id` et `semaine_iso`. Clé étrangère (`departement`, `semaine`) vers `oscour`. Description détaillée des variables : [docs/features.md](features.md).

| Colonne | Type | Contraintes | Description |
|---|---|---|---|
| `id` | INTEGER | clé primaire ; DEFAULT nextval('seq_features') | Identifiant technique de la ligne |
| `departement` | VARCHAR(2) | NOT NULL ; CHECK dans les 8 codes | Code du département |
| `semaine` | DATE | NOT NULL ; CHECK isodow(semaine) = 1 | Lundi de la semaine ISO |
| `semaine_iso` | VARCHAR(8) | NOT NULL | Semaine au format AAAA-Www (clé des fichiers CSV) |
| `taux_asthme` | FLOAT | NOT NULL ; CHECK taux_asthme >= 0 | Taux de passages aux urgences pour asthme, tous âges (Odissé, OSCOUR®) ; cible des modèles (pour 100 000 passages) |
| `pm25_mean` | FLOAT | — | Concentration moyenne hebdomadaire de PM2.5 (CAMS, moyenne pondérée par surface) (µg/m³) |
| `no2_mean` | FLOAT | — | Concentration moyenne hebdomadaire de NO2 (CAMS) (µg/m³) |
| `o3_mean` | FLOAT | — | Concentration moyenne hebdomadaire d'O3 (CAMS) (µg/m³) |
| `pollen_total` | FLOAT | CHECK pollen_total >= 0 | Somme des concentrations moyennes hebdomadaires des 6 espèces de pollen (CAMS, prévision J0) ; vide avant 2023-W50 (grains/m³) |
| `temperature_mean` | FLOAT | — | Température moyenne hebdomadaire à 2 m (ERA5) (°C) |
| `humidity_mean` | FLOAT | — | Humidité relative moyenne hebdomadaire (formule de Magnus, ERA5) (%) |
| `ira_incidence_regional` | FLOAT | — | Incidence hebdomadaire des infections respiratoires aiguës en Île-de-France (Réseau Sentinelles), identique pour les 8 départements (cas pour 100 000 habitants) |
| `vacances` | BOOLEAN | NOT NULL | Semaine comptant au moins un jour de vacances scolaires de la zone C |
| `ferie` | BOOLEAN | NOT NULL | Semaine comptant au moins un jour férié national |
| `periode_covid` | BOOLEAN | NOT NULL | Semaine des années ISO 2020 ou 2021 (période Covid) |
| `population` | INTEGER | — | Population du département au 1er janvier de l'année (INSEE, estimations) (habitants) |
| `date_complet` | DATE | — | Lundi de la semaine |
| `sursaud_cl_age_gene` | VARCHAR | — | Classe d'âge Odissé (une seule : Tous âges) |
| `z_score` | FLOAT | — | Score z robuste du taux d'asthme dans son département (PULMO-008) (sans unité) |
| `is_outlier` | BOOLEAN | NOT NULL | Valeur atypique signalée par le nettoyage (PULMO-008) |
| `is_masked` | BOOLEAN | NOT NULL | Taux masqué par la source (secret statistique) |
| `is_imputed` | BOOLEAN | NOT NULL | Taux imputé au nettoyage |
| `pm25_std` | FLOAT | — | Écart type des moyennes journalières de PM2.5 dans la semaine (µg/m³) |
| `no2_std` | FLOAT | — | Écart type des moyennes journalières de NO2 dans la semaine (µg/m³) |
| `o3_std` | FLOAT | — | Écart type des moyennes journalières d'O3 dans la semaine (µg/m³) |
| `pollen_aulne` | FLOAT | — | Concentration moyenne hebdomadaire de pollen d'aulne (CAMS) ; vide avant 2023-W50 (grains/m³) |
| `pollen_bouleau` | FLOAT | — | Concentration moyenne hebdomadaire de pollen de bouleau (CAMS) ; vide avant 2023-W50 (grains/m³) |
| `pollen_graminees` | FLOAT | — | Concentration moyenne hebdomadaire de pollen de graminées (CAMS) ; vide avant 2023-W50 (grains/m³) |
| `pollen_armoise` | FLOAT | — | Concentration moyenne hebdomadaire de pollen d'armoise (CAMS) ; vide avant 2023-W50 (grains/m³) |
| `pollen_olivier` | FLOAT | — | Concentration moyenne hebdomadaire de pollen d'olivier (CAMS) ; vide avant 2023-W50 (grains/m³) |
| `pollen_ambroisie` | FLOAT | — | Concentration moyenne hebdomadaire de pollen d'ambroisie (CAMS) ; vide avant 2023-W50 (grains/m³) |
| `temperature_std` | FLOAT | — | Écart type des moyennes journalières de température dans la semaine (°C) |
| `humidity_std` | FLOAT | — | Écart type des moyennes journalières d'humidité dans la semaine (%) |
| `source_ira` | VARCHAR | — | Source de l'incidence des infections respiratoires aiguës |
| `zone_vacances` | VARCHAR(1) | — | Zone de vacances scolaires du département |
| `annee_population` | SMALLINT | — | Année du recensement ou de l'estimation de population utilisée |
| `pm25_lag0` | FLOAT | — | Retard 0 : PM2.5 de la semaine courante (t), même département (copie de `pm25_mean`) (µg/m³) |
| `pm25_lag1` | FLOAT | — | Retard 1 : PM2.5 de la semaine t - 1, même département (µg/m³) |
| `pm25_lag2` | FLOAT | — | Retard 2 : PM2.5 de la semaine t - 2, même département (µg/m³) |
| `pm25_lag3` | FLOAT | — | Retard 3 : PM2.5 de la semaine t - 3, même département (µg/m³) |
| `pm25_lag4` | FLOAT | — | Retard 4 : PM2.5 de la semaine t - 4, même département (µg/m³) |
| `no2_lag0` | FLOAT | — | Retard 0 : NO2 de la semaine courante (t), même département (copie de `no2_mean`) (µg/m³) |
| `no2_lag1` | FLOAT | — | Retard 1 : NO2 de la semaine t - 1, même département (µg/m³) |
| `no2_lag2` | FLOAT | — | Retard 2 : NO2 de la semaine t - 2, même département (µg/m³) |
| `no2_lag3` | FLOAT | — | Retard 3 : NO2 de la semaine t - 3, même département (µg/m³) |
| `no2_lag4` | FLOAT | — | Retard 4 : NO2 de la semaine t - 4, même département (µg/m³) |
| `o3_lag0` | FLOAT | — | Retard 0 : O3 de la semaine courante (t), même département (copie de `o3_mean`) (µg/m³) |
| `o3_lag1` | FLOAT | — | Retard 1 : O3 de la semaine t - 1, même département (µg/m³) |
| `o3_lag2` | FLOAT | — | Retard 2 : O3 de la semaine t - 2, même département (µg/m³) |
| `o3_lag3` | FLOAT | — | Retard 3 : O3 de la semaine t - 3, même département (µg/m³) |
| `o3_lag4` | FLOAT | — | Retard 4 : O3 de la semaine t - 4, même département (µg/m³) |
| `temperature_lag0` | FLOAT | — | Retard 0 : température moyenne de la semaine courante (t), même département (copie de `temperature_mean`) (°C) |
| `temperature_lag1` | FLOAT | — | Retard 1 : température moyenne de la semaine t - 1, même département (°C) |
| `temperature_lag2` | FLOAT | — | Retard 2 : température moyenne de la semaine t - 2, même département (°C) |
| `temperature_lag3` | FLOAT | — | Retard 3 : température moyenne de la semaine t - 3, même département (°C) |
| `temperature_lag4` | FLOAT | — | Retard 4 : température moyenne de la semaine t - 4, même département (°C) |
| `humidity_lag0` | FLOAT | — | Retard 0 : humidité relative moyenne de la semaine courante (t), même département (copie de `humidity_mean`) (%) |
| `humidity_lag1` | FLOAT | — | Retard 1 : humidité relative moyenne de la semaine t - 1, même département (%) |
| `humidity_lag2` | FLOAT | — | Retard 2 : humidité relative moyenne de la semaine t - 2, même département (%) |
| `humidity_lag3` | FLOAT | — | Retard 3 : humidité relative moyenne de la semaine t - 3, même département (%) |
| `humidity_lag4` | FLOAT | — | Retard 4 : humidité relative moyenne de la semaine t - 4, même département (%) |
| `ira_lag0` | FLOAT | — | Retard 0 : incidence des infections respiratoires aiguës de la semaine courante (t), même département (copie de `ira_incidence_regional`) (cas pour 100 000 habitants) |
| `ira_lag1` | FLOAT | — | Retard 1 : incidence des infections respiratoires aiguës de la semaine t - 1, même département (cas pour 100 000 habitants) |
| `pollen_lag0` | FLOAT | — | Retard 0 : pollen total de la semaine courante (t), même département (copie de `pollen_total`) (grains/m³) |
| `pollen_lag1` | FLOAT | — | Retard 1 : pollen total de la semaine t - 1, même département (grains/m³) |
| `taux_asthme_lag1` | FLOAT | — | Retard 1 : taux de passages pour asthme de la semaine t - 1, même département (pour 100 000 passages) |
| `taux_asthme_lag2` | FLOAT | — | Retard 2 : taux de passages pour asthme de la semaine t - 2, même département (pour 100 000 passages) |
| `taux_asthme_lag3` | FLOAT | — | Retard 3 : taux de passages pour asthme de la semaine t - 3, même département (pour 100 000 passages) |
| `taux_asthme_lag4` | FLOAT | — | Retard 4 : taux de passages pour asthme de la semaine t - 4, même département (pour 100 000 passages) |
| `week_of_year` | SMALLINT | CHECK week_of_year BETWEEN 1 AND 53 | Numéro de la semaine ISO dans l'année (semaine) |
| `week_of_year_sin` | FLOAT | — | sin(2π × week_of_year / 52,18), saisonnalité continue (sans unité) |
| `week_of_year_cos` | FLOAT | — | cos(2π × week_of_year / 52,18), saisonnalité continue (sans unité) |
| `pm25_ma2` | FLOAT | — | Moyenne mobile arrière de PM2.5 sur 2 semaines (t à t - 1), vide si une semaine manque (µg/m³) |
| `pm25_ma4` | FLOAT | — | Moyenne mobile arrière de PM2.5 sur 4 semaines (t à t - 3), vide si une semaine manque (µg/m³) |
| `no2_ma2` | FLOAT | — | Moyenne mobile arrière de NO2 sur 2 semaines (t à t - 1), vide si une semaine manque (µg/m³) |
| `no2_ma4` | FLOAT | — | Moyenne mobile arrière de NO2 sur 4 semaines (t à t - 3), vide si une semaine manque (µg/m³) |
| `o3_ma2` | FLOAT | — | Moyenne mobile arrière de O3 sur 2 semaines (t à t - 1), vide si une semaine manque (µg/m³) |
| `o3_ma4` | FLOAT | — | Moyenne mobile arrière de O3 sur 4 semaines (t à t - 3), vide si une semaine manque (µg/m³) |

## Limites

- DuckDB ne permet ni de modifier ni de supprimer une ligne de `oscour` référencée par `features` : pour recharger `oscour`, vider d'abord `features` (PULMO-019).
- DuckDB accepte la longueur de `VARCHAR(2)` sans l'imposer : c'est le `CHECK` sur les 8 codes qui garantit les 2 caractères.
- `FLOAT` est un réel simple précision (environ 7 chiffres significatifs), suffisant pour des moyennes hebdomadaires ; les calculs des modèles se font en double précision après lecture.
