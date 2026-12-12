# Décision : colinéarité entre polluants et structure des modèles DLNM

- **Ticket** : PULMO-023 (#23)
- **Date** : 12/12/2026
- **Calculs** : [`notebooks/04_vif.ipynb`](../../notebooks/04_vif.ipynb), sur `data/merged/data_merged.csv` (2 472 lignes, 8 départements × 309 semaines, 2021-W01 à 2026-W49)
- **Décision** : un modèle DLNM multipolluant (PM2.5, NO2 et O3 ensemble) est **possible** au vu des VIF ; il est ajusté en **analyse de sensibilité** (PULMO-031), les modèles principaux restant à un seul polluant comme le prévoit PULMO-027 (voir la section 7)

## 1. Question

PM2.5, NO2 et O3 partagent des sources (trafic, chauffage) et des conditions météorologiques. Si deux polluants sont trop liés, un modèle qui les contient tous les deux ne sait pas attribuer l'effet à l'un ou à l'autre : les coefficients deviennent instables et leurs intervalles de confiance s'élargissent. Il faut donc choisir entre un modèle multipolluant et des modèles séparés par polluant.

## 2. Méthode

- **Corrélations de Pearson** entre les trois polluants, pour chaque paire.
- **Facteur d'inflation de la variance (VIF)** de chaque polluant, calculé avec `statsmodels.stats.outliers_influence.variance_inflation_factor` sur une matrice avec constante. VIF = 1 / (1 − R²), R² étant celui de la régression d'un polluant sur les autres variables. Lecture : **un VIF supérieur à 5 est problématique, un VIF supérieur à 10 est sévère.**
- Quatre versions des données, car le DLNM compare les semaines d'un même département après avoir retiré la saison : brute, intra-département (écart à la moyenne du département), désaisonnalisée (résidus STL de chaque série départementale, période de 52 semaines) et département par département.
- Deux jeux de variables : les trois polluants seuls, puis avec la température et l'humidité, facteurs de confusion du DLNM.
- **Règle de décision** (fixée par le ticket avant le calcul) : **modèles séparés si le VIF dépasse 5 pour au moins deux polluants** ; modèle multipolluant possible sinon.

## 3. Corrélations observées

| Version | PM2.5–NO2 | PM2.5–O3 | NO2–O3 |
|---|---|---|---|
| Brute | 0,65 | −0,39 | −0,55 |
| Intra-département | **0,76** | −0,38 | −0,62 |
| Désaisonnalisée | 0,58 | −0,30 | −0,34 |
| Par département (min à max) | **0,70 à 0,86** | −0,44 à −0,30 | −0,69 à −0,53 |

- Seule la paire **PM2.5–NO2** dépasse 0,7 : à l'intérieur des départements (0,76) et dans chacun des 8 départements (de 0,70 en Seine-Saint-Denis à 0,86 dans les Yvelines).
- L'hypothèse de départ (PM2.5–NO2 entre 0,6 et 0,8) est vérifiée sur les données brutes (0,65). L'ozone est anticorrélé plus fortement que prévu avec le NO2 (−0,55 au lieu d'environ −0,3), ce qui est attendu : le NO2 détruit l'ozone près des sources, et l'ozone se forme loin d'elles par temps chaud et ensoleillé.
- Une fois la saison retirée, toutes les corrélations baissent (PM2.5–NO2 : 0,58) : une partie du lien entre polluants vient de leur calendrier commun (plus de NO2 et de particules en hiver, plus d'ozone en été).

## 4. VIF observés

| Version | Variables | VIF PM2.5 | VIF NO2 | VIF O3 | Polluants avec VIF > 5 |
|---|---|---|---|---|---|
| Brute | polluants | 1,73 | 2,11 | 1,44 | 0 |
| Brute | polluants + météo | 2,22 | 2,21 | 4,18 | 0 |
| Intra-département | polluants | 2,47 | 3,45 | 1,69 | 0 |
| Intra-département | polluants + météo | 2,76 | 3,69 | 4,46 | 0 |
| Désaisonnalisée | polluants | 1,54 | 1,58 | 1,15 | 0 |
| Désaisonnalisée | polluants + météo | 1,62 | 1,63 | 1,94 | 0 |
| Département le plus colinéaire (78, Yvelines) | polluants | 4,05 | **5,07** | 1,54 | 1 |
| Autres départements | polluants | 2,03 à 3,92 | 3,28 à 4,91 | 1,52 à 1,97 | 0 |

Avec la météo, les VIF de la température et de l'humidité restent sous 5 (au plus 4,74 pour l'humidité en version intra-département).

## 5. Décision

**Règle appliquée** : aucun jeu de données n'a deux polluants avec un VIF supérieur à 5. Le seul dépassement est celui du NO2 dans les Yvelines (5,07), un seul polluant, juste au-dessus du seuil. Aucun VIF n'approche le seuil sévère de 10.

**Décision : modèle multipolluant possible.** Un DLNM qui contient les trois polluants, chacun avec sa base croisée, ainsi que la température et l'humidité, est identifiable (révision : il est ajusté en sensibilité, voir la section 7). Ce choix est cohérent avec la version qui compte pour le DLNM : après le contrôle de la saison par la spline du temps, aucun VIF ne dépasse 1,94, météo comprise.

**Réserves et garde-fous** (la colinéarité PM2.5–NO2 n'est pas négligeable) :

1. **Comparaison des deux structures** : les modèles à un seul polluant (PM2.5 seul, NO2 seul, O3 seul, chacun avec la météo) sont les modèles principaux (PULMO-027 à PULMO-030) ; le modèle multipolluant est ajusté dans PULMO-031. Si l'effet d'un polluant change fortement entre les deux, la colinéarité ou la confusion entre polluants gêne la séparation des effets et cela sera signalé.
2. **Repli** : si le modèle multipolluant ne converge pas ou donne pour PM2.5 et NO2 des intervalles très larges et de signes opposés (signe classique de colinéarité), PM2.5 et NO2 sont estimés dans des modèles séparés, l'ozone restant avec chacun.
3. **Modèles par département** : dans les Yvelines et l'Essonne (VIF du NO2 de 5,07 et 4,91), l'effet propre du NO2 est le moins bien identifié ; c'est un argument pour un modèle poolé des 8 départements avec effet fixe département plutôt que 8 modèles séparés.
4. **Retards** : la colinéarité entre les retards d'une même variable est hors périmètre ; elle est traitée par la contrainte polynomiale de la base croisée (`arglag_degree` = 2).

## 6. Limites

- Le VIF mesure la colinéarité linéaire entre les moyennes hebdomadaires. La base croisée du DLNM transforme chaque polluant en plusieurs fonctions des niveaux et des retards : la colinéarité entre ces termes peut être plus forte que celle des moyennes. La vérification finale est la stabilité des estimations (garde-fous 1 et 2).
- Les concentrations sont modélisées par CAMS sur une grille de 0,1° et moyennées par département : la colinéarité réelle entre expositions individuelles peut différer.

## 7. Révision du 12/12/2026

Le ticket PULMO-027, écrit avant ce document, spécifie 24 modèles à **un seul polluant** (8 départements × 3 polluants), et les tickets PULMO-028 à PULMO-030 (courbes, multiplicateurs de taux, méta-analyse) reposent sur cette structure. Pour garder une chaîne cohérente, les modèles principaux restent donc monopolluants et le **modèle multipolluant passe en analyse de sensibilité** (PULMO-031, variante `multipolluant`).

Ce choix est renforcé par les premiers résultats. Les modèles monopolluants donnent des effets anormalement forts (multiplicateur cumulé pour +10 µg/m³ de 1,16 à 1,37 pour PM2.5 et de 1,24 à 1,89 pour NO2, PULMO-029) et un effet « protecteur » de l'ozone (0,88 à 0,93), ce qui évoque une confusion par la saison : PM2.5 et NO2 culminent en hiver avec les épidémies virales et l'asthme, l'ozone en été. Le modèle multipolluant, une spline du temps plus souple (4 à 6 degrés de liberté par an) et un terme autorégressif sont les trois tests prévus en PULMO-031 pour mesurer cette confusion.
