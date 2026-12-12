# Analyses de sensibilité des modèles DLNM

Document produit par `Rscript src/models/dlnm_sensitivity.R` (ticket PULMO-031). Ne pas modifier à la main.

## Méthode

Modèle principal : exposition linéaire, retard maximal 4 semaines, polynôme de retard de degré 1, spline du temps à 3 degrés de liberté par an, sans indicateur Covid, pollen selon la règle des 10 % de valeurs manquantes (PULMO-027 et PULMO-029).
Chaque variante change un seul choix. L'effet comparé est l'effet cumulé sur 0 à 4 semaines pour
+10 µg/m³ sur l'échelle logarithmique ; pour la forme de l'exposition (`p75_df*`), c'est le multiplicateur
des modèles splines au 75e centile régional par rapport au niveau de référence de PULMO-028.

Les variantes `arglag1` (degré de retard 1) et `p75_df2` coïncident avec le modèle principal (valeurs retenues en PULMO-026) : leur écart est nul par construction ; l'autre valeur sert de comparaison.

## Robustesse par variante

Une variante est jugée robuste quand l'écart relatif absolu moyen est inférieur à 20 %.

| Variante | Modèles | Écart moyen | Écart médian | Part sous 20 % | Lecture |
|---|---|---|---|---|---|
| sans_covid | 24 | 17,1 % | 13,9 % | 75 % | robuste |
| avec_covid | 24 | 6,8 % | 6,7 % | 100 % | robuste |
| time2 | 24 | 8,8 % | 6,6 % | 83 % | robuste |
| time4 | 24 | 17,2 % | 14,1 % | 67 % | robuste |
| time5 | 24 | 22,7 % | 17,8 % | 54 % | non robuste |
| time6 | 24 | 89,9 % | 77,1 % | 8 % | non robuste |
| lag2 | 24 | 15,3 % | 12,9 % | 71 % | robuste |
| lag3 | 24 | 14,1 % | 12,6 % | 67 % | robuste |
| arglag1 | 24 | 0,0 % | 0,0 % | 100 % | robuste |
| arglag2 | 24 | 4,6 % | 3,8 % | 100 % | robuste |
| pollen | 24 | 54,1 % | 52,2 % | 33 % | non robuste |
| multipolluant | 24 | 55,8 % | 40,8 % | 29 % | non robuste |
| ar1 | 24 | 2,9 % | 2,1 % | 100 % | robuste |
| p75_df2 | 24 | 0,0 % | 0,0 % | 100 % | robuste |
| p75_df3 | 24 | 16,2 % | 13,6 % | 79 % | robuste |
| p75_df4 | 24 | 31,6 % | 19,5 % | 50 % | non robuste |

Un écart relatif est instable quand l'effet principal est proche de zéro : une petite variation absolue
donne alors un grand écart relatif. Dans ce cas, il faut comparer aussi les intervalles de confiance
(colonnes `se_*` du fichier `models/dlnm_sensitivity.csv`) : deux intervalles qui se recouvrent largement
indiquent des estimations compatibles malgré un écart relatif élevé.

![Comparaison du modèle principal et des variantes](figures/sensibilite_dispersion.png)

## Confusion saisonnière

Les modèles principaux donnent des effets très forts pour PM2.5 et NO2 et un effet protecteur de l'ozone
(PULMO-029 et PULMO-030), ce qui évoque une confusion par la saison. Trois tests la mesurent :

- **PM2.5** : multiplicateur médian 1,298 avec 2 degrés de liberté par an, 1,322 avec le choix principal (3), 0,926 avec 6 ; 1,059 dans le modèle multipolluant ; 1,310 avec le terme autorégressif.
- **NO2** : multiplicateur médian 1,359 avec 2 degrés de liberté par an, 1,348 avec le choix principal (3), 1,052 avec 6 ; 1,258 dans le modèle multipolluant ; 1,343 avec le terme autorégressif.
- **O3** : multiplicateur médian 0,907 avec 2 degrés de liberté par an, 0,897 avec le choix principal (3), 0,942 avec 6 ; 0,926 dans le modèle multipolluant ; 0,896 avec le terme autorégressif.

Autocorrélation des résidus : valeur p médiane de Ljung et Box 0,000 sans terme autorégressif, 0,005 avec.

Lecture : si les multiplicateurs se rapprochent de 1 quand la spline du temps s'assouplit, une part de l'effet des modèles principaux venait de la saison et non du polluant. Une spline très souple peut aussi absorber une partie de l'effet réel : aucune valeur n'est vraie par construction, c'est la stabilité qui compte.

![Sensibilité à la spline du temps](figures/sensibilite_spline_temps.png)

## Variantes sans objet

- Variante pollen : 0 combinaison(s) sur 24 sans estimation (moins de 100 semaines avec pollen).

