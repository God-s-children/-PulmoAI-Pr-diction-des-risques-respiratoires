# Rapport de qualité des données d'asthme aux urgences (OSCOUR®)

Rapport généré par `src/processing/clean_oscour.py` (ticket PULMO-008). Ne pas modifier à la main : relancer le script.

## Données analysées

| Élément | Valeur |
|---|---|
| Fichier source | `data/raw/oscour/oscour_brut.csv` |
| Empreinte MD5 de la source | `a3fd041a72749c79ac4f35ed365ac7c0` |
| Lignes de la source | 2472 |
| Indicateur | `taux_passages_asthme_sau`, taux pour 100 000 passages aux urgences avec au moins un diagnostic renseigné |
| Classe d'âge | Tous âges |
| Semaines attendues | 309 (2021-W01 à 2026-W49) |
| Départements | 8 |
| Lignes du fichier propre | 2472 |

## Couverture par département

La couverture est la part des semaines attendues pour lesquelles un taux observé (ni imputé, ni masqué) est disponible. Seuil d'exclusion : 80 %.

| Département | Semaines attendues | Semaines présentes | Semaines manquantes | Trous de plus de 2 semaines | Couverture |
|---|---|---|---|---|---|
| 75 | 309 | 309 | 0 | 0 | 100,00 % |
| 77 | 309 | 309 | 0 | 0 | 100,00 % |
| 78 | 309 | 309 | 0 | 0 | 100,00 % |
| 91 | 309 | 309 | 0 | 0 | 100,00 % |
| 92 | 309 | 309 | 0 | 0 | 100,00 % |
| 93 | 309 | 309 | 0 | 0 | 100,00 % |
| 94 | 309 | 309 | 0 | 0 | 100,00 % |
| 95 | 309 | 309 | 0 | 0 | 100,00 % |

### Trous de plus de 2 semaines consécutives

Aucun trou de plus de 2 semaines consécutives.

## Valeurs manquantes

Une valeur manquante est une semaine attendue sans ligne dans la source. Les semaines manquantes ne sont pas créées dans le fichier propre ; elles sont listées ici.

| Département | Semaines manquantes | Part | Liste (20 premières) |
|---|---|---|---|
| 75 | 0 | 0,00 % | aucune |
| 77 | 0 | 0,00 % | aucune |
| 78 | 0 | 0,00 % | aucune |
| 91 | 0 | 0,00 % | aucune |
| 92 | 0 | 0,00 % | aucune |
| 93 | 0 | 0,00 % | aucune |
| 94 | 0 | 0,00 % | aucune |
| 95 | 0 | 0,00 % | aucune |

## Valeurs aberrantes

Score Z calculé par département sur les taux observés : (taux − moyenne) / écart type. Les valeurs dont le score dépasse 3 en valeur absolue sont signalées par `is_outlier = True` et **conservées** : ce sont en général de vrais pics épidémiques, que les modèles doivent voir.

Part de valeurs signalées : 13 sur 2472, soit 0,53 % (inférieure au seuil de 1 %).

| Département | Valeurs signalées | Part |
|---|---|---|
| 75 | 0 | 0,00 % |
| 77 | 2 | 0,65 % |
| 78 | 3 | 0,97 % |
| 91 | 3 | 0,97 % |
| 92 | 0 | 0,00 % |
| 93 | 3 | 0,97 % |
| 94 | 1 | 0,32 % |
| 95 | 1 | 0,32 % |

### Détail des valeurs signalées

| Département | Semaine | Taux | Score Z |
|---|---|---|---|
| 77 | 2024-W37 | 3354.3 | 3.74 |
| 77 | 2026-W11 | 3776.6 | 4.51 |
| 78 | 2023-W23 | 2911.4 | 4.08 |
| 78 | 2024-W37 | 2571.3 | 3.30 |
| 78 | 2024-W38 | 2529.9 | 3.21 |
| 91 | 2021-W42 | 3283.4 | 3.03 |
| 91 | 2023-W23 | 4964.9 | 5.79 |
| 91 | 2024-W37 | 3585.6 | 3.53 |
| 93 | 2023-W23 | 4518.1 | 4.46 |
| 93 | 2024-W37 | 3891.5 | 3.45 |
| 93 | 2026-W11 | 3892.9 | 3.45 |
| 94 | 2023-W23 | 3772.2 | 3.15 |
| 95 | 2023-W23 | 5493.6 | 5.40 |

## Valeurs masquées et traitement

Le secret statistique masque en amont les effectifs inférieurs à 11. La description publique du jeu Odissé consultée le 10/12/2026 ne précise pas comment une valeur masquée est codée. Sont donc comptées comme masquées toutes les lignes dont le taux est absent, nul, égal à une valeur sentinelle (−1, −9, −99, −999, 9 999, 99 999) ou supérieur à 100 000 pour 100 000.

| Département | Valeurs masquées | Part des semaines attendues | Traitement appliqué |
|---|---|---|---|
| 75 | 0 | 0,00 % | aucun |
| 77 | 0 | 0,00 % | aucun |
| 78 | 0 | 0,00 % | aucun |
| 91 | 0 | 0,00 % | aucun |
| 92 | 0 | 0,00 % | aucun |
| 93 | 0 | 0,00 % | aucun |
| 94 | 0 | 0,00 % | aucun |
| 95 | 0 | 0,00 % | aucun |

### Traitement valeurs masquées

Règle appliquée département par département, selon la part de valeurs masquées :

- moins de 2 % : imputation par la médiane du département (`is_imputed = True`) ;
- de 2 à 5 % : exclusion des lignes concernées ;
- plus de 5 % : conservation des lignes, taux vidé et `is_masked = True`.

Décision : aucune valeur masquée n'est observée en Île-de-France pour la classe « Tous âges ». La règle ne modifie donc aucune ligne ; elle reste active pour les mises à jour futures et pour les autres classes d'âge.

## Départements exclus

Un département est exclu si sa couverture est inférieure à 80 %.

Aucun département exclu. Couverture la plus basse observée : 100,00 %.

## Colonnes du fichier propre

| Colonne | Contenu |
|---|---|
| semaine | Semaine ISO AAAA-Www |
| date_complet | Lundi de la semaine, AAAA-MM-JJ |
| departement | Code du département sur 2 caractères |
| sursaud_cl_age_gene | Classe d'âge (Tous âges) |
| taux_passages_asthme_sau | Taux pour 100 000 passages, après traitement des valeurs masquées |
| z_score | Score Z du taux dans son département, arrondi à 4 décimales |
| is_outlier | Vrai si le score Z dépasse 3 en valeur absolue |
| is_masked | Vrai si la valeur était masquée et a été conservée vide |
| is_imputed | Vrai si la valeur masquée a été remplacée par la médiane |
