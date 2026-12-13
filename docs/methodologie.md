# Méthodologie

Ce document rassemble la méthode réellement exécutée : sources, préparation, modèles DLNM, modèles de prévision, résultats chiffrés et limites. Les paramètres de lissage et le découpage temporel sont ceux de `config/config.yaml`. Les tableaux recopient les fichiers de `models/`. Aucun modèle n'est réestimé ici.

## Objectifs

PulmoAI poursuit deux questions distinctes, sur les huit départements d'Île-de-France et les semaines ISO de 2021 à 2026.

La première est associative. Un modèle à retards distribués non linéaires (DLNM) estime comment le taux de passages aux urgences pour asthme varie avec PM2.5, NO2 et O3, en laissant à l'effet le temps de s'étaler sur zéro à quatre semaines, une fois la saison, la météo et les infections respiratoires prises en compte.

La seconde est prédictive. Un modèle XGBoost prévoit le taux de la semaine à partir de l'historique du même département, des expositions et du calendrier. Il ne prétend pas isoler l'effet d'un polluant. L'explicabilité SHAP décrit ce modèle, pas un mécanisme.

La cible des deux approches est le logarithme du taux augmenté de un. Le taux \(T_{it}\) du département \(i\) à la semaine \(t\) est un nombre de passages pour asthme pour 100 000 passages toutes causes. La transformation s'écrit

$$
y_{it} = \log(T_{it} + 1).
$$

Le taux se relit par la transformation inverse

$$
\widehat{T}_{it} = \exp(\hat{y}_{it}) - 1.
$$

## Données

Toutes les séries sont ouvertes, agrégées et hebdomadaires. Huit départements (75, 77, 78, 91, 92, 93, 94, 95) et 309 semaines, de 2021-W01 à 2026-W49, donnent 2 472 lignes pour les tables sources de cette période. Après les quatre semaines consommées par les retards, la table `features` en compte 2 440, de 2021-W05 à 2026-W49. L'ordre de grandeur avant ce recalcul était d'environ 2 470 lignes, soit environ 2470.

| Source | Contenu | Période | Granularité d'origine | Maille retenue | Limite principale |
|---|---|---|---|---|---|
| OSCOUR, Odissé, Santé publique France (SPF) | Taux de passages aux urgences pour asthme | 2021-W01 à 2026-W49 | Semaine, département, classe d'âge | Semaine, département, tous âges | Taux pour 100 000 passages, pas un effectif ni un taux pour 100 000 habitants. 2020 n'est pas publié |
| CAMS, ticket PULMO-009 (`src/ingestion/fetch_atmo.py`) | PM2.5, NO2, O3 | Même fenêtre | Concentrations quotidiennes sur une grille | Moyenne départementale hebdomadaire, pondérée par la surface, et écart type des jours | Réanalyse européenne, moins fine qu'un réseau urbain de stations |
| CAMS pollen, ticket PULMO-077 | Six espèces et leur somme `pollen_total` | À partir de 2023-W50 | Prévision du jour J0 | Moyenne départementale hebdomadaire | 48,9 % des 2 440 lignes de `features` sont vides. Le pollen sert à la sensibilité |
| ERA5 | Température à 2 m et point de rosée | Même fenêtre | Séries horaires | Température moyenne hebdomadaire. L'humidité relative est calculée par la formule de Magnus, puis moyennée | Réanalyse, pas une station locale |
| Sentinelles | Incidence des infections respiratoires aiguës | Même fenêtre | Semaine, région | La valeur régionale est recopiée sur les huit départements | Aucune incidence départementale |
| Calendriers | Vacances de la zone C, jours fériés nationaux, population INSEE, indicateur des années ISO 2020 et 2021 | Selon la source | Jour ou année | Indicateur hebdomadaire, population de l'année | La population n'est pas le dénominateur du taux |

Le dénominateur du taux OSCOUR est l'activité des urgences toutes causes, pour le même département, la même semaine et la classe d'âge. Un taux de 1 000 signifie qu'environ un passage sur cent porte un diagnostic d'asthme. Ce n'est pas un risque individuel.

