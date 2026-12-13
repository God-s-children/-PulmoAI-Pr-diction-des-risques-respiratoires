# Guide utilisateur

Ce guide s'adresse aux chercheurs, aux étudiants et aux professionnels de santé publique. Il explique comment circuler dans PulmoAI, comment lire un taux et comment éviter de lui faire dire plus qu'il ne dit.

## Introduction

PulmoAI estime, pour chaque département d'Île-de-France et pour chaque semaine, le taux de passages aux urgences pour asthme. Le chiffre est un taux pour 100 000 passages toutes causes, publié par le réseau OSCOUR. Il décrit un territoire et une semaine. Il ne décrit pas une personne.

L'application a quatre pages. L'accueil pose le cadre et les indicateurs. La carte montre le taux prédit de la semaine choisie. L'évolution temporelle superpose le taux observé et le taux prédit. L'explicabilité détaille les contributions du modèle pour une semaine.

Les séries commencent en 2021-W01 et vont jusqu'à la dernière semaine publiée, 2026-W49 au moment de ces captures. Rien n'est mis à jour en temps réel : une semaine n'apparaît qu'une fois la source publiée.

## Navigation interface

La barre latérale porte le logo et la liste des pages : Accueil, Carte risque, Évolution temporelle, Explicabilité SHAP. Le choix est conservé quand on passe d'une page à l'autre. Le département et la semaine choisis sur une page restent proposés sur les suivantes.

### Accueil

L'accueil ouvre sur le département et la semaine en cours, puis sur un parcours en trois temps : le territoire, la semaine, la limite. Le texte qui suit présente les sources et le modèle. Le bandeau d'avertissements rappelle le cadre de lecture. Quatre indicateurs résument le projet : 8 départements, la période 2021-2026, l'erreur absolue moyenne et la couverture à 90 %. Trois boutons mènent aux autres pages.

![Accueil, parcours du territoire](figures/ui_accueil.png)

![Accueil, avertissements et indicateurs](figures/ui_accueil_indicateurs.png)

### Carte risque

La carte colore les huit départements selon le taux prédit de la semaine choisie dans la liste Semaine. Le vert marque les taux les plus bas de cette semaine, le rouge les plus élevés. Le sélecteur « Entrer dans un département » ouvre le texte du taux, de l'intervalle à 90 % et du niveau sur l'échelle de la carte. Le polluant affiché en focus peut être PM2.5, NO2 ou O3. Le mode scénario remplace les conditions observées par des valeurs communes à tous les départements. Le bouton « Télécharger carte PNG » enregistre la carte.

![Carte de Paris pour la semaine 2024-W10](figures/ui_carte.png)

### Évolution temporelle

La page trace, pour un seul département, le taux observé, le taux prédit et la bande de l'intervalle de prédiction à 90 %. Les dates Début et Fin limitent la période. Un second graphique montre PM2.5, NO2 et O3 sur les mêmes semaines. Le bouton « Télécharger données CSV » exporte le tableau de la période affichée. Pour comparer deux départements, on change la liste Département en gardant les mêmes dates.

![Évolution du taux à Paris](figures/ui_evolution.png)

### Explicabilité SHAP

La page montre la cascade des contributions pour le département et la semaine choisis. La lecture part de la valeur de base et aboutit à la prédiction, sur l'échelle log(taux + 1). Le rouge allonge la prédiction, le bleu la raccourcit. Le texte « Interprétation vulgarisée » reprend les contributions les plus fortes en français. Le bouton « Comparer avec autre département » place deux cascades côte à côte.

![Cascade SHAP de Paris pour la semaine 2024-W10](figures/ui_explicabilite.png)

## Cas usage

### Consulter le risque de Paris pour la semaine 2024-W10

1. Ouvrir Carte risque dans la navigation.
2. Dans Semaine, choisir 2024-W10.
3. Dans « Entrer dans un département », laisser ou choisir Paris, le code 75.
4. Lire le cartouche au-dessus de la carte.

Pour cette semaine, le modèle estime 1313,5 passages pour 100 000. L'intervalle à 90 % va de 974,3 à 1635,0. Sur l'échelle de cette carte, le niveau est indiqué comme chargé. Le taux le plus élevé de la semaine est en Seine-Saint-Denis, à 1607,1 pour 100 000. Paris n'est donc pas le département le plus élevé de 2024-W10. Le nombre 1313,5 est un taux départemental prédit, pas un nombre de patients.

### Comparer les départements 75 et 77

1. Ouvrir Évolution temporelle.
2. Choisir 75 Paris.
3. Régler Début au 01/01/2024 et Fin au 23/12/2024, lundis des semaines 2024-W01 et 2024-W52.
4. Repérer le niveau général du trait vert, qui est le taux observé, et les semaines où il monte.
5. Passer la liste Département à 77 Seine-et-Marne, sans changer les dates.
6. Comparer le niveau et les pics.

