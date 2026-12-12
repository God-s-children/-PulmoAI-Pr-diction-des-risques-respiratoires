# Évaluation finale du modèle XGBoost optimisé

Produit par `python src/models/evaluate_xgboost.py` le 12/12/2026 (ticket PULMO-039). Ne pas modifier à la main.

Modèle : `models/xgboost_optimized_v1.pkl` (PULMO-038), paramètres `{'colsample_bytree': 1.0, 'learning_rate': 0.05, 'max_depth': 4, 'n_estimators': 100, 'subsample': 0.7}`. Jeu de test : 808 semaines-départements, 2025-W01 à 2026-W49.

## Métriques finales sur le jeu de test

| Métrique | Valeur |
|---|---|
| MAE (pour 100 000 passages) | 229,3 |
| RMSE (pour 100 000 passages) | 334,4 |
| R² | 0,650 |
| MAPE | 16,6 % |

En moyenne, la prévision s'écarte de 229 passages pour asthme pour 100 000 passages du taux observé, pour un taux moyen de 1 402 sur le test. La RMSE (334) est plus grande que la MAE : quelques semaines, en général des pics épidémiques, sont mal prévues et pèsent davantage.

## Sur-apprentissage

| Jeu | RMSE (pour 100 000 passages) |
|---|---|
| Entraînement (2021-W05 à 2024-W52) | 215,8 |
| Validation croisée, moyenne des 5 plis | 388,3 |
| Pli 1 | 394,3 |
| Pli 2 | 277,3 |
| Pli 3 | 505,0 |
| Pli 4 | 335,7 |
| Pli 5 | 429,0 |
| Test (2025-W01 à 2026-W49) | 334,4 |

- Rapport test / validation croisée : **0,86** (seuil 1,2) : **SUCCESS**.
- Rapport test / entraînement : 1,55, à titre indicatif : des arbres de décision ajustent l'entraînement de près, ce rapport est naturellement élevé.

## Diagnostic des résidus

Résidu = taux observé - taux prédit, sur l'échelle du taux.

- **Normalité (test de Shapiro et Wilk)** : valeur p = 7.62e-22 ; les résidus ne suivent pas une loi normale. La forme de la distribution est visible sur l'histogramme et le graphique quantile contre quantile.
- **Hétéroscédasticité (test de Breusch et Pagan, résidus contre prédictions)** : valeur p = 1.07e-05 ; la variance des erreurs change avec le niveau prédit, les intervalles de prévision doivent en tenir compte.
- **Autocorrélation par département** (retard 1 et test de Ljung et Box sur 10 retards) :

| Département | Autocorrélation au retard 1 | Ljung-Box p |
|---|---|---|
| 75 | 0,18 | 0.707 |
| 77 | 0,20 | 0.671 |
| 78 | -0,02 | 0.697 |
| 91 | 0,20 | 0.464 |
| 92 | 0,14 | 0.685 |
| 93 | 0,30 | 0.183 |
| 94 | 0,24 | 0.447 |
| 95 | -0,00 | 0.938 |

Une autocorrélation positive des résidus signifie que les erreurs d'une semaine se prolongent la semaine suivante : le modèle réagit avec retard aux changements de niveau, typiquement au début et à la fin des épidémies.

## Graphiques

![Observé contre prédit](figures/xgboost_obs_vs_pred.png)

![Histogramme des résidus](figures/xgboost_residuals_histogramme.png)

![Quantiles des résidus](figures/xgboost_residuals_qq.png)

![Résidus contre prédictions](figures/xgboost_residuals_predictions.png)

![Autocorrélation des résidus](figures/xgboost_residuals_acf.png)

Graphiques produits par `src/models/evaluate_xgboost.py`.