## Préprocessing

Le nettoyage des taux OSCOUR signale les valeurs atypiques par un score z robuste dans le département et distingue les taux masqués des taux imputés. Les concentrations, la météo, les infections respiratoires, les vacances, les jours fériés, la population et l'indicateur de période Covid sont alignés sur la clé département × semaine.

La fusion conserve une ligne sanitaire même si une exposition manque. Les variables du modèle sont ensuite construites à l'intérieur de chaque département, sans traverser la frontière : retards de 0 à 4 semaines pour les polluants, la température, l'humidité, le pollen et le taux, retards 0 et 1 pour les infections respiratoires, moyennes mobiles arrière de 2 et 4 semaines pour les polluants, sinus et cosinus du numéro de semaine ISO. Les quatre premières semaines de chaque département n'ont pas de retard complet : elles sont retirées, soit 8 lignes par département et 2 440 lignes restantes.

Les valeurs manquantes des expositions restent manquantes. XGBoost les traite dans les arbres. Le DLNM, lui, est ajusté sur les séries départementales exportées sans trou pour la fenêtre du modèle.

## Méthodes DLNM

### Cross-basis retenue

Le retard maximal est `lags_max` = 4, donc les retards 0, 1, 2, 3 et 4. La fonction d'exposition est une spline naturelle, `argvar_fun` = `ns`. Le degré de liberté retenu est `argvar_df` = 2. La fonction de retard est un polynôme, `arglag_fun` = `poly`, de degré `arglag_degree` = 1. La spline du temps vaut `time_df_per_year` = 3 degrés de liberté par an. Ces trois entiers sont ceux de `config/config.yaml`, choisis sur Paris par le minimum de la somme des AIC des trois polluants (PULMO-026).

La grille comparée comprenait `argvar_df` dans {2, 3, 4}, donc aussi une spline à 3 degrés de liberté, et `arglag_degree` dans {1, 2}, donc aussi un polynôme de degré 2, croisés avec `time_df_per_year` dans {2, 3, 4}. La combinaison `argvar_df` = 2, `arglag_degree` = 1, `time_df_per_year` = 3 a la plus petite somme d'AIC parmi les combinaisons admissibles. Elle est appliquée aux huit départements.

La cross-basis d'une exposition \(x\) s'écrit, pour les retards \(k\) de 0 à 4,

$$
cb(x_{it}) = \sum_{k=0}^{4} s(x_{i,t-k})\, p(k),
$$

où \(s\) est la spline naturelle à `argvar_df` = 2 degrés de liberté et \(p\) le polynôme de degré `arglag_degree` = 1. L'appel correspondant est `dlnm::crossbasis` avec `lag = 4`, `argvar = list(fun = "ns", df = 2)` et `arglag = list(fun = "poly", degree = 1)`. Chaque cross-basis compte 4 colonnes.

### Modèle départemental

La famille est gaussienne, `family` = `gaussian`, sur \(y_{it}\). Pour un polluant \(P\), le modèle principal d'un département est

$$
y_{it} = \alpha + cb(P_{it}) + cb(Temp_{it}) + ns(H_{it},\, 3) + ns(t,\, df_{t}) + \beta_{1} IRA_{it} + \beta_{2} Vac_{it} + \beta_{3} Fer_{it} + \varepsilon_{it},
$$

avec \(\varepsilon_{it}\) gaussien. \(H\) est l'humidité relative, spline à 3 degrés de liberté. \(df_{t}\) vaut `time_df_per_year` multiplié par le nombre d'années de la série, soit 3 degrés de liberté par an : la spline porte à la fois la tendance et la saisonnalité. \(IRA\) est l'incidence Sentinelles, \(Vac\) et \(Fer\) les indicateurs de vacances et de jour férié. La cross-basis de température utilise la même structure que celle du polluant.