Sur l'année 2024, le taux observé moyen est de 1441,9 pour 100 000 à Paris et de 1530,3 en Seine-et-Marne. Le pic parisien est la semaine 2024-W46, à 2644,0. Le pic de Seine-et-Marne est la semaine 2024-W37, à 3354,3, plus haut et plus tôt. L'écart porte sur des semaines et des territoires, pas sur des personnes. Le trait violet, la prédiction, se lit de la même façon : on regarde s'il suit le trait vert et si la bande à 90 % couvre les pics.

### Analyser la tendance 2024 et repérer les pics

1. Rester sur Évolution temporelle, département 75 Paris.
2. Fixer Début au 01/01/2024 et Fin au 23/12/2024 pour couvrir l'année ISO entière.
3. Suivre le trait vert de gauche à droite.
4. Repérer les sommets, puis regarder si le trait violet les accompagne et si la bande bleue les contient.

À Paris, les trois semaines observées les plus hautes de 2024 sont 2024-W46 (2644,0), 2024-W47 (2594,5) et 2024-W37 (2582,1). Elles se lisent comme des pics d'activité des urgences pour asthme, en automne, pas comme une alerte individuelle. Le graphique de pollution situé sous la courbe permet de voir si PM2.5, NO2 ou O3 sont élevés les mêmes semaines. Une coïncidence de dates ne démontre pas à elle seule un effet.

### Comprendre une prédiction avec la pollution et la météo

1. Ouvrir Explicabilité SHAP.
2. Choisir 75 Paris et la semaine 2024-W10.
3. Lire la cascade de haut en bas : la valeur de base, puis chaque contribution, jusqu'à la prédiction.
4. Lire ensuite le texte d'interprétation, en particulier les lignes de NO2, d'humidité et de température.

Pour Paris en 2024-W10, la valeur de base est 7,23 et la prédiction 7,18, sur l'échelle log(taux + 1). Le taux d'asthme de la semaine précédente, à 1130,5 pour 100 000, tire la prédiction vers le bas de 0,119. Le NO2 de la semaine, à 26,8 µg/m³, au-dessus de la médiane, la pousse vers le haut de 0,010. L'humidité de trois semaines plus tôt, à 82,6 %, la pousse vers le haut de 0,008. La température de quatre semaines plus tôt vaut 9,8 °C et apparaît dans la cascade. Ces déplacements décrivent le modèle. Ils ne prouvent pas qu'une hausse de pollution ou de température a causé les passages aux urgences.

## Avertissements

PulmoAI est un outil de recherche.
Ce n'est pas un outil clinique et ce n'est pas un outil de diagnostic.
Les utilisateurs visés sont les chercheurs, les étudiants et les professionnels de santé publique.
Une prédiction ne remplace pas un avis médical.
Le bandeau d'avertissement de l'accueil le rappelle dès la première page.
Chaque chiffre est agrégé par département et par semaine.
Il ne décrit pas une personne, un patient ni un passage précis.
Les données sont des taux et non des effectifs.
L'unité est un nombre de passages pour asthme pour 100 000 passages toutes causes.
Un taux de 1000 signifie qu'environ un passage sur cent a un diagnostic d'asthme.
Il ne signifie pas 1000 cas pour 100 000 habitants.
La population du département est une autre variable, utilisée à côté du taux.
Lire un taux départemental comme le risque d'une personne expose à un biais écologique.
Ce biais écologique est une limitation du niveau géographique retenu.
La maille hebdomadaire est une autre limitation.
Elle efface ce qui se passe d'un jour à l'autre dans la même semaine.
L'ordre entre une exposition et un passage, au sein de la semaine, reste ambigu.
Les prédictions comportent des incertitudes statistiques.
L'intervalle à 90 % rend une partie de cette incertitude visible.
Une semaine peut sortir de l'intervalle sans que le modèle soit en panne.
L'erreur absolue moyenne sur le jeu de test est de 229,3 pour 100 000 passages.
Cette erreur est une moyenne : certaines semaines, surtout les pics, s'en écartent davantage.
La couverture affichée à l'accueil, 87,0 %, est la part des observations du test situées entre les quantiles 5 % et 95 %.
Elle n'est pas une garantie pour la prochaine semaine.
Le modèle d'apprentissage décrit des associations apprises sur le passé.
Une contribution SHAP n'est pas un effet causal de la pollution ou de la météo.
Les infections respiratoires aiguës utilisées sont régionales, recopiées sur les huit départements.
Il n'y a pas de donnée individuelle sur l'âge, le tabac ou les comorbidités.
La période affichée s'arrête à la dernière semaine publiée.
Une absence de mise à jour n'est pas une semaine sans asthme.
Le mode scénario de la carte applique les mêmes expositions à tous les départements.
Il sert à comparer, pas à annoncer le taux de la semaine réelle.

