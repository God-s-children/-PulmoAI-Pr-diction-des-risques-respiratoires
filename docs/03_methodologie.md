# Méthodologie PulmoAI

## Date
9 décembre 2026, révisé le 10 décembre 2026

## 1. Vue d'ensemble

PulmoAI combine deux approches complémentaires :

1. **Approche statistique (DLNM)** : estimation des effets retardés et non linéaires de la pollution sur le recours aux urgences pour asthme, pour la validation scientifique.
2. **Approche prédictive (gradient boosting)** : prévision à une semaine du taux de passages, avec explicabilité (SHAP) et quantification de l'incertitude, pour l'aide à la décision.

Les deux approches travaillent sur la même maille : **département × semaine ISO**, en Île-de-France, de 2020 à 2026. Les données sanitaires ouvertes sont des **taux pour 100 000 passages aux urgences** et non des effectifs, ce qui conditionne le choix des modèles (ticket PULMO-006).

Les paramètres numériques cités ici sont des valeurs par défaut, enregistrées dans `config/config.yaml` et confirmées par les tickets indiqués.

---

## 2. Données et préparation

- **Variable sanitaire** : taux hebdomadaire de passages aux urgences pour asthme, tous âges (Odissé), noté `taux_asthme` après la fusion (ticket PULMO-016).
- **Expositions** : PM2,5, NO2 et O3 en moyenne hebdomadaire (moyenne NaN si moins de 4 jours disponibles), pollen total, température et humidité relative (calculée à partir du point de rosée ERA5, avec une moyenne pondérée par la surface des mailles dans chaque département).
- **Facteurs de confusion** : incidence régionale des infections respiratoires aiguës (Sentinelles, répliquée sur les départements), vacances scolaires (zone C), jours fériés, indicateur de période Covid (années ISO 2020 et 2021).
- **Semaines** : format ISO 8601 AAAA-Www ; les années 2020 et 2026 comptent 53 semaines.
- **Valeurs manquantes** : aucune imputation à l'ingestion ni à la fusion ; les décisions sont prises et documentées après l'analyse exploratoire.

---

## 3. Approche statistique : modèles DLNM

### 3.1 Principe

Les **Distributed Lag Non-linear Models** (Gasparrini et al., 2010) décrivent simultanément la forme de la relation exposition-réponse (seuil, saturation) et sa distribution dans le temps (effets retardés). Avec des données hebdomadaires, les retards sont exprimés en **semaines, de 0 à 4**. Cette maille lisse les effets aigus de quelques jours, ce qui est une limite assumée du MVP.

### 3.2 Spécification (tickets PULMO-025 à PULMO-027)

- **Un modèle par département et par polluant**, soit 24 modèles, les polluants étant trop corrélés pour être estimés ensemble (décision au ticket PULMO-023).
- **Famille** : modèle gaussien sur log(taux + 1). Les multiplicateurs obtenus sont des **multiplicateurs de taux** et non des risques relatifs stricts, qui supposeraient un modèle de Poisson sur des effectifs.
- **Cross-basis**, construite pour chaque département à partir de ses propres données :
  - exposition : spline naturelle à 3 degrés de liberté ;
  - retard : polynôme de degré 2 sur 0 à 4 semaines ;
  - choix final par AIC sur une grille (2 à 4 degrés de liberté, degré 1 ou 2, 2 à 4 degrés de liberté par an pour le temps), avec au plus 60 paramètres pour environ 360 semaines.
- **Facteurs de confusion** : cross-basis de température, spline naturelle de l'humidité (3 degrés de liberté), spline naturelle du temps (3 degrés de liberté par an par défaut, et non 7 comme pour des données quotidiennes), infections respiratoires de la semaine, vacances, jours fériés, et pollen si sa couverture le permet.
- **Période Covid** : l'indicateur n'est pas dans le modèle principal, car il est presque colinéaire à la spline du temps ; il est étudié en analyse de sensibilité.

```r
cb.pm25 <- crossbasis(dept$pm25_mean, lag = 4,
  argvar = list(fun = "ns", df = 3),
  arglag = list(fun = "poly", degree = 2))
cb.temp <- crossbasis(dept$temperature_mean, lag = 4,
  argvar = list(fun = "ns", df = 3),
  arglag = list(fun = "poly", degree = 2))
model <- glm(log(taux_asthme + 1) ~ cb.pm25 + cb.temp + ns(humidity_mean, df = 3) +
             ns(time, df = 3 * nb_years) + ira_lag0 + vacances + ferie,
             family = gaussian(), data = dept)
```

