# Lire les graphiques SHAP du modèle XGBoost

Ce guide explique comment lire les graphiques produits par `src/models/visualize_shap.py`
(PULMO-042) à partir des valeurs SHAP calculées par `src/models/compute_shap.py` (PULMO-041).
Les figures sont dans `docs/figures/` et sont toutes enregistrées en PNG à 300 points par pouce.

## 1. Ce qu'est une valeur SHAP

Une valeur SHAP est la contribution locale d'une variable à une prédiction : pour une ligne
donnée (un département et une semaine), elle dit de combien cette variable a poussé la
prédiction vers le haut ou vers le bas par rapport à une prédiction de référence.

- La **valeur de base**, `expected_value`, est la prédiction moyenne du modèle sur ses données
  d'entraînement. Elle vaut 7,234 sur l'échelle du modèle, soit un taux d'environ 1 385 passages
  aux urgences pour asthme pour 100 000 passages (`models/shap_expected_value.json`).
- Pour chaque ligne, **valeur de base + somme des valeurs SHAP = prédiction du modèle**.
  `compute_shap.py` vérifie cette égalité : l'écart maximal observé est de 5e-4.
- Une valeur positive augmente la prédiction, une valeur négative la diminue. Le signe dépend
  de la valeur de la variable *pour cette ligne* et des autres variables, pas d'un coefficient fixe.

**Attention à l'échelle.** Le modèle prédit log(taux + 1), et les valeurs SHAP sont sur cette
échelle logarithmique. Elles s'additionnent en logarithme et se multiplient donc sur le taux :
une valeur SHAP de +0,10 multiplie le taux prédit par exp(0,10), soit environ 1,105 (+10,5 %) ;
une valeur de -0,05 le multiplie par environ 0,951 (-4,9 %). Pour de petites valeurs, la valeur
SHAP multipliée par 100 donne approximativement l'effet en pourcentage.

**Ce que SHAP ne dit pas.** Une valeur SHAP explique le *modèle*, pas le mécanisme biologique.
Une variable très contributive peut l'être parce qu'elle est corrélée à une cause réelle
(la saison, une épidémie virale) plutôt que parce qu'elle en est une. L'analyse causale des
polluants est celle des modèles DLNM (rapport `docs/rapport_dlnm.pdf`), qui ajustent la tendance
et la saison ; SHAP sert à comprendre et à contrôler les prévisions.

## 2. Le graphique de résumé (`shap_summary.png`)

Il est produit par `shap.summary_plot(..., plot_type='dot', max_display=20)` sur les 808 lignes
du jeu de test (8 départements, 2025-W01 à 2026-W49).

- **Une ligne par variable**, les 20 plus importantes, classées de haut en bas par la moyenne
  des valeurs SHAP absolues.
- **Un point par ligne du jeu de test.** Sa position horizontale est la valeur SHAP : à droite
  de zéro la variable a augmenté la prédiction, à gauche elle l'a diminuée.
- **La couleur est la valeur de la variable** : rouge pour une valeur élevée, bleu pour une
  valeur faible. Des points rouges à droite et bleus à gauche indiquent qu'une valeur élevée
  augmente la prédiction ; l'inverse indique un effet décroissant.
- **La largeur du nuage** indique l'ampleur des contributions : un nuage étalé signale une
  variable qui change fortement certaines prédictions.

Sur le modèle actuel (`models/shap_importance.csv`), le taux de la semaine précédente,
`taux_asthme_lag1`, domine nettement (moyenne |SHAP| de 0,234). Viennent ensuite le calendrier
(`vacances`, 0,056 ; `week_of_year_sin`, 0,053), puis la météo retardée (`temperature_lag4`,
0,020 ; `humidity_lag3` et `humidity_lag2`, environ 0,014). Le premier polluant, `no2_lag0`,
arrive au 7e rang avec 0,012, soit un effet moyen d'environ 1 % sur le taux. Le modèle est donc
surtout autorégressif et saisonnier, ce qui est cohérent avec l'absence d'effet net des polluants
dans les modèles DLNM une fois la saison ajustée.

## 3. Les cascades (`shap_waterfall_{i}.png`)

Une cascade décompose **une** prédiction. Le nombre `i` du nom de fichier est l'indice de la
ligne dans `models/shap_rows_test.csv`, qui donne son département et sa semaine ; le titre de la
figure les rappelle avec le taux prédit. Les cinq exemples couvrent cinq départements et des
semaines réparties du début à la fin de la période de test (hiver, été, saisons intermédiaires).

- **En bas**, `E[f(X)]` est la valeur de base (7,234).
- **Chaque barre** est la contribution d'une variable : rouge vers la droite si elle augmente la
  prédiction, bleue vers la gauche si elle la diminue. La valeur de la variable pour cette ligne
  est écrite en gris à gauche de son nom.
- Les barres sont triées par contribution absolue ; les variables restantes sont regroupées dans
  une seule barre « other features ».
- **En haut**, `f(x)` est la prédiction finale en logarithme ; le taux prédit vaut exp(f(x)) - 1.

Une cascade permet de répondre à la question « pourquoi le modèle prévoit-il ce niveau cette
semaine-là ? ». Si une contribution paraît aberrante (par exemple un indicateur de vacances qui
fait chuter la prédiction pendant un pic épidémique), c'est un signal pour vérifier les données d'entrée.

## 4. Les dépendances (`shap_dependence_{variable}.png`)

Six graphiques, un pour chaque polluant (PM2.5, NO2, O3) au retard 0 et au retard 1 semaine,
produits par `shap.dependence_plot(variable, ..., interaction_index='temperature_lag0')`.

- **En abscisse**, la valeur du polluant ; **en ordonnée**, sa valeur SHAP. La forme du nuage
  montre la relation apprise par le modèle : une droite signale un effet régulier, une courbe ou
  un plateau un effet non linéaire, et un nuage plat autour de zéro une variable peu utilisée.
- **La couleur** est la température de la même semaine (`temperature_lag0`), rouge quand il fait
  chaud et bleu quand il fait froid.
- **La dispersion verticale** à abscisse égale vient des autres variables : quand elle est
  organisée par la couleur, c'est le signe d'une interaction.

**Lire l'interaction température et pollution.** Si, pour une même concentration, les points
rouges sont au-dessus des bleus, l'effet du polluant sur la prédiction est plus fort par temps
chaud. C'est attendu pour l'ozone, qui se forme par photochimie lors des journées chaudes et
ensoleillées : sa valeur SHAP maximale (0,10, soit environ +10 %) est la plus forte des six.
Pour le NO2 et les PM2.5, plus élevés en hiver, l'interaction peut s'inverser.

**Prudence.** Les contributions des polluants restent faibles : leur valeur SHAP moyenne absolue
va de 0,001 (`no2_lag1`) à 0,012 (`no2_lag0`). Une pente négative (par exemple des PM2.5 élevées
associées à une prédiction plus basse) ne signifie pas que la pollution protège : le modèle peut
utiliser le polluant comme indicateur de la saison ou du temps qu'il fait, déjà pris en compte
par d'autres variables. Les retards du modèle sont en semaines, alors que les effets aigus de
la pollution décrits dans la littérature sont souvent de quelques jours.

## 5. Régénérer les figures

```powershell
python src/models/compute_shap.py
python src/models/visualize_shap.py
```

Les valeurs citées dans ce guide viennent du modèle `models/xgboost_v1.pkl` (PULMO-038 à 040).
Si le modèle est réentraîné, relancer les deux commandes et mettre à jour les chiffres à partir
de `models/shap_importance.csv` et `models/shap_expected_value.json`.
