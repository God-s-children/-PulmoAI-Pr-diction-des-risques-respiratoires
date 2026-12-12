# Paramétrage des cross-basis du DLNM

Document produit par `Rscript src/models/dlnm_crossbasis.R` (ticket PULMO-026). Ne pas modifier
à la main : relancer le script.

## Méthode

- **Cross-basis** : `dlnm::crossbasis(x, lag = 4, argvar = list(fun = 'ns', df = argvar_df),
  arglag = list(fun = 'poly', degree = arglag_degree))`, construite par `build_crossbasis(x, cfg)`
  pour chaque département ; elle compte argvar_df × (arglag_degree + 1) colonnes.
- **Modèle comparé** (celui de PULMO-027, sans pollen ni `periode_covid`) :
  `glm(log(taux_asthme + 1) ~ cb.polluant + cb.temperature + ns(humidity_mean, df = 3) +
  ns(time, df = time_df_per_year × nb_annees) + ira_lag0 + vacances + ferie, family = gaussian())`,
  la cross-basis de température utilisant la même combinaison que celle du polluant.
- **Données** : département 75, 309 semaines (305 observations après les 4 semaines sans retards complets).
- **Grille** : argvar_df ∈ {2, 3, 4} × arglag_degree ∈ {1, 2} × time_df_per_year ∈ {2, 3, 4}, soit 18 combinaisons × 3 polluants = 54 modèles (`models/crossbasis_aic.csv`).
- **Règle** : parmi les combinaisons d'au plus 60 paramètres et d'au moins 6 observations par paramètre (17 admissibles sur 18), retenir celle qui minimise la somme des AIC des trois polluants, ou la plus simple à moins de 2 points d'AIC.

## Somme des AIC des trois polluants

| argvar_df | arglag_degree | time_df_per_year | Somme des AIC | Écart au minimum | Paramètres | Observations par paramètre | Admissible |
|---|---|---|---|---|---|---|---|
| 2 | 1 | 3 | -118,7 | 0,0 | 34 | 9,0 | oui |
| 2 | 1 | 4 | -112,0 | 6,7 | 40 | 7,6 | oui |
| 3 | 1 | 3 | -109,5 | 9,2 | 38 | 8,0 | oui |
| 4 | 1 | 3 | -105,6 | 13,1 | 42 | 7,3 | oui |
| 2 | 2 | 3 | -103,3 | 15,4 | 38 | 8,0 | oui |
| 3 | 1 | 4 | -102,9 | 15,8 | 44 | 6,9 | oui |
| 3 | 2 | 3 | -101,7 | 17,0 | 44 | 6,9 | oui |
| 4 | 1 | 4 | -98,3 | 20,5 | 48 | 6,3 | oui |
| 2 | 2 | 4 | -96,5 | 22,2 | 44 | 6,9 | oui |
| 3 | 2 | 4 | -96,0 | 22,7 | 50 | 6,1 | oui |
| 4 | 2 | 3 | -95,2 | 23,6 | 50 | 6,1 | oui |
| 4 | 2 | 4 | -88,1 | 30,6 | 56 | 5,4 | non |
| 2 | 1 | 2 | -80,3 | 38,4 | 28 | 10,9 | oui |
| 3 | 1 | 2 | -75,1 | 43,6 | 32 | 9,5 | oui |
| 4 | 1 | 2 | -71,1 | 47,6 | 36 | 8,5 | oui |
| 3 | 2 | 2 | -64,0 | 54,7 | 38 | 8,0 | oui |
| 2 | 2 | 2 | -63,7 | 55,0 | 32 | 9,5 | oui |
| 4 | 2 | 2 | -57,5 | 61,2 | 44 | 6,9 | oui |

## AIC par polluant pour la combinaison retenue

| Polluant | AIC | Paramètres | Observations |
|---|---|---|---|
| pm25 | -30,8 | 34 | 305 |
| no2 | -45,3 | 34 | 305 |
| o3 | -42,6 | 34 | 305 |

## Combinaison retenue

**argvar_df = 2, arglag_degree = 1, time_df_per_year = 3**, écrits dans `config/config.yaml`.

- Somme des AIC : -118,7 ; minimum parmi les combinaisons admissibles : -118,7 (écart 0,0).
- Le modèle retenu compte **34 paramètres** pour 305 observations, soit 9,0 observations par paramètre (limites : au plus 60 paramètres, au moins 6 observations par paramètre).
- Chaque cross-basis compte 4 colonnes ; la spline du temps 18 degrés de liberté.
- Le choix est fait sur Paris seulement et appliqué aux 8 départements (PULMO-027). L'AIC compare des
  ajustements ; il ne garantit pas l'absence de confusion résiduelle, que les diagnostics de PULMO-027
  et les analyses de sensibilité de PULMO-031 vérifient.

## Surfaces exposition-retard-réponse

Variation du taux d'asthme (en %) selon le niveau d'exposition et le retard, par rapport à la médiane
de Paris, pour le modèle retenu. Ce sont des illustrations ; les effets sont estimés et testés dans
PULMO-027 et PULMO-028.

![PM2.5](figures/crossbasis_pm25.png)
![NO2](figures/crossbasis_no2.png)
![O3](figures/crossbasis_o3.png)
![Température](figures/crossbasis_temperature.png)