- **Diagnostics** : convergence, test de Ljung et Box et autocorrélation partielle des résidus, avec une variante autorégressive en cas d'autocorrélation forte.

### 3.3 Courbes et multiplicateurs (tickets PULMO-028 et PULMO-029)

- **Courbes exposition-réponse** : `crosspred` avec un **niveau de référence commun** à tous les départements (5e centile régional du polluant par défaut), sur une plage allant du minimum observé au 95e centile.
- **Multiplicateur pour 10 µg/m³** : une spline n'a pas de « coefficient pour 10 unités ». Les multiplicateurs par retard et cumulés sur 0 à 4 semaines sont donc estimés sur des modèles où l'exposition est **linéaire** (`argvar = list(fun = "lin")`), avec la même structure de retard et les mêmes facteurs de confusion. Les intervalles viennent directement de `crosspred`.

```r
cb.lin <- crossbasis(dept$pm25_mean, lag = 4,
  argvar = list(fun = "lin"), arglag = list(fun = "poly", degree = 2))
pred <- crosspred(cb.lin, model.lin, at = 10, cen = 0)
pred$allRRfit; pred$allRRlow; pred$allRRhigh   # multiplicateur cumulé et IC 95 %
```

### 3.4 Méta-analyse (ticket PULMO-030)

- Effet cumulé (en logarithme) des 8 départements combiné par `metafor::rma` (REML, correction de Knapp et Hartung), avec le test Q de Cochran et l'indice I².
- Courbes régionales par méta-analyse multivariée : `crossreduce` puis `mixmeta` (Gasparrini et al., 2012).
- Limite : les 8 estimations ne sont pas totalement indépendantes, car les départements partagent des variables régionales.

### 3.5 Analyses de sensibilité (tickets PULMO-031 et PULMO-032)

- Exclusion des années 2020 et 2021, puis ajout de l'indicateur Covid au modèle.
- Spline du temps à 2 et 4 degrés de liberté par an ; spline d'exposition à 2 et 4 degrés de liberté.
- Retards maximaux de 2 et 3 semaines, avec un degré de polynôme au plus égal au retard maximal ; polynôme de degré 1.
- Modèle avec et sans pollen.
- Familles quasi-binomiale et bêta sur Paris.
- Un écart relatif inférieur à 20 % est jugé robuste, en comparant aussi les intervalles quand l'effet principal est proche de zéro.

### 3.6 Comparaison avec la littérature (tickets PULMO-033 et PULMO-034)

Comparaison avec les publications de Santé publique France (PSAS, EQIS-PA), les lignes directrices de l'OMS et les méta-analyses internationales, en discutant les différences de méthode : modèle gaussien sur des taux contre modèle de Poisson sur des effectifs, dénominateur d'activité des urgences, maille hebdomadaire, période Covid. Le rapport suit la structure IMRaD et la grille STROBE.

### 3.7 Approche cas-croisé (après le MVP)

Le schéma cas-croisé stratifié dans le temps n'est pertinent qu'avec des données quotidiennes. Il est envisagé si l'accès aux données quotidiennes est obtenu (ticket PULMO-074).

---

## 4. Approche prédictive : XGBoost

### 4.1 Tâche de prévision (ticket PULMO-037)

- **Cible** : log(taux_asthme + 1) de la semaine t pour un département ; les métriques sont calculées sur l'échelle du taux après transformation inverse.
- **Horizon** : une semaine. Le modèle utilise les taux observés jusqu'à la semaine t moins 1 et les expositions jusqu'à la semaine t. En production, les expositions de la semaine t viennent des mesures ou, pour une vraie prévision, de prévisions de qualité de l'air et de météo.

### 4.2 Variables (ticket PULMO-017)

- **Retards autorégressifs** du taux : semaines t moins 1 à t moins 4.
- **Expositions** : retards de 0 à 4 semaines pour PM2,5, NO2, O3, température et humidité ; retards 0 et 1 pour le pollen et les infections respiratoires ; moyennes mobiles arrière sur 2 et 4 semaines pour les polluants.
- **Calendrier** : semaine de l'année en sinus et cosinus, vacances, jours fériés, indicateur Covid.
- **Département** en variables indicatrices.
- Les retards sont calculés par département ; les 4 premières semaines de chaque département sont supprimées et non imputées. Au total, au moins 50 colonnes.

### 4.3 Références de comparaison (ticket PULMO-036)

- Prévision naïve : moyenne des 4 semaines précédentes.
- Modèle linéaire généralisé quasi-Poisson avec saisonnalité.
- XGBoost n'est retenu que si son erreur absolue moyenne est inférieure d'au moins 10 % à celle de la meilleure référence.

