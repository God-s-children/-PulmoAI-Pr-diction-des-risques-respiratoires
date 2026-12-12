# Lire un multiplicateur de taux

Document produit par `Rscript src/models/dlnm_rr.R` (ticket PULMO-029). Ne pas modifier à la main.

## Ce que mesure le chiffre

Les modèles de ce ticket reprennent ceux de PULMO-027, avec une seule différence : l'effet du polluant
est supposé linéaire (`argvar = list(fun = "lin")`). L'effet d'une hausse de 10 µg/m³ est alors le
même quel que soit le niveau de départ, ce qui permet de le résumer par un seul chiffre par département,
comparable à la littérature. Il est calculé par `crosspred(cb, model, at = 10, cen = 0)`.

Le modèle est gaussien sur le logarithme du taux, `log(taux_asthme + 1)`. L'exponentielle d'un effet est
donc un **multiplicateur de taux** et non un risque relatif strict, qui supposerait un modèle de Poisson
sur des comptages. Le `+ 1` est négligeable quand le taux est grand devant 1.

**Exemple** : un multiplicateur de 1,05 signifie que le taux de passages aux urgences pour asthme est
multiplié par 1,05, soit une hausse de 5 %, quand le polluant augmente de 10 µg/m³. Un multiplicateur
de 0,97 signifie une baisse de 3 %. Un intervalle de confiance qui contient 1 signifie que l'effet n'est
pas distinguable de zéro au seuil de 5 %.

- **Par retard** (`lag0_rr` à `lag4_rr`) : effet d'une hausse survenue 0, 1, 2, 3 ou 4 semaines plus tôt.
- **Cumulé** (`cumul_rr`) : effet d'une hausse maintenue pendant les semaines 0 à 4 ; c'est le produit
  des multiplicateurs par retard. `cumul_log` et `cumul_se` donnent le même effet sur l'échelle
  logarithmique, avec son erreur standard, pour la méta-analyse (`exp(cumul_log) = cumul_rr`).

## Ce que le chiffre ne dit pas

Ce chiffre résume une relation **supposée linéaire**. La forme réelle de la relation, estimée avec une
spline, est donnée par les courbes d'exposition-réponse du ticket PULMO-028
(`docs/figures/dlnm_overall_*.png`). Quand l'AIC du modèle linéaire dépasse de plus de 10 points celui
du modèle spline, la relation est nettement non linéaire et le multiplicateur est un résumé grossier :
2 modèle(s) sur 24 sont dans ce cas.

## Limites

- **Dénominateur** : le taux rapporte les passages pour asthme à l'activité des urgences (passages toutes
  causes), pas à la population. Un multiplicateur de taux n'est donc pas un risque individuel.
- **Autocorrélation des résidus** : elle reste forte dans les modèles de PULMO-027 ; les erreurs
  standard, et donc les intervalles de confiance, sont probablement trop étroits.
- **Confusion saisonnière** : la pollution, la température et les épidémies virales suivent la même
  saison ; une spline du temps à faible nombre de degrés de liberté peut laisser une part de cette
  saisonnalité attribuée au polluant (sensibilité en PULMO-031).
- **Taille de la hausse** : 10 µg/m³ représente plusieurs écarts types des moyennes hebdomadaires
  (tableaux ci-dessous) ; c'est l'unité de la littérature, pas une variation habituelle d'une semaine à l'autre.
- **Étude écologique** : les expositions sont des moyennes départementales hebdomadaires ; elles ne
  mesurent pas l'exposition des personnes.
- **Modèles monopolluants** : chaque polluant est estimé séparément ; leurs effets ne s'additionnent pas.

## Multiplicateurs cumulés par département

### PM2.5

Écart type des moyennes hebdomadaires sur la région : 4,7 µg/m³, soit 2,1 écart(s) type(s) pour 10 µg/m³.

| Département | Multiplicateur cumulé 0 à 4 semaines | IC 95 % | AIC linéaire | AIC spline | Écart |
|---|---|---|---|---|---|
| 75 | 1,366 | 1,171 à 1,594 | -29,0 | -30,8 | 1,8 |
| 77 | 1,278 | 1,016 à 1,609 | 116,9 | 117,4 | -0,5 |
| 78 | 1,316 | 1,067 à 1,624 | 129,8 | 128,1 | 1,6 |
| 91 | 1,328 | 1,074 à 1,642 | 131,6 | 134,9 | -3,3 |
| 92 | 1,206 | 1,017 à 1,431 | 37,6 | 38,4 | -0,8 |
| 93 | 1,338 | 1,120 à 1,599 | 16,6 | 17,8 | -1,2 |
| 94 | 1,343 | 1,115 à 1,619 | 50,9 | 54,5 | -3,6 |
| 95 | 1,159 | 0,952 à 1,412 | 88,7 | 88,9 | -0,1 |

### NO2

Écart type des moyennes hebdomadaires sur la région : 7,9 µg/m³, soit 1,3 écart(s) type(s) pour 10 µg/m³.

| Département | Multiplicateur cumulé 0 à 4 semaines | IC 95 % | AIC linéaire | AIC spline | Écart |
|---|---|---|---|---|---|
| 75 | 1,329 | 1,200 à 1,473 | -45,0 | -45,3 | 0,4 |
| 77 | 1,892 | 1,259 à 2,842 | 105,6 | 108,7 | -3,2 |
| 78 | 1,282 | 1,005 à 1,635 | 130,8 | 130,7 | 0,1 |
| 91 | 1,662 | 1,306 à 2,115 | 120,1 | 123,3 | -3,1 |
| 92 | 1,240 | 1,101 à 1,396 | 25,4 | 27,4 | -2,0 |
| 93 | 1,359 | 1,177 à 1,568 | 3,0 | 6,7 | -3,7 |
| 94 | 1,363 | 1,173 à 1,584 | 41,8 | 45,3 | -3,4 |
| 95 | 1,337 | 1,110 à 1,610 | 74,5 | 73,8 | 0,7 |

### O3

Écart type des moyennes hebdomadaires sur la région : 16,6 µg/m³, soit 0,6 écart(s) type(s) pour 10 µg/m³.

| Département | Multiplicateur cumulé 0 à 4 semaines | IC 95 % | AIC linéaire | AIC spline | Écart |
|---|---|---|---|---|---|
| 75 | 0,908 | 0,854 à 0,966 | -28,2 | -42,6 | 14,4 (nettement non linéaire) |
| 77 | 0,887 | 0,815 à 0,965 | 103,6 | 102,6 | 1,0 |
| 78 | 0,877 | 0,810 à 0,950 | 121,1 | 119,1 | 2,0 |
| 91 | 0,883 | 0,814 à 0,958 | 125,3 | 121,1 | 4,2 |
| 92 | 0,930 | 0,868 à 0,995 | 31,0 | 26,8 | 4,1 |
| 93 | 0,917 | 0,856 à 0,983 | 20,5 | 7,5 | 12,9 (nettement non linéaire) |
| 94 | 0,893 | 0,832 à 0,958 | 44,5 | 39,4 | 5,1 |
| 95 | 0,901 | 0,835 à 0,972 | 75,7 | 77,0 | -1,3 |

