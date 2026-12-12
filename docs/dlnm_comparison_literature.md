# Comparaison des résultats DLNM de PulmoAI avec la littérature scientifique

Document du ticket PULMO-033. Il situe les multiplicateurs de taux de PulmoAI (tickets PULMO-029 et PULMO-030) par rapport aux risques relatifs publiés. Aucun nouveau calcul statistique n'est fait ici, sauf les écarts relatifs de la section 5. Références consultées le 12/12/2026.

## 1. Introduction

Pour +10 µg/m³, les effets combinés de PulmoAI sur le taux de passages aux urgences pour asthme en Île-de-France sont d'un ordre de grandeur supérieur à ceux de la littérature. PulmoAI trouve ×1,29 pour PM2.5 et ×1,34 pour NO2. Les méta-analyses sur l'asthme donnent entre ×1,01 et ×1,05. L'ozone sort même avec un effet protecteur (×0,90), alors que la littérature le trouve légèrement nocif. Ce document montre que l'écart tient surtout à la structure du modèle hebdomadaire, en premier lieu à la confusion saisonnière mise en évidence par PULMO-031, plus qu'à une particularité francilienne. Il en tire les conséquences pour l'usage des chiffres de PulmoAI.

## 2. Rappel de la méthodologie PulmoAI

- **Population et issue** : 8 départements d'Île-de-France (75, 77, 78, 91, 92, 93, 94, 95), tous âges. L'issue est le taux hebdomadaire de passages aux urgences pour asthme pour 100 000 passages toutes causes (Odissé, réseau OSCOUR®).
- **Période** : 2021-W01 à 2026-W49, soit 309 semaines par département. La période Covid (2021) est incluse et l'indicateur `periode_covid` n'est pas dans le modèle principal.
- **Exposition** : moyennes hebdomadaires départementales de PM2.5, NO2 et O3 (réanalyses CAMS).
- **Modèle** : DLNM gaussien sur log(taux + 1), un modèle par département et par polluant (monopolluant). Il comprend une cross-basis de la température, une spline de l'humidité, une spline du temps à 3 degrés de liberté par an, l'incidence des infections respiratoires, les vacances et les jours fériés. Les retards vont de 0 à 4 semaines.
- **Chiffre comparé** : multiplicateur cumulé sur 0 à 4 semaines pour +10 µg/m³, avec une exposition linéaire (PULMO-029). Les 8 départements sont combinés par une méta-analyse REML avec la correction de Knapp et Hartung (PULMO-030).
- **Cadre** : la méthode suit les DLNM de [Gasparrini 2010](https://doi.org/10.1002/sim.3940) (non lu en entier) et les recommandations sur les séries temporelles de [Bhaskaran 2013](https://doi.org/10.1093/ije/dyt092) (non lu en entier).

Résultats combinés de PULMO-030 : PM2.5 ×1,294 (IC 95 % 1,231 à 1,360), NO2 ×1,340 (1,250 à 1,438), O3 ×0,902 (0,887 à 0,917). L'hétérogénéité entre départements est faible (I² de 0 à 9 %).

## 3. Revue de la littérature

### 3.1 Asthme : urgences et hospitalisations

Les méta-analyses spécifiques de l'asthme convergent vers des effets faibles mais nets, de l'ordre de 1 à 5 % pour 10 µg/m³.

- **Méta-analyse de référence** : [Zheng 2015](https://doi.org/10.1371/journal.pone.0138146) a combiné 87 études (62 séries temporelles et 25 études cas-croisé) sur les urgences et hospitalisations pour asthme.
  - Risques relatifs par 10 µg/m³ : 1,023 pour PM2.5, 1,018 pour NO2 et 1,009 pour O3.
  - Les décalages utilisés sont courts, de 2 jours au plus.
  - L'hétérogénéité est forte, avec un I² de 83 à 88 %.
- **Études cas-croisé** : [Orellano 2017](https://doi.org/10.1371/journal.pone.0174050) a combiné 22 études et trouve des ordres de grandeur proches.
  - PM2.5 : rapport de cotes 1,028 par 10 µg/m³.
  - NO2 : 1,024 par 10 ppb, soit environ 19 µg/m³.
  - O3 : 1,032 par 10 ppb, soit environ 20 µg/m³.
- **Enfants** : chez les moins de 20 ans, [Lim 2016](https://doi.org/10.3961/jpmph.16.037) obtient un effet plus fort de PM2.5, 1,048 par 10 µg/m³ (26 études). Son hétérogénéité est très élevée, avec un I² de 96 %.
- **Revue pour l'OMS** : la mise à jour faite pour les lignes directrices de l'OMS, [Zheng 2021](https://doi.org/10.1016/j.envint.2021.106435) (non lu en entier), confirme ces ordres de grandeur sur 67 études. Elle donne 1,008 pour O3 (moyenne sur 8 h ou sur 24 h) et 1,014 pour NO2, avec une certitude jugée élevée.

### 3.2 Mortalité et hospitalisations respiratoires

Les effets de court terme sur la mortalité sont encore plus faibles.
- [Atkinson 2014](https://doi.org/10.1136/thoraxjnl-2013-204492), sur 110 séries temporelles, trouve pour 10 µg/m³ de PM2.5 :
  - +1,04 % de mortalité toutes causes ;
  - +1,51 % de mortalité respiratoire ;
  - +0,96 % d'hospitalisations respiratoires, ce dernier résultat n'étant pas significatif.
- La revue pour l'OMS de [Orellano 2020](https://doi.org/10.1016/j.envint.2020.105876) (non lu en entier) donne, pour la mortalité toutes causes, un risque relatif de 1,0065 pour PM2.5 et de 1,0072 pour NO2 (moyenne sur 24 h).

### 3.3 Références françaises : Programme de surveillance air et santé (PSAS) et EQIS-PA

- **PSAS** : le programme de Santé publique France publie les fonctions concentration-risque françaises. Pour le NO2, [Corso 2020](https://doi.org/10.3390/atmos11111198) a étudié 18 agglomérations françaises sur 2010 à 2014.
  - Il trouve +0,75 % de mortalité non accidentelle par 10 µg/m³, sur les retards de 0 à 1 jour.
  - Le modèle est un modèle de Poisson additif avec surdispersion.
  - La spline du temps compte au moins 3 degrés de liberté par an. Elle est choisie pour réduire l'autocorrélation partielle des résidus sur 30 jours.
- **EQIS-PA 2016-2019** : l'évaluation de Santé publique France est publiée dans [Adélaïde 2021](https://doi.org/10.3389/frsc.2021.643821) et dans le rapport de [Santé publique France 2021](https://www.santepubliquefrance.fr/determinants-de-sante/pollution-et-sante/air/documents/enquetes-etudes/impact-de-pollution-de-l-air-ambiant-sur-la-mortalite-en-france-metropolitaine.-reduction-en-lien-avec-le-confinement-du-printemps-2020-et-nouvelle).
  - Fonctions de long terme : risque relatif 1,15 (1,05 à 1,25) pour 10 µg/m³ de PM2.5, et 1,023 (1,008 à 1,037) pour le NO2.
  - Décès attribuables chaque année chez les 30 ans et plus : 39 541 pour PM2.5 et 6 790 pour NO2.
  - Le corrigendum de cet article ne modifie que des libellés.
- **Aphekom** : plus tôt, [Pascal 2013](https://doi.org/10.1016/j.scitotenv.2013.01.077) (non lu en entier) a évalué 25 villes européennes, dont des villes françaises. Respecter la valeur guide de l'OMS de l'époque (10 µg/m³ de PM2.5 en moyenne annuelle) y aurait évité environ 19 000 décès par an.

### 3.4 Cadres institutionnels : OMS et Agence européenne pour l'environnement

- **OMS** : les [lignes directrices 2021](https://iris.who.int/handle/10665/345329) (non lu en entier) ont abaissé les valeurs guides annuelles :
  - PM2.5 : de 10 à 5 µg/m³ ;
  - NO2 : de 40 à 10 µg/m³.
  Les revues de Zheng 2021 et Orellano 2020 ont été écrites pour cette mise à jour.
- **Agence européenne pour l'environnement** : son évaluation [2024](https://www.eea.europa.eu/en/analysis/publications/harm-to-human-health-from-air-pollution-2024) attribue en 2022, dans l'Union européenne, des décès aux dépassements des valeurs guides de l'OMS :
  - 239 000 à PM2.5 ;
  - 70 000 à l'ozone ;
  - 48 000 au NO2.
  Ces chiffres reposent sur les mêmes familles de fonctions concentration-risque de long terme.

## 4. Tableau comparatif

| Étude | Polluant | Population | Période | Maille temporelle | Modèle | Risque relatif pour 10 µg/m³ | IC 95 % |
|---|---|---|---|---|---|---|---|
| PulmoAI (PULMO-030) | PM2.5 | Île-de-France, 8 départements, tous âges, urgences asthme | 2021 à 2026 | Hebdomadaire, retards 0 à 4 sem. | DLNM gaussien sur log(taux), méta-analyse REML | 1,294 | 1,231 à 1,360 |
| PulmoAI (PULMO-030) | NO2 | Idem | 2021 à 2026 | Hebdomadaire, retards 0 à 4 sem. | Idem | 1,340 | 1,250 à 1,438 |
| PulmoAI (PULMO-030) | O3 | Idem | 2021 à 2026 | Hebdomadaire, retards 0 à 4 sem. | Idem | 0,902 | 0,887 à 0,917 |
| PulmoAI, sensibilité spline 6 ddl/an (PULMO-031) | PM2.5 | Idem | 2021 à 2026 | Hebdomadaire | Idem, spline du temps plus souple | 0,926 (médiane des 8 départements) | non combiné |
| PulmoAI, sensibilité spline 6 ddl/an (PULMO-031) | NO2 | Idem | 2021 à 2026 | Hebdomadaire | Idem | 1,052 (médiane des 8 départements) | non combiné |
| Zheng 2015 | PM2.5 | Monde, 37 études, tous âges, urgences et hospitalisations asthme | Études antérieures à 2015 | Journalière, retards ≤ 2 j | Méta-analyse à effets aléatoires de séries temporelles et cas-croisé | 1,023 | 1,015 à 1,031 |
| Zheng 2015 | NO2 | Monde, 66 études | Idem | Journalière | Idem | 1,018 | 1,014 à 1,022 |
| Zheng 2015 | O3 | Monde, 71 études | Idem | Journalière | Idem | 1,009 | 1,006 à 1,011 |
| Orellano 2017 | PM2.5 | Monde, 22 études cas-croisé, asthme | Études antérieures à 2017 | Journalière | Méta-analyse multiniveaux (rapport de cotes) | 1,028 | 1,009 à 1,047 |
| Lim 2016 | PM2.5 | Enfants de moins de 20 ans, 26 études, asthme | 1999 à 2016 | Journalière | Méta-analyse à effets aléatoires | 1,048 | 1,028 à 1,067 |
| Zheng 2021 (non lu en entier) | NO2 | Monde, 67 études, asthme | Études antérieures à 2021 | Journalière (24 h) | Méta-analyse à effets aléatoires | 1,014 | 1,008 à 1,020 |
| Zheng 2021 (non lu en entier) | O3 | Idem | Idem | Journalière (8 h ou 24 h) | Idem | 1,008 | 1,005 à 1,011 |
| Atkinson 2014 | PM2.5 | Monde, hospitalisations respiratoires | Études antérieures à 2014 | Journalière | Méta-analyse à deux niveaux de séries temporelles | 1,0096 | 0,9937 à 1,0258 |
| Orellano 2020 (non lu en entier) | PM2.5 | Monde, mortalité toutes causes | Études antérieures à 2020 | Journalière | Méta-analyse de séries temporelles | 1,0065 | 1,0044 à 1,0086 |
| Corso 2020 (PSAS) | NO2 | 18 agglomérations françaises, mortalité non accidentelle | 2010 à 2014 | Journalière, retards 0 à 1 j | Poisson additif surdispersé, spline du temps ≥ 3 ddl/an | 1,0075 | 1,0040 à 1,0110 |
| Adélaïde 2021 (EQIS-PA) | PM2.5 | France métropolitaine, 30 ans et plus, mortalité à long terme | 2016 à 2019 | Annuelle | Fonction de cohortes européennes | 1,15 | 1,05 à 1,25 |
| Adélaïde 2021 (EQIS-PA) | NO2 | Idem | 2016 à 2019 | Annuelle | Fonction COMEAP 2018 | 1,023 | 1,008 à 1,037 |

Les risques relatifs des études sont ceux qu'elles publient pour 10 µg/m³. Atkinson 2014 publie +0,96 % (de −0,63 à +2,58 %), converti ici en risque relatif. Les deux lignes de sensibilité de PulmoAI sont des médianes de modèles départementaux, sans méta-analyse.

## 5. Discussion des écarts

### 5.1 Écarts relatifs

L'écart relatif se lit de deux façons :
- sur le risque relatif, (RR PulmoAI − RR étude) / RR étude ;
- sur l'excès de risque, (RR PulmoAI − 1) / (RR étude − 1), soit combien de fois l'effet de PulmoAI dépasse celui de l'étude.

| Étude | Polluant | RR étude | RR PulmoAI | Écart relatif sur le RR | Rapport des excès de risque |
|---|---|---|---|---|---|
| Zheng 2015 | PM2.5 | 1,023 | 1,294 | +26,5 % | ×12,8 |
| Zheng 2015 | NO2 | 1,018 | 1,340 | +31,6 % | ×18,9 |
| Zheng 2015 | O3 | 1,009 | 0,902 | −10,6 % | signe opposé |
| Orellano 2017 | PM2.5 | 1,028 | 1,294 | +25,9 % | ×10,5 |
| Lim 2016 | PM2.5 | 1,048 | 1,294 | +23,5 % | ×6,1 |
| Zheng 2021 | NO2 | 1,014 | 1,340 | +32,1 % | ×24,3 |
| Zheng 2021 | O3 | 1,008 | 0,902 | −10,5 % | signe opposé |
| Atkinson 2014 | PM2.5 | 1,0096 | 1,294 | +28,2 % | ×30,6 |
| Orellano 2020 | PM2.5 | 1,0065 | 1,294 | +28,6 % | ×45,2 |
| Corso 2020 | NO2 | 1,0075 | 1,340 | +33,0 % | ×45,3 |
| Adélaïde 2021 | PM2.5 | 1,15 | 1,294 | +12,5 % | ×2,0 |
| Adélaïde 2021 | NO2 | 1,023 | 1,340 | +31,0 % | ×14,8 |

Face aux méta-analyses de court terme sur l'asthme, l'excès de risque de PulmoAI est 6 à 24 fois plus grand pour PM2.5 et NO2, et l'ozone change de signe. Les intervalles de confiance ne se recouvrent avec aucune méta-analyse de court terme : celui de PulmoAI pour PM2.5 commence à 1,231, alors que le plus haut des intervalles publiés sur l'asthme s'arrête à 1,067. Seule la fonction de long terme de l'EQIS-PA pour PM2.5 approche le chiffre de PulmoAI, mais elle mesure autre chose : la mortalité sur des années d'exposition, et non des passages aux urgences sur quelques semaines.

### 5.2 Causes méthodologiques

**Confusion saisonnière (cause principale).** C'est la seule cause dont l'effet a été mesuré sur les données de PulmoAI.
- **Ce que montre PULMO-031** : quand la spline du temps passe de 3 à 6 degrés de liberté par an, le multiplicateur médian passe de 1,32 à 0,93 pour PM2.5 et de 1,35 à 1,05 pour NO2. L'ozone remonte de 0,90 à 0,94.
- **Mécanisme** : PM2.5 et NO2 culminent en hiver, comme les épidémies virales et l'asthme, tandis que l'ozone culmine en été, quand l'asthme est bas.
- **Pourquoi la maille hebdomadaire aggrave le problème** :
  - Les études journalières contrôlent la saison à une échelle plus fine.
  - Elles exploitent surtout les variations d'un jour à l'autre, que la saison ne peut pas expliquer.
  - Une moyenne hebdomadaire efface ces variations et ne garde que les fluctuations lentes, plus confondues avec la saison. Les étés de canicule et d'ozone en sont un exemple.
- **Comparaison avec le PSAS** : Corso 2020 utilise aussi au moins 3 degrés de liberté par an, mais sur des données journalières, et choisit la souplesse de la spline pour réduire l'autocorrélation des résidus. PulmoAI garde une autocorrélation forte (PULMO-027).

**Modèle gaussien contre modèle de Poisson.** Cette cause explique peu l'écart.
- La littérature modélise des comptages journaliers avec un modèle de Poisson surdispersé et rapporte des risques relatifs.
- PulmoAI modélise le logarithme d'un taux avec un modèle gaussien et rapporte des multiplicateurs de taux.
- PULMO-032 montre que cette différence pèse peu : sur Paris, les familles quasi-binomiale et bêta donnent des effets à moins de 12 % du modèle gaussien, et l'écart avec la littérature reste entier.

**Dénominateur.** Le taux de PulmoAI rapporte les passages pour asthme à l'activité totale des urgences, pas à la population.
- **Sens du biais** : si un polluant augmente aussi les passages toutes causes, le dénominateur grossit et l'effet est plutôt sous-estimé. Cela ne peut pas expliquer un effet trop fort.
- **Ce que le dénominateur ajoute de saisonnier** : en hiver, l'activité des urgences est portée par les épidémies. Le dénominateur ajoute donc un motif saisonnier, qui s'ajoute à la confusion décrite plus haut.

**Inclusion de la période Covid.**
- La variante sans 2021 change les effets de 17 % en moyenne (PULMO-031). La période Covid n'explique donc pas un facteur 10.
- Elle réduit pourtant la comparabilité avec les études antérieures à 2020 : les recours aux urgences et les niveaux de pollution de 2021 sont atypiques.

**Géographie.** Une vulnérabilité propre à l'Île-de-France pourrait en théorie expliquer une partie de l'écart.
- **Rien n'indique un effet francilien plus fort** : les études françaises (Corso 2020, EQIS-PA) trouvent des effets du même ordre que les méta-analyses mondiales, et les 8 départements de PulmoAI sont très homogènes entre eux (I² ≤ 9 %).
- **Ce que suggère cette homogénéité** : un biais commun aux 8 séries, comme la saison ou les épidémies régionales, plutôt qu'une vraie différence de vulnérabilité.

### 5.3 Cohérence des ordres de grandeur

Les effets combinés de PulmoAI ne sont pas compatibles avec la littérature pour PM2.5, NO2 et O3. Ils ne doivent pas être présentés comme des estimations causales.

Deux éléments vont dans le bon sens :
- la variante à 6 degrés de liberté par an donne pour le NO2 un multiplicateur médian de 1,05, du même ordre que Lim 2016 et à peine au-dessus de Zheng 2015 ;
- le modèle multipolluant ramène PM2.5 à 1,06.

Ces deux chiffres rapprochent PulmoAI de la littérature. Ce ne sont toutefois que des médianes de sensibilité, sans méta-analyse ni intervalle de confiance.

## 6. Limites

- **Comparaison approximative** : les maillages (semaine contre jour), les issues (taux d'urgences contre comptages, mortalité) et les mesures d'effet (multiplicateur de taux, risque relatif, rapport de cotes) diffèrent. Un écart relatif entre ces quantités ne vaut que pour les ordres de grandeur.
- **Lecture partielle de trois sources** : Zheng 2021, Orellano 2020 et Pascal 2013 n'ont été lus que par leur résumé ; leurs chiffres sont ceux du résumé. Les lignes directrices de l'OMS n'ont pas été relues en entier.
- **Hétérogénéité des méta-analyses citées** : elle est forte (I² de 69 à 96 %). Leurs effets combinés sont des moyennes sur des contextes variés.
- **Unités** : Orellano 2017 exprime NO2 et O3 en ppb. Ses chiffres pour ces deux polluants ne figurent donc pas dans le tableau, faute de conversion exacte.
- **Fonctions de long terme** : celles de l'EQIS-PA et de l'Agence européenne pour l'environnement ne sont pas des effets de court terme. Elles ne figurent dans le tableau que pour situer les ordres de grandeur.

## 7. Conclusion

Les multiplicateurs combinés de PulmoAI (PULMO-030) dépassent de 6 à 45 fois l'excès de risque publié pour PM2.5 et NO2, et l'ozone change de signe. La cause principale est identifiée et mesurée : la confusion saisonnière, que la spline du temps à 3 degrés de liberté par an ne contrôle pas assez sur des données hebdomadaires (PULMO-031). Le choix de la famille de distribution n'y est pour presque rien (PULMO-032). Le dénominateur, la période Covid et la géographie n'expliquent pas un tel écart.

Recommandations :
- présenter les effets de PulmoAI comme des associations descriptives, non causales ;
- donner la variante à spline du temps plus souple et le modèle multipolluant à côté des effets principaux ;
- utiliser les fonctions concentration-risque publiées (Zheng 2015, Zheng 2021, PSAS) pour toute estimation d'impact sanitaire.

Le rapport scientifique complet (ticket suivant) devra reprendre ce constat.

## 8. Références

Format Vancouver. Date de consultation de toutes les adresses : 12/12/2026.

1. Zheng XY, Ding H, Jiang LN, Chen SW, Zheng JP, Qiu M, et al. Association between air pollutants and asthma emergency room visits and hospital admissions in time series studies: a systematic review and meta-analysis. PLoS One. 2015;10(9):e0138146. https://doi.org/10.1371/journal.pone.0138146 (consulté le 12/12/2026).
2. Orellano P, Quaranta N, Reynoso J, Balbi B, Vasquez J. Effect of outdoor air pollution on asthma exacerbations in children and adults: systematic review and multilevel meta-analysis. PLoS One. 2017;12(3):e0174050. https://doi.org/10.1371/journal.pone.0174050 (consulté le 12/12/2026).
3. Lim H, Kwon HJ, Lim JA, Choi JH, Ha M, Hwang SS, et al. Short-term effect of fine particulate matter on children's hospital admissions and emergency department visits for asthma: a systematic review and meta-analysis. J Prev Med Public Health. 2016;49(4):205-19. https://doi.org/10.3961/jpmph.16.037 (consulté le 12/12/2026).
4. Zheng XY, Orellano P, Lin HL, Jiang M, Guan WJ. Short-term exposure to ozone, nitrogen dioxide, and sulphur dioxide and emergency department visits and hospital admissions due to asthma: a systematic review and meta-analysis. Environ Int. 2021;150:106435. https://doi.org/10.1016/j.envint.2021.106435 (consulté le 12/12/2026 ; résumé seulement).
5. Atkinson RW, Kang S, Anderson HR, Mills IC, Walton HA. Epidemiological time series studies of PM2.5 and daily mortality and hospital admissions: a systematic review and meta-analysis. Thorax. 2014;69(7):660-5. https://doi.org/10.1136/thoraxjnl-2013-204492 (consulté le 12/12/2026).
6. Orellano P, Reynoso J, Quaranta N, Bardach A, Ciapponi A. Short-term exposure to particulate matter (PM10 and PM2.5), nitrogen dioxide (NO2), and ozone (O3) and all-cause and cause-specific mortality: systematic review and meta-analysis. Environ Int. 2020;142:105876. https://doi.org/10.1016/j.envint.2020.105876 (consulté le 12/12/2026 ; résumé seulement).
7. Corso M, Blanchard M, Medina S, Wagner V. Short-term associations of nitrogen dioxide (NO2) on mortality in 18 French cities, 2010-2014. Atmosphere. 2020;11(11):1198. https://doi.org/10.3390/atmos11111198 (consulté le 12/12/2026).
8. Adélaïde L, Medina S, Wagner V, de Crouy-Chanel P, Real E, Colette A, et al. Covid-19 lockdown in spring 2020 in France provided unexpected opportunity to assess health impacts of falls in air pollution. Front Sustain Cities. 2021;3:643821. https://doi.org/10.3389/frsc.2021.643821 (consulté le 12/12/2026 ; corrigendum : https://doi.org/10.3389/frsc.2022.940436).
9. Santé publique France. Impact de pollution de l'air ambiant sur la mortalité en France métropolitaine. Réduction en lien avec le confinement du printemps 2020 et nouvelles données sur le poids total pour la période 2016-2019. Saint-Maurice : Santé publique France ; 2021. 64 p. https://www.santepubliquefrance.fr/determinants-de-sante/pollution-et-sante/air/documents/enquetes-etudes/impact-de-pollution-de-l-air-ambiant-sur-la-mortalite-en-france-metropolitaine.-reduction-en-lien-avec-le-confinement-du-printemps-2020-et-nouvelle (consulté le 12/12/2026).
10. Santé publique France. Pollution atmosphérique : évaluations quantitatives d'impact sur la santé (EQIS-PA) et Programme de surveillance air et santé (PSAS). https://www.santepubliquefrance.fr/air/pollution-atmospherique-evaluations-quantitatives-dimpact-sur-la-sante-eqis-pa (consulté le 12/12/2026).
11. Pascal M, Corso M, Chanel O, Declercq C, Badaloni C, Cesaroni G, et al. Assessing the public health impacts of urban air pollution in 25 European cities: results of the Aphekom project. Sci Total Environ. 2013;449:390-400. https://doi.org/10.1016/j.scitotenv.2013.01.077 (consulté le 12/12/2026 ; résumé seulement).
12. World Health Organization. WHO global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide. Geneva: WHO; 2021. ISBN 9789240034228. https://iris.who.int/handle/10665/345329 (consulté le 12/12/2026).
13. European Environment Agency. Harm to human health from air pollution in Europe: burden of disease status, 2024. Copenhagen: EEA; 2024. https://www.eea.europa.eu/en/analysis/publications/harm-to-human-health-from-air-pollution-2024 (consulté le 12/12/2026).
14. Gasparrini A, Armstrong B, Kenward MG. Distributed lag non-linear models. Stat Med. 2010;29(21):2224-34. https://doi.org/10.1002/sim.3940 (consulté le 12/12/2026).
15. Bhaskaran K, Gasparrini A, Hajat S, Smeeth L, Armstrong B. Time series regression studies in environmental epidemiology. Int J Epidemiol. 2013;42(4):1187-95. https://doi.org/10.1093/ije/dyt092 (consulté le 12/12/2026).