### 4.4 Validation (tickets PULMO-035, PULMO-038, PULMO-039 et PULMO-046)

- **Découpage chronologique** : entraînement de 2020-W01 à 2024-W52, test de 2025-W01 à la dernière semaine publiée (environ 71 % et 29 %).
- **Validation croisée temporelle** : `TimeSeriesSplit` appliqué aux **semaines distinctes**, et non aux lignes, pour que les 8 départements d'une même semaine restent du même côté de chaque coupure.
- **Sur-apprentissage** : comparaison de l'erreur de test à l'erreur de validation croisée.
- **Validation spatiale** : un département exclu à la fois, entraînement sur la période d'entraînement des 7 autres et test sur la période de test du département exclu. La version purement spatiale, sur toutes les semaines, est rapportée en complément et signalée comme optimiste.
- **Métriques** : MAE, RMSE, R² et MAPE, sur l'échelle du taux pour 100 000 passages.

### 4.5 Hyperparamètres

Recherche sur grille (ou 50 tirages aléatoires) sur `n_estimators`, `max_depth`, `learning_rate`, `subsample` et `colsample_bytree`, avec les découpages temporels ci-dessus et l'erreur absolue moyenne comme critère.

---

## 5. Incertitude (tickets PULMO-043 à PULMO-045)

- **Régression par quantiles** : trois modèles XGBoost (quantiles 5, 50 et 95 %) ; les trois prédictions sont ordonnées en post-traitement pour éviter les croisements.
- **Prédiction conforme** : modèle de base entraîné sur 2020 à 2023, calibration sur 2024, avec l'API de la version de MAPIE épinglée (`SplitConformalRegressor` à partir de la version 1.0). Les séries temporelles n'étant pas échangeables, la couverture sur le futur est approximative et doit être mesurée, y compris par trimestre.
- **Choix de la méthode** : si les couvertures diffèrent de moins de 2 points et les largeurs de moins de 10 %, la régression par quantiles est retenue ; sinon, la méthode la mieux calibrée.

---

## 6. Explicabilité : SHAP (tickets PULMO-041 et PULMO-042)

- TreeExplainer sur le modèle XGBoost ; les valeurs SHAP sont sur l'échelle de la cible, log(taux + 1).
- Visualisations : résumé global, cascades individuelles, dépendances des polluants colorées par la température.
- Les variables de retard étant très corrélées, les contributions se répartissent entre elles ; SHAP décrit le fonctionnement du modèle et ne prouve pas un effet de la pollution, ce que l'application rappelle.

---

## 7. Reproductibilité

- Paramètres centralisés dans `config/config.yaml`, validés au chargement.
- Graine aléatoire fixe (42), environnements figés (`requirements.txt`, `renv.lock`).
- Tests unitaires sur le code, sans seuil de performance des modèles réels dans les tests.
- Chaque figure du rapport cite le script qui la produit.

---

## 8. Synthèse méthodologique

| Aspect | MVP | Après le MVP |
|--------|-----|--------------|
| **Maille** | Département × semaine | Département × jour si convention avec Santé publique France |
| **Modèle statistique** | DLNM gaussien sur log(taux + 1), 24 modèles, méta-analyse | DLNM de Poisson sur effectifs avec dénominateur, cas-croisé |
| **Retards** | 0 à 4 semaines | 0 à 14 jours avec données quotidiennes |
| **Modèle prédictif** | XGBoost, horizon une semaine, retards autorégressifs | Modèle multi-régions, prévisions de qualité de l'air en entrée |
| **Incertitude** | Quantiles et prédiction conforme, comparées | Méthodes conformes adaptatives pour séries temporelles |
| **Validation** | Temporelle sur les semaines, spatio-temporelle par département | Exclusion d'une région entière |
| **Explicabilité** | SHAP (résumé, cascades, dépendances) | Profils de dépendance partielle, ICE |

---

## Références

- Gasparrini A., Armstrong B., Kenward M. G. (2010). Distributed lag non-linear models. *Statistics in Medicine*, 29(21), 2224-2234.
- Gasparrini A., Armstrong B., Kenward M. G. (2012). Multivariate meta-analysis for non-linear and other multi-parameter associations. *Statistics in Medicine*, 31(29), 3821-3839.
- Chen T., Guestrin C. (2016). XGBoost: A Scalable Tree Boosting System. *KDD 2016*.
- Lundberg S. M., Lee S.-I. (2017). A Unified Approach to Interpreting Model Predictions. *NeurIPS 2017*.

---

**Auteur :** Agent IA PulmoAI
**Date :** 9 décembre 2026, révisé le 10 décembre 2026
**Version :** 1.1
