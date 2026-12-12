# Évaluation des intervalles de prédiction

Produit par `python src/models/evaluate_uncertainty.py` le 12/12/2026 (ticket PULMO-045). Ne pas modifier à la main.

Ce rapport compare les deux intervalles à 90 % déjà calculés sur le jeu de test, de 2025-W01 à 2026-W49, soit 808 semaines-départements.
La régression par quantiles vient de PULMO-043 (bornes aux quantiles 5 % et 95 %).
La prédiction conforme vient de PULMO-044 (MAPIE, niveau de confiance 0,90).
Aucun modèle n'est réentraîné ici.

Un intervalle utile contient environ 90 % des taux observés et reste étroit.
La couverture est la part des observations situées entre la borne basse et la borne haute.
La largeur moyenne est la moyenne de la différence entre ces deux bornes, sur l'échelle du taux.
La largeur relative est la moyenne de cette différence divisée par le taux observé de la même ligne.

## Couverture et largeur sur l'ensemble du jeu de test

| Méthode | Couverture | Largeur moyenne | Largeur relative |
|---|---|---|---|
| Régression par quantiles | 87,0 % | 1 010 | 87,0 % |
| Prédiction conforme | 87,1 % | 921 | 68,7 % |

L'écart de couverture est de 0,12 points de pourcentage.
L'écart de largeur vaut la valeur absolue de la différence des largeurs moyennes, divisée par la plus petite des deux : 9,62 %.
Ces écarts sont calculés sans arrondi. L'affichage ci-dessus est arrondi, la règle de choix utilise les valeurs exactes.

La largeur relative rapporte l'intervalle au taux observé. Elle décrit la précision ressentie, mais la règle des 10 % compare les deux largeurs moyennes entre elles.

## Couverture par département

Un département est en sous-couverture si sa couverture est strictement inférieure à 85 %, et en sur-couverture si elle est strictement supérieure à 95 %.
85 % et 95 % exactement ne sont pas signalés.

| Département | n | Couverture quantiles | Couverture conforme | Alerte quantiles | Alerte conforme |
|---|---|---|---|---|---|
| 75 | 101 | 93,1 % | 93,1 % | aucune | aucune |
| 77 | 101 | 86,1 % | 88,1 % | aucune | aucune |
| 78 | 101 | 85,1 % | 83,2 % | aucune | sous-couverture |
| 91 | 101 | 86,1 % | 82,2 % | aucune | sous-couverture |
| 92 | 101 | 88,1 % | 88,1 % | aucune | aucune |
| 93 | 101 | 85,1 % | 89,1 % | aucune | aucune |
| 94 | 101 | 84,2 % | 88,1 % | sous-couverture | aucune |
| 95 | 101 | 88,1 % | 85,1 % | aucune | aucune |

Régression par quantiles : sous-couverture, moins de 85 %, pour 94 ; sur-couverture, plus de 95 %, pour aucun département.
Prédiction conforme : sous-couverture, moins de 85 %, pour 78, 91 ; sur-couverture, plus de 95 %, pour aucun département.

## Calibration par déciles

Les lignes du jeu de test sont réparties en 10 déciles d'effectifs égaux, selon la prédiction ponctuelle de chaque méthode.
Le décile 1 rassemble les taux prédits les plus faibles, le décile 10 les plus élevés.
Les égalités de prédiction sont départagées par l'ordre des lignes, pour garder 10 groupes.
Si l'intervalle est bien calibré, chaque décile a une couverture proche de 90 %.
Le graphique place cette référence à 0,90.

![Calibration des intervalles](figures/uncertainty_calibration.png)

| Méthode | Décile | n | Couverture | Prédiction moyenne |
|---|---|---|---|---|
| régression par quantiles | 1 | 81 | 81,5 % | 681 |
| régression par quantiles | 2 | 81 | 92,6 % | 943 |
| régression par quantiles | 3 | 81 | 90,1 % | 1 123 |
| régression par quantiles | 4 | 80 | 92,5 % | 1 246 |
| régression par quantiles | 5 | 81 | 95,1 % | 1 333 |
| régression par quantiles | 6 | 81 | 87,7 % | 1 417 |
| régression par quantiles | 7 | 80 | 81,2 % | 1 503 |
| régression par quantiles | 8 | 81 | 86,4 % | 1 608 |
| régression par quantiles | 9 | 81 | 82,7 % | 1 799 |
| régression par quantiles | 10 | 81 | 80,2 % | 2 185 |
| prédiction conforme | 1 | 81 | 86,4 % | 591 |
| prédiction conforme | 2 | 81 | 92,6 % | 854 |
| prédiction conforme | 3 | 81 | 82,7 % | 1 060 |
| prédiction conforme | 4 | 80 | 85,0 % | 1 203 |
| prédiction conforme | 5 | 81 | 86,4 % | 1 294 |
| prédiction conforme | 6 | 81 | 87,7 % | 1 410 |
| prédiction conforme | 7 | 80 | 86,2 % | 1 532 |
| prédiction conforme | 8 | 81 | 86,4 % | 1 645 |
| prédiction conforme | 9 | 81 | 88,9 % | 1 844 |
| prédiction conforme | 10 | 81 | 88,9 % | 2 256 |

Pour la régression par quantiles, la couverture par décile va de 80,2 % à 95,1 %.
Déciles hors de la plage 85 % à 95 % : 1, 5, 7, 9, 10.
Le décile le plus éloigné de 90 % est le décile 10 (80,2 %, prédiction moyenne 2 185).
Pour la prédiction conforme, la couverture par décile va de 82,7 % à 92,6 %.
Déciles hors de la plage 85 % à 95 % : 3.
Le décile le plus éloigné de 90 % est le décile 3 (82,7 %, prédiction moyenne 1 060).

## Règle de choix et recommandation

| Critère | Seuil | Écart observé | Sous le seuil |
|---|---|---|---|
| Couverture | 2 points | 0,12 | oui |
| Largeur moyenne | 10 % | 9,62 % | oui |

Si les deux écarts sont sous leur seuil, la régression par quantiles est retenue, parce qu'elle est plus simple : trois modèles XGBoost déjà entraînés, sans jeu de calibration.
Sinon, la méthode qui a la meilleure couverture est retenue.
Si les deux couvertures sont égales, la régression par quantiles est retenue.

**Recommandation pour le MVP : régression par quantiles (quantile_regression retenu).**

Règle appliquée : écarts sous les seuils.
quantile_regression retenu : écart de couverture inférieur à 2 points et écart de largeur inférieur à 10 %

## Limites

La couverture calculée dans ce rapport est une couverture marginale, sur tout le jeu de test.
La couverture conditionnelle, à département fixé ou à niveau de prédiction fixé, peut s'en écarter : un intervalle correct en moyenne peut manquer les pics.
Pour les prédictions futures, les semaines ne sont pas échangeables. La garantie théorique de la prédiction conforme ne tient donc qu'approximativement.
L'évaluation utilise les expositions observées de la semaine prévue. En production, ces expositions seront elles-mêmes des prévisions, et l'erreur sera plus grande.
Les intervalles décrivent l'erreur du modèle de prévision. Ils ne mesurent pas un effet causal des polluants.
La validation qui retire un département à la fois est hors de ce ticket (PULMO-046).

Graphique produit par `src/models/evaluate_uncertainty.py`.
