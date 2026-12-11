# Variables du jeu de modélisation (`data/features/features.csv`)

- **Ticket** : PULMO-017 (#17)
- **Produit par** : `python src/processing/feature_engineering.py --config config/config.yaml`, à partir de `data/merged/data_merged.csv` (PULMO-016)
- **Contenu au 11/12/2026** : 2440 lignes (8 départements × 305 semaines, de 2021-W05 à 2026-W49) et 76 colonnes, dont 42 variables dérivées

## Règles de construction

1. **Par département, sur les vraies semaines.** Le retard *k* de la semaine *t* est la valeur de la semaine *t − k* du même département. Si cette semaine manque, le retard est vide : ce n'est jamais simplement la ligne précédente du fichier.
2. **Aucune fuite du futur.** Les retards sont positifs ou nuls et les moyennes mobiles sont arrière : elles portent sur la semaine courante et les précédentes. Une variable de la semaine *t* ne dépend donc d'aucune donnée postérieure à *t*, ce que vérifie `tests/test_feature_engineering.py`.
3. **Retards autorégressifs strictement passés.** `taux_asthme_lag1` à `taux_asthme_lag4` existent, mais pas de retard 0, qui serait la cible elle-même.
4. **Pas d'imputation.** Les 4 premières semaines de chaque département (2021-W01 à 2021-W04), où les retards ne sont pas définis, sont supprimées : 32 lignes en tout. Les autres valeurs manquantes restent vides, en pratique le pollen avant 2023-W50 : `pollen_lag0` est vide à 48,9 % et `pollen_lag1` à 49,2 %.
5. **Saisonnalité continue.** `week_of_year_sin` et `week_of_year_cos` placent les semaines sur un cercle (période de 52,18 semaines, durée moyenne d'une année ISO) : la semaine 52 est ainsi proche de la semaine 1.

Les plages attendues sont des bornes de plausibilité physique ou administrative. Les plages observées sont calculées sur le fichier du 11/12/2026, valeurs manquantes exclues.

## Colonnes

| Variable | Description | Unité | Type | Plage attendue | Plage observée (11/12/2026) |
|---|---|---|---|---|---|
| `departement` | Code du département (75, 77, 78, 91, 92, 93, 94, 95) | — | texte (2 caractères) | 8 codes d'Île-de-France |  |
| `semaine` | Semaine ISO, du lundi au dimanche | — | texte AAAA-Www | 2021-W05 à 2026-W49 |  |
| `taux_asthme` | Taux de passages aux urgences pour asthme, tous âges (Odissé, OSCOUR®) ; cible des modèles | pour 100 000 passages | réel | 0 à 10 000 | 202,71 à 5 493,64 |
| `pm25_mean` | Concentration moyenne hebdomadaire de PM2.5 (CAMS, moyenne pondérée par surface) | µg/m³ | réel | 0 à 150 | 3,26 à 28,66 |
| `no2_mean` | Concentration moyenne hebdomadaire de NO2 (CAMS) | µg/m³ | réel | 0 à 200 | 2,29 à 46,92 |
| `o3_mean` | Concentration moyenne hebdomadaire d'O3 (CAMS) | µg/m³ | réel | 0 à 180 | 7,91 à 101,28 |
| `pollen_total` | Somme des concentrations moyennes hebdomadaires des 6 espèces de pollen (CAMS, prévision J0) ; vide avant 2023-W50 | grains/m³ | réel, manquant possible | 0 à 1 000 | 0,00 à 198,77 |
| `temperature_mean` | Température moyenne hebdomadaire à 2 m (ERA5) | °C | réel | -20 à 40 | -2,68 à 29,66 |
| `humidity_mean` | Humidité relative moyenne hebdomadaire (formule de Magnus, ERA5) | % | réel | 0 à 100 | 39,72 à 95,80 |
| `ira_incidence_regional` | Incidence hebdomadaire des infections respiratoires aiguës en Île-de-France (Réseau Sentinelles), identique pour les 8 départements | cas pour 100 000 habitants | entier | 0 à 3 000 | 15,00 à 503,00 |
| `vacances` | Semaine comptant au moins un jour de vacances scolaires de la zone C | — | booléen | True / False |  |
| `ferie` | Semaine comptant au moins un jour férié national | — | booléen | True / False |  |
| `periode_covid` | Semaine des années ISO 2020 ou 2021 (période Covid) | — | booléen | True / False |  |
| `population` | Population du département au 1er janvier de l'année (INSEE, estimations) | habitants | entier | 1 000 000 à 2 500 000 | 1 256 607 à 2 133 111 |
| `date_complet` | Lundi de la semaine | — | date AAAA-MM-JJ | 2021-02-01 à 2026-11-30 |  |
| `sursaud_cl_age_gene` | Classe d'âge Odissé (une seule : Tous âges) | — | texte | Tous âges |  |
| `z_score` | Score z robuste du taux d'asthme dans son département (PULMO-008) | sans unité | réel | -5 à 10 | -2,12 à 5,79 |
| `is_outlier` | Valeur atypique signalée par le nettoyage (PULMO-008) | — | booléen | True / False |  |
| `is_masked` | Taux masqué par la source (secret statistique) | — | booléen | True / False |  |
| `is_imputed` | Taux imputé au nettoyage | — | booléen | True / False |  |
| `pm25_std` | Écart type des moyennes journalières de PM2.5 dans la semaine | µg/m³ | réel | 0 à 100 | 0,26 à 19,32 |
| `no2_std` | Écart type des moyennes journalières de NO2 dans la semaine | µg/m³ | réel | 0 à 100 | 0,39 à 21,81 |
| `o3_std` | Écart type des moyennes journalières d'O3 dans la semaine | µg/m³ | réel | 0 à 100 | 1,39 à 29,16 |
| `pollen_aulne` | Concentration moyenne hebdomadaire de pollen d'aulne (CAMS) ; vide avant 2023-W50 | grains/m³ | réel, manquant possible | 0 à 1 000 | 0,00 à 144,54 |
| `pollen_bouleau` | Concentration moyenne hebdomadaire de pollen de bouleau (CAMS) ; vide avant 2023-W50 | grains/m³ | réel, manquant possible | 0 à 1 000 | 0,00 à 197,90 |
| `pollen_graminees` | Concentration moyenne hebdomadaire de pollen de graminées (CAMS) ; vide avant 2023-W50 | grains/m³ | réel, manquant possible | 0 à 1 000 | 0,00 à 80,76 |
| `pollen_armoise` | Concentration moyenne hebdomadaire de pollen d'armoise (CAMS) ; vide avant 2023-W50 | grains/m³ | réel, manquant possible | 0 à 1 000 | 0,00 à 29,83 |
| `pollen_olivier` | Concentration moyenne hebdomadaire de pollen d'olivier (CAMS) ; vide avant 2023-W50 | grains/m³ | réel, manquant possible | 0 à 1 000 | 0,00 à 1,23 |
| `pollen_ambroisie` | Concentration moyenne hebdomadaire de pollen d'ambroisie (CAMS) ; vide avant 2023-W50 | grains/m³ | réel, manquant possible | 0 à 1 000 | 0,00 à 2,17 |
| `temperature_std` | Écart type des moyennes journalières de température dans la semaine | °C | réel | 0 à 15 | 0,99 à 6,82 |
| `humidity_std` | Écart type des moyennes journalières d'humidité dans la semaine | % | réel | 0 à 50 | 3,05 à 25,27 |
| `source_ira` | Source de l'incidence des infections respiratoires aiguës | — | texte | Sentinelles |  |
| `zone_vacances` | Zone de vacances scolaires du département | — | texte | C |  |
| `annee_population` | Année du recensement ou de l'estimation de population utilisée | — | entier | 2021 à 2026 | 2 021,00 à 2 026,00 |
| `pm25_lag0` | Retard 0 : PM2.5 de la semaine courante (t), même département (copie de `pm25_mean`) | µg/m³ | réel | 0 à 150 | 3,26 à 28,66 |
| `pm25_lag1` | Retard 1 : PM2.5 de la semaine t - 1, même département | µg/m³ | réel | 0 à 150 | 3,26 à 28,66 |
| `pm25_lag2` | Retard 2 : PM2.5 de la semaine t - 2, même département | µg/m³ | réel | 0 à 150 | 3,26 à 28,66 |
| `pm25_lag3` | Retard 3 : PM2.5 de la semaine t - 3, même département | µg/m³ | réel | 0 à 150 | 3,26 à 28,66 |
| `pm25_lag4` | Retard 4 : PM2.5 de la semaine t - 4, même département | µg/m³ | réel | 0 à 150 | 3,26 à 28,66 |
| `no2_lag0` | Retard 0 : NO2 de la semaine courante (t), même département (copie de `no2_mean`) | µg/m³ | réel | 0 à 200 | 2,29 à 46,92 |
| `no2_lag1` | Retard 1 : NO2 de la semaine t - 1, même département | µg/m³ | réel | 0 à 200 | 2,29 à 46,92 |
| `no2_lag2` | Retard 2 : NO2 de la semaine t - 2, même département | µg/m³ | réel | 0 à 200 | 2,29 à 46,92 |
| `no2_lag3` | Retard 3 : NO2 de la semaine t - 3, même département | µg/m³ | réel | 0 à 200 | 2,29 à 46,92 |
| `no2_lag4` | Retard 4 : NO2 de la semaine t - 4, même département | µg/m³ | réel | 0 à 200 | 2,29 à 46,92 |
| `o3_lag0` | Retard 0 : O3 de la semaine courante (t), même département (copie de `o3_mean`) | µg/m³ | réel | 0 à 180 | 7,91 à 101,28 |
| `o3_lag1` | Retard 1 : O3 de la semaine t - 1, même département | µg/m³ | réel | 0 à 180 | 7,91 à 101,28 |
| `o3_lag2` | Retard 2 : O3 de la semaine t - 2, même département | µg/m³ | réel | 0 à 180 | 7,91 à 101,28 |
| `o3_lag3` | Retard 3 : O3 de la semaine t - 3, même département | µg/m³ | réel | 0 à 180 | 7,91 à 101,28 |
| `o3_lag4` | Retard 4 : O3 de la semaine t - 4, même département | µg/m³ | réel | 0 à 180 | 7,91 à 101,28 |
| `temperature_lag0` | Retard 0 : température moyenne de la semaine courante (t), même département (copie de `temperature_mean`) | °C | réel | -20 à 40 | -2,68 à 29,66 |
| `temperature_lag1` | Retard 1 : température moyenne de la semaine t - 1, même département | °C | réel | -20 à 40 | -2,68 à 29,66 |
| `temperature_lag2` | Retard 2 : température moyenne de la semaine t - 2, même département | °C | réel | -20 à 40 | -2,68 à 29,66 |
| `temperature_lag3` | Retard 3 : température moyenne de la semaine t - 3, même département | °C | réel | -20 à 40 | -2,68 à 29,66 |
| `temperature_lag4` | Retard 4 : température moyenne de la semaine t - 4, même département | °C | réel | -20 à 40 | -2,68 à 29,66 |
| `humidity_lag0` | Retard 0 : humidité relative moyenne de la semaine courante (t), même département (copie de `humidity_mean`) | % | réel | 0 à 100 | 39,72 à 95,80 |
| `humidity_lag1` | Retard 1 : humidité relative moyenne de la semaine t - 1, même département | % | réel | 0 à 100 | 39,72 à 95,80 |
| `humidity_lag2` | Retard 2 : humidité relative moyenne de la semaine t - 2, même département | % | réel | 0 à 100 | 39,72 à 95,80 |
| `humidity_lag3` | Retard 3 : humidité relative moyenne de la semaine t - 3, même département | % | réel | 0 à 100 | 39,72 à 95,80 |
| `humidity_lag4` | Retard 4 : humidité relative moyenne de la semaine t - 4, même département | % | réel | 0 à 100 | 39,72 à 95,80 |
| `ira_lag0` | Retard 0 : incidence des infections respiratoires aiguës de la semaine courante (t), même département (copie de `ira_incidence_regional`) | cas pour 100 000 habitants | entier | 0 à 3 000 | 15,00 à 503,00 |
| `ira_lag1` | Retard 1 : incidence des infections respiratoires aiguës de la semaine t - 1, même département | cas pour 100 000 habitants | entier | 0 à 3 000 | 15,00 à 503,00 |
| `pollen_lag0` | Retard 0 : pollen total de la semaine courante (t), même département (copie de `pollen_total`) | grains/m³ | réel, manquant possible | 0 à 1 000 | 0,00 à 198,77 |
| `pollen_lag1` | Retard 1 : pollen total de la semaine t - 1, même département | grains/m³ | réel, manquant possible | 0 à 1 000 | 0,00 à 198,77 |
| `taux_asthme_lag1` | Retard 1 : taux de passages pour asthme de la semaine t - 1, même département | pour 100 000 passages | réel | 0 à 10 000 | 202,71 à 5 493,64 |
| `taux_asthme_lag2` | Retard 2 : taux de passages pour asthme de la semaine t - 2, même département | pour 100 000 passages | réel | 0 à 10 000 | 202,71 à 5 493,64 |
| `taux_asthme_lag3` | Retard 3 : taux de passages pour asthme de la semaine t - 3, même département | pour 100 000 passages | réel | 0 à 10 000 | 202,71 à 5 493,64 |
| `taux_asthme_lag4` | Retard 4 : taux de passages pour asthme de la semaine t - 4, même département | pour 100 000 passages | réel | 0 à 10 000 | 202,71 à 5 493,64 |
| `week_of_year` | Numéro de la semaine ISO dans l'année | semaine | entier | 1 à 53 | 1,00 à 52,00 |
| `week_of_year_sin` | sin(2π × week_of_year / 52,18), saisonnalité continue | sans unité | réel | -1 à 1 | -1,00 à 1,00 |
| `week_of_year_cos` | cos(2π × week_of_year / 52,18), saisonnalité continue | sans unité | réel | -1 à 1 | -1,00 à 1,00 |
| `pm25_ma2` | Moyenne mobile arrière de PM2.5 sur 2 semaines (t à t - 1), vide si une semaine manque | µg/m³ | réel | 0 à 150 | 3,50 à 24,73 |
| `pm25_ma4` | Moyenne mobile arrière de PM2.5 sur 4 semaines (t à t - 3), vide si une semaine manque | µg/m³ | réel | 0 à 150 | 3,94 à 21,90 |
| `no2_ma2` | Moyenne mobile arrière de NO2 sur 2 semaines (t à t - 1), vide si une semaine manque | µg/m³ | réel | 0 à 200 | 2,40 à 43,23 |
| `no2_ma4` | Moyenne mobile arrière de NO2 sur 4 semaines (t à t - 3), vide si une semaine manque | µg/m³ | réel | 0 à 200 | 3,88 à 37,90 |
| `o3_ma2` | Moyenne mobile arrière de O3 sur 2 semaines (t à t - 1), vide si une semaine manque | µg/m³ | réel | 0 à 180 | 12,05 à 95,08 |
| `o3_ma4` | Moyenne mobile arrière de O3 sur 4 semaines (t à t - 3), vide si une semaine manque | µg/m³ | réel | 0 à 180 | 17,70 à 88,21 |