Le pollen n'entre que si moins de 10 % de ses valeurs sont manquantes. Sur `features`, 1 192 lignes sur 2 440 sont vides, soit 48,9 %. Le pollen est donc absent des 24 modèles principaux. Il est réintroduit dans une variante de sensibilité, sous la forme \(ns(pollen,\, df = 3)\), sur les semaines où il est observé. L'indicateur de période Covid n'entre pas dans le modèle principal : il est colinéaire à la spline du temps. La sensibilité le traite de deux façons, en retirant les semaines des années ISO 2020 et 2021 ou en ajoutant l'indicateur. L'année 2020 n'est de toute façon pas dans les taux OSCOUR. Seule 2021, atypique, est présente.

Huit départements et trois polluants donnent 24 modèles. Le niveau de référence de `dlnm::crosspred`, commun aux départements, est le 5e centile régional : 4,3 µg/m³ pour PM2.5, 5,2 pour NO2 et 23,8 pour O3 (`dlnm.cen`).

### Multiplicateurs et méta-analyse

Pour un chiffre unique par polluant, une variante remplace la spline d'exposition par une exposition linéaire, sur le même retard de 0 à 4 semaines. Le multiplicateur de taux pour une hausse de 10 µg/m³ est

$$
MR = \exp(10 \times \beta_{cum}),
$$

où \(\beta_{cum}\) est l'effet cumulé sur l'échelle de \(y\). Ce multiplicateur n'est pas un risque relatif de personne. Il multiplie le taux départemental.

Les huit estimations linéaires de chaque polluant sont combinées par `metafor::rma`, effets aléatoires, méthode REML, test de Knapp et Hartung (`test = "knha"`). L'hétérogénéité est résumée par le Q de Cochran, sa valeur p, et

$$
I^{2} = \max\left(0,\, \frac{Q - (K-1)}{Q}\right) \times 100,
$$

avec \(K = 8\) départements. Les courbes des modèles à spline sont réduites par `dlnm::crossreduce` au niveau de référence, puis combinées par `mixmeta::mixmeta` en REML. Les trois méta-analyses multivariées convergent.

## Méthodes ML

### Tâche

La tâche est une prévision à la semaine du taux départemental. La cible du modèle est \(y_{it} = \log(T_{it}+1)\). Les métriques MAE, RMSE, R carré et MAPE sont calculées après retour au taux, \(\exp(\hat{y})-1\), en passages pour 100 000.

Le découpage de `config/config.yaml` est chronologique : `decoupage.fin_entrainement` = 2024-W52 et `decoupage.debut_test` = 2025-W01. L'entraînement va de 2021-W05 à 2024-W52, le test de 2025-W01 à 2026-W49. Sur 2 440 lignes, le test en compte 808, soit 8 départements × 101 semaines, et l'entraînement 1 632. Les parts sont d'environ 67 % et 33 % (66,9 % et 33,1 %). Aucune semaine de test n'entre dans l'entraînement.

Les variables comprennent les retards autorégressifs du taux (`taux_asthme_lag1` à `taux_asthme_lag4`), les retards d'exposition, les moyennes mobiles, le calendrier et une indicatrice par département.

### Références et XGBoost

Deux références sont ajustées sur les mêmes lignes de test. La prévision naïve recopie le taux observé quatre semaines plus tôt. Le modèle linéaire généralisé est un quasi-Poisson avec un effet fixe par département.

XGBoost est un gradient boosting d'arbres (Chen et Guestrin, 2016). La recherche des hyperparamètres est une grille exhaustive de 243 combinaisons, `GridSearchCV`, avec des découpages temporels sur les semaines : un pli de validation est toujours postérieur à l'entraînement du pli. Les paramètres retenus pour le modèle servi (`xgboost_optimized_v1`) sont `n_estimators` = 100, `max_depth` = 4, `learning_rate` = 0,05, `subsample` = 0,7 et `colsample_bytree` = 1. Le fichier de configuration garde les valeurs de départ de PULMO-037 (`learning_rate` 0,1 et `subsample` 0,8). Le modèle évalué et exporté est celui de la grille.

