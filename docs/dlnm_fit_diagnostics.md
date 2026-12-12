# Diagnostics des 24 modèles DLNM

Document produit par `Rscript src/models/dlnm_fit.R` (ticket PULMO-027). Ne pas modifier à la main.

- Modèles ajustés : 24 ; convergés : 24 ; paramètres : 34 à 34 ; observations par paramètre : 9,0 à 9,0.
- Pollen dans le modèle : non (règle : part manquante inférieure à 10 %, PULMO-077).
- **Ljung et Box (lag = 10)** : 0 modèles sur 24 (0 %) ont une valeur p supérieure à 0,01 ; objectif : 80 %.
- **Shapiro et Wilk** : 13 modèles sur 24 ont une valeur p supérieure à 0,05.

## Statistiques par modèle

| Département | Polluant | n | Paramètres | AIC | R² ajusté | Ljung-Box p | Shapiro p | Effet cumulé +10 µg/m³ (%) | IC 95 % | Ljung-Box p (AR) | Effet cumulé (AR) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 75 | pm25 | 305 | 34 | -30,8 | 0,65 | 0,000 | 0,414 | 52,18 | 26,21 à 83,50 | 0,007 | 52,49 |
| 75 | no2 | 305 | 34 | -45,3 | 0,67 | 0,000 | 0,385 | 63,10 | 29,27 à 105,79 | 0,008 | 64,63 |
| 75 | o3 | 305 | 34 | -42,6 | 0,66 | 0,000 | 0,752 | 0,02 | -7,30 à 7,91 | 0,011 | -0,25 |
| 77 | pm25 | 305 | 34 | 117,4 | 0,62 | 0,000 | 0,722 | 35,88 | 6,95 à 72,62 | 0,003 | 33,47 |
| 77 | no2 | 305 | 34 | 108,7 | 0,63 | 0,000 | 0,926 | 134,09 | 13,44 à 383,04 | 0,009 | 150,81 |
| 77 | o3 | 305 | 34 | 102,6 | 0,63 | 0,000 | 0,569 | -6,41 | -15,36 à 3,48 | 0,001 | -5,95 |
| 78 | pm25 | 305 | 34 | 128,1 | 0,52 | 0,000 | 0,029 | 45,44 | 15,98 à 82,38 | 0,016 | 45,59 |
| 78 | no2 | 305 | 34 | 130,7 | 0,52 | 0,000 | 0,022 | 0,24 | -31,74 à 47,21 | 0,041 | 6,01 |
| 78 | o3 | 305 | 34 | 119,1 | 0,53 | 0,000 | 0,008 | -8,72 | -16,59 à -0,11 | 0,032 | -8,40 |
| 91 | pm25 | 305 | 34 | 134,9 | 0,57 | 0,000 | 0,185 | 37,11 | 9,23 à 72,10 | 0,002 | 32,90 |
| 91 | no2 | 305 | 34 | 123,3 | 0,59 | 0,000 | 0,107 | 65,05 | 9,78 à 148,15 | 0,001 | 74,00 |
| 91 | o3 | 305 | 34 | 121,1 | 0,59 | 0,000 | 0,079 | -7,48 | -15,40 à 1,18 | 0,001 | -7,05 |
| 92 | pm25 | 305 | 34 | 38,4 | 0,63 | 0,000 | 0,041 | 29,67 | 5,82 à 58,90 | 0,006 | 29,37 |
| 92 | no2 | 305 | 34 | 27,4 | 0,64 | 0,000 | 0,108 | 37,28 | 12,58 à 67,39 | 0,006 | 36,26 |
| 92 | o3 | 305 | 34 | 26,8 | 0,65 | 0,000 | 0,117 | -0,63 | -8,54 à 7,97 | 0,011 | -0,13 |
| 93 | pm25 | 305 | 34 | 17,8 | 0,57 | 0,000 | 0,108 | 47,22 | 18,86 à 82,35 | 0,000 | 47,56 |
| 93 | no2 | 305 | 34 | 6,7 | 0,58 | 0,000 | 0,005 | 30,59 | -1,65 à 73,41 | 0,003 | 28,14 |
| 93 | o3 | 305 | 34 | 7,5 | 0,58 | 0,000 | 0,071 | -0,65 | -8,73 à 8,15 | 0,001 | -1,45 |
| 94 | pm25 | 305 | 34 | 54,5 | 0,66 | 0,000 | 0,024 | 36,91 | 10,07 à 70,29 | 0,000 | 34,58 |
| 94 | no2 | 305 | 34 | 45,3 | 0,67 | 0,000 | 0,036 | 26,63 | -1,60 à 62,95 | 0,000 | 23,58 |
| 94 | o3 | 305 | 34 | 39,4 | 0,68 | 0,000 | 0,003 | -4,07 | -11,91 à 4,46 | 0,000 | -4,37 |
| 95 | pm25 | 305 | 34 | 88,9 | 0,62 | 0,000 | 0,048 | 27,91 | 2,22 à 60,06 | 0,092 | 26,29 |
| 95 | no2 | 305 | 34 | 73,8 | 0,64 | 0,000 | 0,005 | 33,28 | 10,64 à 60,54 | 0,056 | 33,13 |
| 95 | o3 | 305 | 34 | 77,0 | 0,63 | 0,000 | 0,010 | -6,28 | -14,66 à 2,93 | 0,071 | -6,45 |

## Lecture

L'objectif n'est pas atteint. Le taux d'asthme hebdomadaire est fortement autocorrélé (0,80 au retard 1, et encore 0,38 après retrait de la saison, PULMO-021) : les épidémies virales durent plusieurs semaines, ce que ni la spline du temps à 3 degrés de liberté par an ni l'incidence régionale des infections respiratoires ne captent entièrement. Les erreurs standard du modèle principal sont donc probablement sous-estimées.

**Sensibilité autorégressive** (24 modèles, résidu de la semaine précédente ajouté) : valeur p de Ljung et Box médiane 0,000 avant, 0,006 après ; écart absolu médian de l'effet cumulé : 0,65 point(s) de pourcentage. Les effets de la pollution doivent être lus avec cette sensibilité (PULMO-031).

L'effet cumulé est la variation du taux d'asthme, sommée sur les retards de 0 à 4 semaines, pour une
hausse de 10 µg/m³ au-dessus du niveau de référence `cen` de `config/config.yaml`. C'est un indicateur
de contrôle ; l'interprétation des effets relève de PULMO-028 et de la méta-analyse.

![PACF des résidus](figures/dlnm_pacf_residus.png)

