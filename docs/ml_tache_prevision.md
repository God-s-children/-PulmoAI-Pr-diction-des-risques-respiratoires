# Tâche de prévision des modèles d'apprentissage automatique

Document du ticket PULMO-037. Il fixe ce que prédisent les modèles du volet prédictif (XGBoost et ses successeurs) et avec quelles informations, pour que leurs résultats soient comparables entre eux et avec les modèles de référence (PULMO-036).

## Cible

- **Variable prédite** : `taux_asthme` de la semaine ISO *t* d'un département. C'est le taux de passages aux urgences pour asthme, tous âges, pour 100 000 passages toutes causes (Odissé, OSCOUR®).
- **Échelle d'entraînement** : `y = log(taux_asthme + 1)`, pour réduire l'asymétrie du taux comme dans le DLNM.
- **Échelle d'évaluation** : la prédiction est ramenée au taux par `exp(y) - 1`. MAE, RMSE, R² et MAPE sont calculés sur cette échelle, comme pour les modèles de référence.
- **Unité** : une ligne par département et par semaine, pour les 8 départements d'Île-de-France.

## Horizon

Une semaine. La prévision de la semaine *t* est faite avec ce qui est connu à la fin de la semaine *t* - 1, plus les expositions de la semaine *t* (voir l'hypothèse ci-dessous). Le modèle ne prévoit pas plusieurs semaines d'avance : pour la semaine *t* + 1, il faudrait d'abord connaître le taux de la semaine *t*.

## Informations disponibles au moment de la prévision

| Famille | Variables | Semaines utilisées | Disponibilité réelle |
|---|---|---|---|
| Taux passés | `taux_asthme_lag1` à `taux_asthme_lag4` | *t* - 1 à *t* - 4 | Publiées par Odissé avec environ une semaine de décalage |
| Pollution | `pm25_lag0` à `pm25_lag4`, idem `no2`, `o3` ; moyennes mobiles `*_ma2`, `*_ma4` | *t* à *t* - 4 | Analyses et prévisions CAMS publiées chaque jour |
| Météo | `temperature_lag0` à `_lag4`, `humidity_lag0` à `_lag4` | *t* à *t* - 4 | Prévisions météorologiques ; ERA5 a quelques jours de décalage |
| Infections respiratoires | `ira_lag0`, `ira_lag1` | *t*, *t* - 1 | Réseau Sentinelles, publication hebdomadaire |
| Pollen | `pollen_lag0`, `pollen_lag1` | *t*, *t* - 1 | Prévisions CAMS (manquant avant 2023-W50, laissé manquant) |
| Calendrier | `week_of_year_sin`, `week_of_year_cos`, `vacances`, `ferie`, `periode_covid` | *t* | Connus à l'avance |
| Département | indicatrices `dep_75` à `dep_95` | sans objet | Fixe |

Tous les retards sont calculés sur les semaines ISO réelles de chaque département, jamais sur la ligne précédente du fichier (PULMO-017). Aucune variable ne dépend d'une semaine postérieure à *t*, et le taux de la semaine *t* n'est jamais une entrée. Un test de `tests/test_xgboost_baseline.py` le vérifie.

## Hypothèse sur les expositions de la semaine *t*

Les variables de retard 0 (`*_lag0`, `ira_lag0`, `pollen_lag0`) décrivent la semaine même que l'on prévoit. Dans l'évaluation, ce sont les valeurs observées. En production, on peut utiliser :
- soit les mesures de la semaine écoulée, si la prévision est faite à la fin de la semaine *t*, pour estimer le taux qui sera publié plus tard ;
- soit les prévisions de qualité de l'air et de météo, pour une vraie prévision faite au début de la semaine *t*.

Dans le second cas, l'erreur de prévision des expositions s'ajoute à celle du modèle. Les performances mesurées sur le jeu de test sont donc un plafond pour une vraie prévision.

## Découpage

Le modèle est entraîné de 2021-W05 à 2024-W52 et évalué de 2025-W01 à 2026-W49 (PULMO-035), sans mélange chronologique. Le taux moyen est plus bas sur la période de test (PULMO-035), ce qui pénalise les modèles incapables d'extrapoler une tendance.

## Règle de décision

XGBoost n'est retenu que si sa MAE sur le jeu de test est inférieure d'au moins 10 % à la meilleure MAE des modèles de référence. Les références sont la prévision naïve sur 4 semaines et le GLM quasi-Poisson, évalués sur les mêmes lignes. Le résultat (SUCCESS ou FAILURE) est écrit dans `logs/xgboost_vs_baselines.md`.