### Incertitude

Trois régressions par quantiles XGBoost, aux niveaux Q5, Q50 et Q95, utilisent les mêmes hyperparamètres. L'intervalle à 90 % est la bande entre Q5 et Q95, après retour au taux. Si une borne croise la prédiction centrale du modèle principal, elle est ramenée du bon côté pour l'affichage.

La prédiction conforme utilise MAPIE 1.6, `SplitConformalRegressor`, niveau 0,9, score d'erreur absolue sur l'échelle logarithmique. Le modèle de base est entraîné de 2021-W05 à 2023-W52. Le jeu de calibration temporel est l'année 2024, de 2024-W01 à 2024-W52, jamais vue par ce modèle de base. Le test reste 2025-2026. Une série temporelle n'est pas échangeable : la garantie de couverture ne tient qu'approximativement, et elle est donc mesurée sur le test.

### Explicabilité et validation spatiale

L'explicateur est un `TreeExplainer` de SHAP (Lundberg et Lee, 2017). Pour une ligne,

$$
f(x) = \phi_{0} + \sum_{j} \phi_{j},
$$

où \(\phi_{0}\) est la valeur de base et \(\phi_{j}\) la contribution de la variable \(j\), sur l'échelle de \(y\). L'écart maximal observé sur cette égalité est de l'ordre de \(5 \times 10^{-4}\).

La validation spatio-temporelle laisse un département de côté (LODO). L'entraînement utilise les sept autres départements jusqu'à 2024-W52. Le test est le département exclu à partir de 2025-W01. Les indicatrices de département sont retirées. Un protocole purement spatial, qui mélange les semaines, est calculé en complément. Il est optimiste, parce que les départements partagent la même semaine.

## Résultats synthèse

### Multiplicateurs poolés pour 10 µg/m³

Effet cumulé sur 0 à 4 semaines, modèles à exposition linéaire, méta-analyse REML avec Knapp et Hartung. Source : `docs/dlnm_meta_report.md`, lui-même produit depuis les sorties de PULMO-030. L'intervalle de confiance est à 95 %.

| Polluant | Multiplicateur | IC 95 % | Q (ddl) | p de Q | I² |
|---|---|---|---|---|---|
| PM2.5 | 1,294 | 1,231 à 1,360 | 2,71 (7) | 0,911 | 0,0 % |
| NO2 | 1,340 | 1,250 à 1,438 | 7,72 (7) | 0,358 | 9,3 % |
| O3 | 0,902 | 0,887 à 0,917 | 2,00 (7) | 0,960 | 0,0 % |

L'hétérogénéité estimée est faible. Avec huit départements, le test Q a peu de puissance. Ces multiplicateurs sont très au-dessus des ordres de grandeur des méta-analyses d'asthme pour PM2.5 et NO2, et l'ozone apparaît protecteur. Le rapport de comparaison à la littérature demande de ne pas les présenter comme des effets causaux. Ils sont reproduits ici parce que ce sont les sorties des modèles, pas parce qu'ils seraient alignés sur PSAS ou sur l'OMS.

### Prévision XGBoost

Fichier `models/xgboost_final_metrics.csv`, ligne `xgboost_optimized_v1`, jeu de test de 808 lignes. Les arrondis sont ceux de `docs/xgboost_evaluation.md`.

| Métrique | Valeur |
|---|---|
| MAE | 229,3 pour 100 000 passages |
| RMSE | 334,4 pour 100 000 passages |
| R carré | 0,650 |
| MAPE | 16,6 % |

Les références, fichier `models/baseline_metrics.csv`, sur les mêmes lignes :

| Modèle | MAE | RMSE | R carré | MAPE |
|---|---|---|---|---|
| Prévision naïve à 4 semaines | 355,0 | 475,8 | 0,292 | 26,7 % |
| GLM quasi-Poisson | 420,1 | 548,2 | 0,059 | 37,0 % |

