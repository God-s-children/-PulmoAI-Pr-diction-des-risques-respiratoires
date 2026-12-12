# Méta-analyse des effets DLNM sur les 8 départements

Document produit par `Rscript src/models/dlnm_metaanalysis.R` (ticket PULMO-030). Ne pas modifier à la main.

## Méthode

Pour chaque polluant, les effets cumulés sur 0 à 4 semaines pour +10 µg/m³ des modèles à exposition
linéaire (PULMO-029, `cumul_log` et `cumul_se`) sont combinés par une méta-analyse à effets aléatoires
(`metafor::rma`, méthode REML, correction de Knapp et Hartung `test = "knha"`, recommandée avec
seulement 8 départements), comparée au modèle à effet fixe pondéré par l'inverse de la variance.
Les multiplicateurs sont des multiplicateurs de taux et non des risques relatifs stricts
(voir `docs/dlnm_rr_interpretation.md`).

## Résultats

| Polluant | Multiplicateur combiné (aléatoire) | IC 95 % | Effet fixe | IC 95 % | Q (ddl) | p de Q | I² | Hétérogénéité | tau² |
|---|---|---|---|---|---|---|---|---|---|
| PM2.5 | 1,294 | 1,231 à 1,360 | 1,294 | 1,210 à 1,382 | 2,71 (7) | 0,911 | 0,0 % | faible |    0 |
| NO2 | 1,340 | 1,250 à 1,438 | 1,340 | 1,269 à 1,416 | 7,72 (7) | 0,358 | 9,3 % | faible | 1.38e-06 |
| O3 | 0,902 | 0,887 à 0,917 | 0,902 | 0,879 à 0,925 | 2,00 (7) | 0,960 | 0,0 % | faible |    0 |

## Hétérogénéité

- **PM2.5** : Q = 2,71 pour 7 degrés de liberté (p = 0,911), pas d'hétérogénéité significative ; I² = 0,0 %, hétérogénéité faible.
- **NO2** : Q = 7,72 pour 7 degrés de liberté (p = 0,358), pas d'hétérogénéité significative ; I² = 9,3 %, hétérogénéité faible.
- **O3** : Q = 2,00 pour 7 degrés de liberté (p = 0,960), pas d'hétérogénéité significative ; I² = 0,0 %, hétérogénéité faible.

Lecture du test de Cochran : une valeur p inférieure à 0,05 signifie une hétérogénéité significative entre
départements. Avec 8 départements, ce test a peu de puissance : une valeur p supérieure à 0,05 ne prouve pas
que les effets sont homogènes.

Lecture de I², calculé comme (Q moins les degrés de liberté) divisé par Q, multiplié par 100 et borné à 0 :
hétérogénéité faible en dessous de 25 %, modérée de 25 à 50 %, substantielle au-dessus de 50 %.

## Courbes régionales

Chaque modèle spline de PULMO-027 est réduit à sa courbe cumulée (`dlnm::crossreduce`) au niveau de
référence de PULMO-028, puis les coefficients des 8 départements sont combinés par `mixmeta::mixmeta`
(REML). La courbe régionale est prédite avec des nœuds placés aux centiles moyens des nœuds
départementaux, appliqués à la distribution régionale.

- PM2.5 : méta-analyse multivariée convergée.
- NO2 : méta-analyse multivariée convergée.
- O3 : méta-analyse multivariée convergée.

![Diagramme en forêt PM2.5](figures/dlnm_forest_pm25.png)

![Courbe régionale PM2.5](figures/dlnm_meta_curve_pm25.png)

![Diagramme en forêt NO2](figures/dlnm_forest_no2.png)

![Courbe régionale NO2](figures/dlnm_meta_curve_no2.png)

![Diagramme en forêt O3](figures/dlnm_forest_o3.png)

![Courbe régionale O3](figures/dlnm_meta_curve_o3.png)

## Limites

- **Non-indépendance partielle des 8 estimations** : les départements partagent des variables régionales
  (incidence des infections respiratoires, vacances scolaires de la zone C, météo voisine) et des masses
  d'air communes. La méta-analyse les traite comme indépendantes, ce qui rend l'intervalle de l'effet
  combiné probablement trop étroit.
- **Peu de départements** : avec 8 estimations, tau² et I² sont estimés de façon imprécise ; la
  correction de Knapp et Hartung en tient compte pour l'effet combiné, pas pour l'hétérogénéité.
- **Héritage des modèles départementaux** : l'autocorrélation des résidus et la confusion saisonnière
  probable des modèles de PULMO-027 (effets très forts pour PM2.5 et NO2, effet protecteur de l'ozone)
  se retrouvent dans l'effet combiné ; leur ampleur est mesurée par les analyses de sensibilité
  (PULMO-031).
- **Différences entre départements** : l'hypothèse d'un écart entre Paris et la petite couronne d'une part,
  la grande couronne d'autre part, n'est pas testée ici ; ce ticket mesure l'hétérogénéité sans l'expliquer.

