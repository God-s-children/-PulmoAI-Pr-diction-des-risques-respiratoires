# Validation croisée spatiale

Produit par `python src/models/validate_spatial.py` le 12/12/2026 (ticket PULMO-046). Ne pas modifier à la main.

Chaque découpage exclut un département d'Île-de-France. Le modèle est un XGBoost réentraîné avec les hyperparamètres de PULMO-038. Les indicatrices de département sont retirées : le département exclu n'a pas de modalité apprise.

## Deux protocoles

**Spatio-temporel** (`spatio_temporel`), protocole principal. L'entraînement utilise les 7 autres départements et les semaines jusqu'à 2024-W52. Le test est le département exclu, à partir de 2025-W01. Aucune semaine de test n'est présente dans l'entraînement.
Ce protocole répond à la question : le modèle sait-il prévoir un département qu'il n'a jamais vu, sur une période future ?

**Purement spatial** (`spatial`), en complément. L'entraînement et le test utilisent toutes les semaines. Ce protocole est optimiste : les 8 départements partagent les mêmes semaines, la même incidence régionale d'infections respiratoires, les mêmes vacances et une météo voisine. Un modèle entraîné sur les voisins a déjà vu la semaine qu'il prédit.
Sur ces données, sa MAE moyenne est inférieure de 13,0 % à celle du protocole spatio-temporel : le chiffre est trop favorable.

## Métriques par département

MAE, RMSE et R² sont calculés sur l'échelle du taux, pour 100 000 passages. La validation temporelle est le modèle de PULMO-039, qui a vu le département pendant l'entraînement, restreint aux mêmes lignes de test que le protocole spatio-temporel.

| Département | n test | MAE temporelle | MAE spatio-temporelle | MAE spatiale | Écart relatif |
|---|---|---|---|---|---|
| 75 | 101 | 180 | 190 | 153 | 5,8 % |
| 77 | 101 | 228 | 213 | 187 | -6,5 % |
| 78 | 101 | 199 | 216 | 196 | 8,5 % |
| 91 | 101 | 239 | 237 | 215 | -0,9 % |
| 92 | 101 | 210 | 213 | 170 | 1,1 % |
| 93 | 101 | 276 | 291 | 227 | 5,6 % |
| 94 | 101 | 263 | 257 | 205 | -2,2 % |
| 95 | 101 | 239 | 226 | 249 | -5,4 % |

Le département 93 a la MAE spatio-temporelle la plus élevée (291).
Départements dont la MAE spatio-temporelle dépasse la moyenne des huit : 91, 93, 94.
Le protocole spatial compte davantage de lignes, puisqu'il évalue toutes les semaines. Effectifs : 2440 contre 808 pour le protocole spatio-temporel.

## Moyennes et écarts types

Chaque département pèse autant. L'écart type est celui de l'échantillon (diviseur 7).

| Protocole | MAE moyenne | MAE écart type | RMSE moyenne | RMSE écart type | R² moyenne | R² écart type |
|---|---|---|---|---|---|---|
| spatio_temporel | 230 | 31 | 330 | 64 | 0,614 | 0,066 |
| spatial | 200 | 31 | 280 | 58 | 0,762 | 0,065 |

L'écart type de la MAE spatio-temporelle vaut 31, soit 13,6 % de la moyenne. Cet écart mesure l'hétérogénéité spatiale : les départements ne sont pas également difficiles.

## Comparaison des trois validations

La MAE temporelle poolée sur l'ensemble du jeu de test vaut 229 (PULMO-039). Le tableau ci-dessous utilise la moyenne des MAE départementales, pour que les trois lignes soient comparables.

| validation_type | MAE | RMSE | R2 |
|---|---|---|---|
| temporelle | 229,3 | 328,6 | 0,621 |
| spatio_temporelle | 230,4 | 330,2 | 0,614 |
| spatiale | 200,4 | 279,8 | 0,762 |

L'hypothèse de travail était une erreur spatio-temporelle supérieure de 10 à 30 % à la validation temporelle. Le résultat ci-dessous est celui qui a été mesuré.
La hausse est de 0,5 %, en dessous de la fourchette de 10 à 30 % qui servait d'hypothèse de travail.
L'écart (0,5 %) reste faible devant l'écart type entre départements (31). Le niveau local est déjà porté par les retards du taux et par les expositions : retirer l'indicatrice de département ne change presque pas l'erreur.

## Recommandations

Le chiffre à retenir pour un département non vu est la MAE spatio-temporelle, pas celle du protocole spatial.
Avant un déploiement dans un nouveau département, un recalibrage local sur les premières semaines observées reste la précaution utile pour les territoires dont l'erreur dépasse la moyenne.
Les départements listés plus haut, dont la MAE dépasse la moyenne, sont les premiers candidats à ce recalibrage.
L'explication des écarts entre départements est hors de ce ticket (PULMO-047).

Tableau produit par `src/models/validate_spatial.py`.