La meilleure référence est la prévision naïve, MAE 355,025498. Le modèle optimisé a une MAE de 229,262505. La baisse relative est \((355{,}025498 - 229{,}262505) / 355{,}025498 = 35{,}4\ \%\). Avant la grille, le premier XGBoost (MAE 240,2) améliorait déjà cette référence de 32,3 %. Le gain dépasse le seuil de 10 % fixé pour retenir le modèle.

### Intervalle à 90 %

`models/uncertainty_comparison.csv`, 808 lignes de test.

| Méthode | Couverture | Largeur moyenne |
|---|---|---|
| Régression par quantiles | 87,0 % (87,00495) | 1 010,1 |
| Prédiction conforme | 87,1 % (87,12871) | 921,4 |

`models/xgboost_quantiles_metrics.csv` donne les couvertures marginales de chaque quantile : 6,2 % des observations sont sous Q5 et 93,2 % sous Q95. L'écart, 87,0 %, est la couverture de la bande, identique à la ligne `quantile_regression`. La méthode retenue pour l'application est la régression par quantiles : les deux couvertures sont proches, et elle ne demande pas de jeu de calibration.

### Cinq variables SHAP les plus importantes

Moyenne des valeurs absolues sur le test, `models/shap_importance.csv`.

| Rang | Variable | Moyenne absolue |
|---|---|---|
| 1 | `taux_asthme_lag1` | 0,234 |
| 2 | `vacances` | 0,056 |
| 3 | `week_of_year_sin` | 0,053 |
| 4 | `temperature_lag4` | 0,020 |
| 5 | `humidity_lag3` | 0,015 |

Le premier polluant, `no2_lag0`, est au 7e rang (0,012). Le modèle de prévision est d'abord autorégressif et calendaire.

### Validation spatiale et validation temporelle

Moyennes des MAE départementales, pour que les protocoles soient comparables (`docs/validation_spatiale.md`). La MAE temporelle poolée sur tout le test reste 229,3.

| Validation | MAE | RMSE | R carré |
|---|---|---|---|
| Temporelle | 229,3 | 328,6 | 0,621 |
| Spatio-temporelle (LODO) | 230,4 | 330,2 | 0,614 |
| Spatiale, toutes semaines | 200,4 | 279,8 | 0,762 |

La MAE spatio-temporelle dépasse la MAE temporelle de 0,5 %. Le protocole spatial, à 200,4, est plus favorable et n'est pas le chiffre à retenir pour un département jamais vu.

## Validation

Le DLNM est choisi par l'AIC sur Paris, puis ajusté partout avec les mêmes degrés de liberté. Les diagnostics de résidus des 24 modèles et les variantes de sensibilité (spline du temps à 5 et 6 degrés de liberté par an, retrait ou ajout de la période Covid, ajout du pollen, terme autorégressif, exposition multipolluante) sont dans `docs/dlnm_sensitivity_report.md`. La méta-analyse rapporte Q, I² et la convergence de `mixmeta`.

La prévision est jugée sur un futur non vu, 2025-W01 à 2026-W49. Le rapport de la RMSE de test (334,4) à la RMSE moyenne de validation croisée (388,3) vaut 0,86. Les résidus du test ne sont pas gaussiens (Shapiro et Wilk, p = 7,62 × 10⁻²²) et leur variance change avec le niveau prédit (Breusch et Pagan, p = 1,07 × 10⁻⁵). C'est une raison de publier un intervalle, pas seulement un point.

La couverture de l'intervalle à 90 % est mesurée sur le même test, globalement, par département et par décile de prédiction. Elle vaut 87,0 % pour les quantiles et 87,1 % pour la prédiction conforme, en dessous des 90 % nominaux. La validation LODO répond à une autre question : prévoir un département absent de l'entraînement. L'erreur y est presque la même que lorsque le département a été vu.

## Limitations

Le taux est un taux pour 100 000 passages. Le dénominateur est l'activité des urgences toutes causes, pas la population. Une semaine où les urgences augmentent pour d'autres motifs peut faire baisser le taux d'asthme sans que l'asthme diminue.