## Glossaire

**Taux pour 100 000 passages.** Nombre de passages aux urgences pour asthme, rapporté à 100 000 passages toutes causes, même département, même semaine, classe d'âge retenue. Ce n'est pas un taux pour 100 000 habitants.

**Intervalle de confiance à 90 %.** Dans l'application, cette expression désigne la bande affichée entre le quantile 5 % et le quantile 95 %, aussi appelée intervalle de prédiction à 90 %. Elle encadre le taux de la semaine. Elle ne mesure pas l'incertitude d'un coefficient.

**Valeurs SHAP.** Parts attribuées à chaque variable dans l'écart entre la valeur de base du modèle et la prédiction, sur l'échelle log(taux + 1).

**PM2.5.** Particules fines de diamètre inférieur à 2,5 micromètres, en moyenne hebdomadaire départementale, en µg/m³.

**NO2.** Dioxyde d'azote, même maille et même unité.

**O3.** Ozone, même maille et même unité.

**Département.** Un des huit départements d'Île-de-France : 75, 77, 78, 91, 92, 93, 94 et 95.

**Semaine ISO.** Semaine du calendrier ISO, notée AAAA-Www, du lundi au dimanche. 2024-W10 est la dixième semaine de 2024.

**XGBoost.** Modèle d'apprentissage par gradient boosting qui produit le taux prédit de l'application.

**DLNM.** Modèle à retards distribués non linéaires, estimé en R à côté de la prévision. Il sert à décrire l'association entre une hausse de pollution et le taux. Il n'est pas le modèle qui colore la carte.

**OSCOUR.** Réseau de surveillance des urgences de Santé publique France, source des taux d'asthme, diffusés sur la plateforme Odissé.

**Atmo.** Atmo France, cité sur l'accueil comme source des concentrations de polluants affichées à l'utilisateur.

**ERA5.** Réanalyse météorologique de Copernicus. Elle fournit la température et l'humidité de la semaine.

**Biais écologique.** Erreur qui consiste à conclure pour une personne à partir d'un chiffre calculé sur un département.

**Quantile.** Seuil qui sépare les prédictions. Les quantiles 5 % et 95 % forment les bornes de la bande à 90 %.

**Odissé.** Plateforme ouverte de Santé publique France où les taux OSCOUR sont publiés.

## FAQ

### Quelle période est couverte ?

Les séries vont de 2021 à 2026, de la semaine 2021-W01 à la semaine 2026-W49, soit 309 semaines publiées. Les retards du modèle commencent à être complets en 2021-W05.

### Quels territoires sont inclus ?

Les 8 départements d'Île-de-France : Paris, Seine-et-Marne, Yvelines, Essonne, Hauts-de-Seine, Seine-Saint-Denis, Val-de-Marne et Val-d'Oise.

### Quel modèle produit la prédiction ?

Le taux affiché sur la carte, l'évolution et l'explicabilité vient d'un modèle XGBoost. Un second travail, le DLNM, étudie les associations avec la pollution et n'est pas le moteur de ces pages.

### Quelle précision attendre ?

La précision est résumée par l'erreur absolue moyenne sur le jeu de test : 229,3 passages pour asthme pour 100 000 passages. L'accueil affiche aussi une couverture à 90 % de 87,0 %.

### D'où viennent les données ?

Les taux viennent de Santé publique France, réseau OSCOUR, via Odissé. Les concentrations citées sur l'accueil viennent d'Atmo France. La température et l'humidité viennent d'ERA5, la réanalyse Copernicus.

### Peut-on télécharger les données ?

Oui. La page d'évolution propose « Télécharger données CSV » pour le département et la période affichés. La carte propose « Télécharger carte PNG ».

### Les chiffres sont-ils en temps réel ?

Non. Les séries sont historiques. Une semaine n'est disponible qu'après la publication de la source. L'application ne surveille pas les urgences de la journée.

### Que signifie l'intervalle à 90 % ?

C'est la bande entre la prédiction du quantile 5 % et celle du quantile 95 %. Elle indique une plage plausible pour le taux de la semaine. Environ 87 % des semaines du test s'y trouvaient. Une semaine hors de la bande reste possible.

### Peut-on conclure pour une personne ?

Non. Les limites tiennent aux taux agrégés et au biais écologique. Un taux départemental ne dit rien du risque d'un habitant, d'un patient ou d'un passage en particulier.

### À qui écrire ?

L'adresse de contact indiquée pour ce guide est pulmoai@example.com. Le message peut décrire la page, le département et la semaine concernés.

## Contact support

Pour une question sur une page, un département ou une semaine, écrire à pulmoai@example.com. Indiquer la page ouverte, le code du département et la semaine ISO. L'application reste un outil de recherche : la réponse à un message ne constitue pas un avis médical.