La maille est hebdomadaire. Elle fait perdre la variabilité quotidienne. Dans une même semaine, l'ordre entre l'exposition et le passage aux urgences reste ambigu : le modèle ne sait pas si le pic de pollution précède les passages.

Le niveau géographique est le département. Conclure pour une personne à partir de ce chiffre est un biais écologique. Il n'y a pas de données individuelles sur les comorbidités, l'âge ou le tabac. La classe d'âge du modèle principal est « Tous âges ».

L'incidence des infections respiratoires est régionale. Elle est répliquée telle quelle sur les huit départements. Elle ne distingue pas un département au milieu d'une vague.

La période Covid de 2021 est dans les taux et elle est atypique. L'année 2020 n'est pas couverte par Odissé, donc le choc de 2020 n'est pas dans la série sanitaire. L'indicateur binaire ne remplace pas une description de cette année.

Les huit départements sont une seule région. Rien, dans ces ajustements, ne mesure l'erreur d'une généralisation hors d'Île-de-France. La MAE spatio-temporelle, 230,4, décrit un département francilien tenu à l'écart, pas une autre région.

Le modèle d'apprentissage et ses valeurs SHAP sont statistiques, pas causaux. Une contribution forte du taux de la semaine précédente ou de la saison dit comment le modèle prévoit. Elle ne dit pas qu'une hausse de pollution a causé les passages. Les multiplicateurs DLNM eux-mêmes restent des associations de séries agrégées, sensibles à la saison et éloignées des méta-analyses publiées. Ils ne sont pas des risques individuels.

Le pollen manque sur près de la moitié de la période. L'humidité vient d'une réanalyse. Les départements partagent la météo, les vacances et les infections : la méta-analyse les traite comme indépendants, et ses intervalles sont probablement trop étroits.

## Références

Format Vancouver. Les adresses ont été relevées dans `docs/dlnm_comparison_literature.md` le 12/12/2026, sauf les documentations logicielles, consultées pour ce document.

1. Gasparrini A, Armstrong B, Kenward MG. Distributed lag non-linear models. Stat Med. 2010;29(21):2224-34. https://doi.org/10.1002/sim.3940
2. Gasparrini A, Armstrong B, Kenward MG. Multivariate meta-analysis for non-linear and other multi-parameter associations. Stat Med. 2012;31(29):3821-39. https://doi.org/10.1002/sim.5471
3. Gasparrini A, Armstrong B. Reducing and meta-analysing estimates from distributed lag non-linear models. BMC Med Res Methodol. 2013;13:1. https://doi.org/10.1186/1471-2288-13-1
4. Gasparrini A. Modeling exposure-lag-response associations with distributed lag non-linear models. Stat Med. 2014;33(5):881-99. https://doi.org/10.1002/sim.5963
5. Bhaskaran K, Gasparrini A, Hajat S, Smeeth L, Armstrong B. Time series regression studies in environmental epidemiology. Int J Epidemiol. 2013;42(4):1187-95. https://doi.org/10.1093/ije/dyt092
6. Viechtbauer W. Conducting meta-analyses in R with the metafor package. J Stat Softw. 2010;36(3):1-48. https://doi.org/10.18637/jss.v036.i03
7. Knapp G, Hartung J. Improved tests for a random effects meta-regression with a single covariate. Stat Med. 2003;22(17):2693-710. https://doi.org/10.1002/sim.1482
8. Sera F, Armstrong B, Blangiardo M, Gasparrini A. An extended mixed-effects framework for meta-analysis. Stat Med. 2019;38(29):5429-44. https://doi.org/10.1002/sim.8362
9. Chen T, Guestrin C. XGBoost: a scalable tree boosting system. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining. 2016:785-94. https://doi.org/10.1145/2939672.2939785
10. Lundberg SM, Lee SI. A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems. 2017;30. https://papers.nips.cc/paper/7062-a-unified-approach-to-interpreting-model-predictions
11. MAPIE developers. MAPIE, documentation : prediction intervals and conformal prediction. https://mapie.readthedocs.io/ (consulté le 13/12/2026).
12. The pandas development team. pandas documentation. https://pandas.pydata.org/docs/ (consulté le 13/12/2026).
13. Pedregosa F, Varoquaux G, Gramfort A, Michel V, Thirion B, Grisel O, et al. Scikit-learn: machine learning in Python. J Mach Learn Res. 2011;12:2825-30. Documentation : https://scikit-learn.org/stable/documentation.html (consulté le 13/12/2026).
14. Atkinson RW, Kang S, Anderson HR, Mills IC, Walton HA. Epidemiological time series studies of PM2.5 and daily mortality and hospital admissions: a systematic review and meta-analysis. Thorax. 2014;69(7):660-5. https://doi.org/10.1136/thoraxjnl-2013-204492
15. Zheng XY, Ding H, Jiang LN, Chen SW, Zheng JP, Qiu M, et al. Association between air pollutants and asthma emergency room visits and hospital admissions in time series studies: a systematic review and meta-analysis. PLoS One. 2015;10(9):e0138146. https://doi.org/10.1371/journal.pone.0138146
16. Zheng XY, Orellano P, Lin HL, Jiang M, Guan WJ. Short-term exposure to ozone, nitrogen dioxide, and sulphur dioxide and emergency department visits and hospital admissions due to asthma: a systematic review and meta-analysis. Environ Int. 2021;150:106435. https://doi.org/10.1016/j.envint.2021.106435
17. Orellano P, Reynoso J, Quaranta N, Bardach A, Ciapponi A. Short-term exposure to particulate matter (PM10 and PM2.5), nitrogen dioxide (NO2), and ozone (O3) and all-cause and cause-specific mortality: systematic review and meta-analysis. Environ Int. 2020;142:105876. https://doi.org/10.1016/j.envint.2020.105876
18. Corso M, Blanchard M, Medina S, Wagner V. Short-term associations of nitrogen dioxide (NO2) on mortality in 18 French cities, 2010-2014. Atmosphere. 2020;11(11):1198. https://doi.org/10.3390/atmos11111198
19. Santé publique France. Impact de pollution de l'air ambiant sur la mortalité en France métropolitaine. Réduction en lien avec le confinement du printemps 2020 et nouvelles données sur le poids total pour la période 2016-2019. Saint-Maurice : SPF ; 2021. https://www.santepubliquefrance.fr/determinants-de-sante/pollution-et-sante/air/documents/enquetes-etudes/impact-de-pollution-de-l-air-ambiant-sur-la-mortalite-en-france-metropolitaine.-reduction-en-lien-avec-le-confinement-du-printemps-2020-et-nouvelle
20. Santé publique France. Pollution atmosphérique : évaluations quantitatives d'impact sur la santé (EQIS-PA) et Programme de surveillance air et santé (PSAS). https://www.santepubliquefrance.fr/air/pollution-atmospherique-evaluations-quantitatives-dimpact-sur-la-sante-eqis-pa
21. World Health Organization. WHO global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide. Geneva: WHO; 2021. https://iris.who.int/handle/10665/345329
22. European Environment Agency. Harm to human health from air pollution in Europe: burden of disease status, 2024. Copenhagen: EEA; 2024. https://www.eea.europa.eu/en/analysis/publications/harm-to-human-health-from-air-pollution-2024
23. Hersbach H, Bell B, Berrisford P, Hirahara S, Horányi A, Muñoz-Sabater J, et al. The ERA5 global reanalysis. Q J R Meteorol Soc. 2020;146(730):1999-2049. https://doi.org/10.1002/qj.3803
24. Pascal M, Corso M, Chanel O, Declercq C, Badaloni C, Cesaroni G, et al. Assessing the public health impacts of urban air pollution in 25 European cities: results of the Aphekom project. Sci Total Environ. 2013;449:390-400. https://doi.org/10.1016/j.scitotenv.2013.01.077
