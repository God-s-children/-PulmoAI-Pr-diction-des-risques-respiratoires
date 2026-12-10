# Cadrage du projet PulmoAI

## Date
9 décembre 2026, révisé le 10 décembre 2026

## 1. Problème

### 1.1 Contexte

La pollution de l'air est un enjeu majeur de santé publique en France. Selon Santé publique France (étude EQIS-PA 2016-2019), l'exposition chronique aux PM2,5 et NO2 est responsable de 12 à 20 % des nouveaux cas de maladies respiratoires chez l'enfant et de 7 à 13 % chez l'adulte chaque année. Les pathologies concernées incluent l'asthme, la bronchopneumopathie chronique obstructive (BPCO), les pneumopathies et les infections aiguës des voies respiratoires inférieures.

Les décideurs de santé publique (ARS, collectivités, AASQA, chercheurs) disposent de données environnementales (pollution, météo, pollens) et de données sanitaires agrégées (passages aux urgences, hospitalisations), mais manquent d'outils permettant de croiser ces informations pour :

1. Quantifier les variations du risque respiratoire dans le temps et l'espace
2. Identifier les territoires et les périodes à risque élevé
3. Anticiper les pics de recours aux soins en fonction des conditions environnementales
4. Estimer l'incertitude associée aux prédictions

Les solutions existantes (Meersens, Urban'Air de NUMTECH, Istya) se concentrent principalement sur la prévision de pollution ou sur des scores de risque individuels, avec peu de transparence sur les méthodes statistiques et l'incertitude. Aucune solution française libre et ouverte ne propose une approche scientifiquement validée combinant données agrégées, modèles explicables et quantification de l'incertitude territoriale.

---

### 1.2 Positionnement de PulmoAI

**PulmoAI** est une plateforme d'analyse prédictive des risques respiratoires à l'échelle territoriale, croisant données environnementales et sanitaires agrégées, destinée aux organismes de santé publique, chercheurs et collectivités.

**Ce que fait PulmoAI :**
- Analyse les **corrélations** (et non la causalité) entre exposition environnementale (pollution, météo, pollens) et indicateurs sanitaires agrégés (passages aux urgences, hospitalisations)
- Produit des **estimations de risque territorial** (par département ou région) accompagnées de leur **incertitude**
- Fournit des **cartes de risque** et des **indicateurs de surveillance** pour aider à la décision
- Exploite des modèles de machine learning **explicables** (SHAP) et des méthodes statistiques validées (DLNM)
- Repose sur des données ouvertes et publiées, avec une documentation scientifique transparente

**Ce que PulmoAI ne fait PAS :**
- **Pas un outil de diagnostic individuel** : PulmoAI travaille sur des données agrégées, pas sur des patients individuels
- **Pas un dispositif médical** : ne remplace pas l'avis d'un professionnel de santé
- **Pas un outil de prédiction causale** : les associations identifiées ne prouvent pas la causalité (risque de confusion résiduelle)
- **Pas un système d'alerte en temps réel** : latence de quelques jours liée à la disponibilité des données

---

## 2. Utilisateurs cibles

### 2.1 Utilisateurs principaux

1. **Agences Régionales de Santé (ARS)**
   - Besoin : surveiller les variations du risque respiratoire sur leur territoire, anticiper les pics de recours aux soins, évaluer l'impact de mesures de réduction de pollution
   - Niveau d'expertise : moyen à élevé en santé publique, faible en data science

2. **Associations Agréées de Surveillance de la Qualité de l'Air (AASQA)**
   - Besoin : intégrer des indicateurs sanitaires dans leurs bulletins, valoriser leurs données de pollution auprès des décideurs
   - Niveau d'expertise : élevé en qualité de l'air, moyen en épidémiologie

3. **Observatoires Régionaux de Santé (ORS)**
   - Besoin : produire des études d'évaluation quantitative d'impact sur la santé (EQIS), alimenter les diagnostics territoriaux
   - Niveau d'expertise : élevé en épidémiologie, moyen en modélisation

4. **Chercheurs en épidémiologie et santé environnementale**
   - Besoin : accéder à des données croisées, tester des hypothèses, publier des résultats scientifiques
   - Niveau d'expertise : élevé

---

### 2.2 Utilisateurs secondaires

1. **Collectivités territoriales (Régions, Départements, Métropoles)**
   - Besoin : intégrer les risques sanitaires dans les plans climat-air-énergie territoriaux (PCAET), les plans de mobilité, les projets d'aménagement
   - Niveau d'expertise : faible à moyen

2. **Santé publique France**
   - Besoin : mutualiser les outils d'analyse, homogénéiser les méthodes d'EQIS régionales
   - Niveau d'expertise : élevé

---

## 3. Périmètre du MVP (Minimum Viable Product)

### 3.1 Périmètre fonctionnel

**Région pilote :** **Île-de-France** (8 départements : 75, 77, 78, 91, 92, 93, 94, 95)

**Période couverte :** 2020-2026 (au moins 4 ans d'historique pour apprentissage et validation)

**Note sur la période Covid :** Les années 2020 et 2021 ont connu des perturbations majeures des recours aux urgences et de la pollution atmosphérique (confinements, télétravail, réduction du trafic). Une variable indicatrice « période Covid » (années ISO 2020 et 2021) est utilisée dans les modèles d'apprentissage automatique et dans les analyses de sensibilité du DLNM ; elle n'entre pas dans le modèle DLNM principal, où elle serait presque colinéaire à la spline du temps. Une analyse sans ces deux années est également réalisée.

**Indicateur sanitaire principal :**
- **Passages aux urgences pour asthme** (source : OSCOUR via Odissé)
- **Maille retenue MVP : département × semaine** (taux pour 100 000 passages, données ouvertes Odissé hebdomadaires)
- **Justification :** Données open data disponibles uniquement en taux hebdomadaires (pas d'effectifs absolus). Maille quotidienne envisagée POST-MVP si accès données conventionnées SPF.
- Population : toutes classes d'âge confondues (possibilité de stratifier par âge en phase 2)
- **Secret statistique :** Odissé applique règle <11 effectifs (valeurs masquées ou nulles), traitement adapté (voir PULMO-008)

**Variables environnementales :**

**Pollution (3 polluants prioritaires selon PSAS) :**
- PM2,5 (particules fines < 2,5 µm)
- NO2 (dioxyde d'azote)
- O3 (ozone)
- Source : à confirmer au ticket PULMO-009 (Atmo Data, Geod'air ou Airparif pour l'historique, ou réanalyse européenne CAMS), après vérification que la source fournit bien des concentrations et non seulement des indices
- Maille : département × semaine (moyenne hebdomadaire des concentrations journalières)

**Météo (2 variables de confusion) :**
- Température moyenne (°C)
- Humidité relative (%), calculée à partir de la température du point de rosée
- Source : ERA5 (Copernicus CDS)
- Maille : département × semaine (valeurs horaires agrégées, moyenne pondérée par la surface des mailles)

**Variables de confusion :**
- **Syndromes grippaux** (IRA) : Réseau Sentinelles (hebdomadaire, régional → départemental par proxy)
- **Vacances scolaires** : zones A, B, C (data.gouv.fr)
- **Jours fériés** : calendrier national
- **Période Covid** : variable binaire (années ISO 2020 et 2021 = 1, sinon 0)
- **Pollens** : concentrations modélisées (Copernicus CAMS ou équivalent, ticket PULMO-077), intégrées au modèle principal si moins de 10 % de valeurs manquent, sinon en analyse de sensibilité

**Fonctionnalités MVP :**

1. **Consultation des données**
   - Visualisation des séries temporelles par département : pollution, météo, passages aux urgences pour asthme (granularité hebdomadaire)
   - Export CSV des données croisées

2. **Analyse exploratoire**
   - Qualité des données (valeurs manquantes, valeurs aberrantes, valeurs masquées par le secret statistique)
   - Corrélations croisées exposition-santé avec retards (CCF, retards de 0 à 4 semaines)
   - Évolutions temporelles (tendances, saisonnalité, impact Covid)
   - Colinéarité des polluants (VIF)
   - Comparaisons inter-départements

3. **Modèle statistique DLNM (validation scientifique)**
   - Estimation des effets retardés non linéaires de la pollution (PM2,5, NO2, O3) sur l'asthme
   - Cross-basis (spline naturelle pour l'exposition × polynôme de degré 2 pour le retard, retards de 0 à 4 semaines, choix final par AIC)
   - Contrôle : température, humidité, tendance et saisonnalité (spline naturelle du temps, 3 degrés de liberté par an par défaut), infections respiratoires aiguës, pollens, vacances, jours fériés ; période Covid en analyse de sensibilité
   - Résultats : courbes exposition-réponse, multiplicateurs de taux cumulés pour 10 µg/m³ avec intervalles de confiance, méta-analyse des 8 départements, comparaison avec la littérature PSAS et EQIS-PA

4. **Modèle prédictif ML**
   - Prévision à une semaine du taux de passages aux urgences pour asthme (pour 100 000 passages) en fonction des conditions environnementales
   - Modèle : XGBoost avec retards de 0 à 4 semaines pour la pollution et la météo et retards du taux des semaines précédentes, comparé à une prévision naïve et à un modèle linéaire généralisé
   - Validation temporelle (train/test split chronologique) **ET validation spatiale** (leave-one-department-out)
   - Métriques : RMSE, MAE, R², MAPE

5. **Explicabilité**
   - Importance des variables (feature importance)
   - SHAP values : contribution de chaque variable à la prédiction pour un département et une semaine donnés (description du modèle, et non preuve d'un effet causal)
   - Visualisations SHAP : summary plot, waterfall plot, dependence plots

6. **Incertitude**
   - Intervalles de prédiction : quantile regression (XGBoost, quantiles 5 %, 50 %, 95 %) **ET** conformal prediction avec un jeu de calibration temporel (comparaison)
   - Évaluation de la couverture réelle des intervalles (objectif : 90 % des observations dans [Q5, Q95])
   - Affichage des prédictions avec intervalles [5 %, 95 %]

7. **Tableau de bord web**
   - Carte de l'Île-de-France avec niveau de risque par département (semaine sélectionnée), avec un mode scénario clairement signalé
   - Graphiques d'évolution temporelle par département (observations vs prédictions avec intervalles)
   - Indicateurs clés : taux de passages aux urgences observés et prédits, erreur de prédiction, couverture des intervalles
   - Hébergement gratuit sur Streamlit Community Cloud (aucun serveur payant)
   - Avertissement : « Corrélation ≠ causalité, estimations avec incertitude, pas un dispositif médical »

---

### 3.2 Hors périmètre MVP (phases 2 et suivantes)

1. **Extension géographique**
   - Autres régions de France métropolitaine
   - Modèles multi-régions avec effets spatiaux

2. **Extension temporelle**
   - Prévisions J+1, J+7 (avec prévisions pollution CAMS)

3. **Autres indicateurs sanitaires**
   - BPCO, pneumopathies, infections respiratoires aiguës
   - Hospitalisations (au lieu de passages aux urgences uniquement)
   - Mortalité respiratoire

4. **Autres variables environnementales**
   - Pollens détaillés par espèce et indices polliniques (le MVP utilise une concentration totale, ticket PULMO-077)
   - Autres polluants (SO2, CO, PM10)
   - Vagues de chaleur (nombre de jours > seuil)

5. **Modèles avancés**
   - Modèles spatio-temporels (BYM, CAR)
   - Approches DLNM (Distributed Lag Non-linear Models) pour capture des effets retardés non linéaires
   - Deep Learning (LSTM, Transformers) pour séries temporelles

6. **Fonctionnalités avancées**
   - Scénarios prospectifs (simulation d'amélioration de la qualité de l'air)
   - Évaluation d'impact sanitaire (EQIS) automatisée
   - API publique pour intégration dans outils tiers (tickets PULMO-048 à PULMO-051, qui demanderont un hébergement d'API)

---

## 4. Risques et limites

### 4.1 Risques techniques

| Risque | Probabilité | Impact | Atténuation |
|--------|-------------|--------|-------------|
| **Qualité des données sanitaires** : codage CIM-10 variable dans OSCOUR | Moyenne | Élevé | Validation croisée avec données SOS Médecins, analyse de sensibilité, exclusion de départements avec couverture < 80 % |
| **Manque d'historique pollution** : Atmo Data API limité à 1 an | Élevée | Moyen | Téléchargement initial via Geod'air ou AASQA régionales (Airparif pour IDF) |
| **Résolution spatiale météo insuffisante** : ERA5 ~30 km | Moyenne | Faible | Validation avec données stations Météo-France, agrégation départementale acceptable pour MVP |
| **Rupture de série pollens** : RNSA → Atmo France en 2025 | Élevée | Faible | Utiliser des concentrations modélisées homogènes (CAMS) si elles couvrent la période (ticket PULMO-077), sinon limiter le pollen à une analyse de sensibilité |
| **Latence des données** : 2-5 jours pour données récentes | Élevée | Faible | Accepter la latence pour le MVP (pas de temps réel strict), afficher date de dernière mise à jour |

---

### 4.2 Risques méthodologiques

| Risque | Probabilité | Impact | Atténuation |
|--------|-------------|--------|-------------|
| **Confusion résiduelle** : facteurs non observés (fumée de feux, travaux, événements locaux) | Élevée | Élevé | Avertissement explicite dans la documentation : corrélation ≠ causalité, usage de modèles statistiques robustes (DLNM) pour validation |
| **Sur-ajustement** : modèles ML complexes avec peu de données | Moyenne | Moyen | Validation temporelle stricte, régularisation (early stopping, L2), cross-validation spatiale (région exclue) en phase 2 |
| **Faible signal dans certains départements** : effectifs sanitaires faibles en zone rurale | Moyenne | Moyen | Restreindre le MVP à l'Île-de-France (forte population), avertissement pour départements ruraux en phase 2 |
| **Non-stationnarité** : changements de pratiques de codage, évolution du système de soins, pandémie Covid-19 | Élevée | Élevé | Modélisation de tendances temporelles, analyse de ruptures, exclusion ou contrôle de la période Covid si biais majeur |

---

### 4.3 Risques organisationnels

| Risque | Probabilité | Impact | Atténuation |
|--------|-------------|--------|-------------|
| **Développement solitaire** : pas de revue de code externe, risque d'erreurs | Élevée | Moyen | Tests unitaires exhaustifs, documentation du code, utilisation de bibliothèques validées, publication en open source pour revue communautaire |
| **Manque de validation externe** : pas de collaboration avec épidémiologistes | Moyenne | Élevé | Comparaison des résultats avec littérature PSAS, DLNM de référence, sollicitation de retours d'experts (ORS, ARS, chercheurs) après publication MVP |
| **Absence de budget** : hébergement, stockage, CI/CD | Certaine | Moyen | Pile entièrement gratuite : Streamlit Community Cloud, DuckDB embarquée, GitHub Actions, UptimeRobot ; aucun serveur ni nom de domaine payant |
| **Limites des offres gratuites** : environ 1 Go de mémoire, mise en veille, une seule application privée, minutes de calcul limitées sur dépôt privé, conditions modifiables | Moyenne | Moyen | Budget mémoire mesuré, artefacts légers, workflows courts, couche de services portable vers un autre hébergeur ou une API |

---

## 5. Éthique et RGPD

### 5.1 Respect du RGPD et protection des données agrégées

**Principe fondamental : PulmoAI ne traite aucune donnée individuelle identifiable.**

Toutes les sources de données sont **agrégées** :
- Passages aux urgences : taux hebdomadaires par département et classe d'âge (OSCOUR via Odissé)
- Syndromes grippaux : incidences par région, semaine (Sentinelles)
- Pollution, météo, pollens : mesures ou modèles environnementaux (sans lien avec des personnes)

**Risque résiduel : réidentification indirecte par petits effectifs**

Bien que les données soient agrégées, les comptages faibles (moins de 11 passages pour asthme par semaine et par département, seuil appliqué par Santé publique France) peuvent, par recoupement avec d'autres informations publiques (localisation, classe d'âge), permettre une réidentification indirecte. Ce risque est reconnu par les bonnes pratiques de diffusion de données de santé publique.

**Mesures de protection appliquées :**
- **Secret statistique** : les effectifs inférieurs à 11 sont masqués en amont par Odissé ; les valeurs masquées sont quantifiées et traitées selon une règle documentée (ticket PULMO-008), sans tentative de reconstitution
- **Respect des conditions de réutilisation** : les licences des sources (Licence Ouverte, ODbL) imposent de ne pas réidentifier les personnes, et PulmoAI s'engage à respecter ces conditions
- Pas de croisement avec bases nominatives
- Pas de désagrégation spatiale ou temporelle au-delà de la maille proposée (département × semaine)
- Les données obtenues par convention (après le MVP) restent dans un environnement sécurisé et ne sont jamais déployées sur l'hébergement public

**Positionnement RGPD :**  
Sous réserve du respect de la règle de suppression des petites cellules, PulmoAI traite des données **suffisamment agrégées** pour ne pas être considérées comme des données à caractère personnel au sens du RGPD (considérant 26 du RGPD : « Les données anonymes sont des informations ne concernant pas une personne physique identifiée ou identifiable »). Cependant, la vigilance reste de mise, et toute diffusion publique sera soumise à validation par un expert en protection des données.

---

### 5.2 Éthique de l'usage

**Principes :**

1. **Transparence :**
   - Méthodologie publiée et documentée (code open source, documentation scientifique)
   - Limites clairement affichées (corrélation ≠ causalité, incertitude)

2. **Non-malveillance :**
   - Pas de désignation de "zones à risque" stigmatisantes sans contexte (toujours accompagner les cartes de risque d'explications sur les déterminants)
   - Pas de communication directe vers le grand public (cible : professionnels de santé publique)

3. **Bénéfice collectif :**
   - Objectif : réduire l'exposition à la pollution et protéger la santé respiratoire
   - Aide à la décision pour les politiques publiques

4. **Équité :**
   - Données nationales : pas de biais géographique introduit par l'outil (mais biais possibles dans les sources elles-mêmes : couverture OSCOUR hétérogène)
   - Accessibilité de l'outil (interface web simple, exports CSV)

**Recommandations :**
- Validation scientifique externe avant diffusion large (publication, retours d'experts)
- Charte d'usage : interdiction d'usage pour discrimination (assurances, employeurs), réservé aux usages de santé publique et recherche

---

## 6. Indicateurs de réussite mesurables

### 6.1 Indicateurs techniques (MVP)

| Indicateur | Cible MVP | Mesure |
|------------|-----------|--------|
| **Couverture temporelle** | 2020-2026 (≥ 4 ans) | Nombre de semaines avec données complètes (pollution, météo, santé) / nombre de semaines théoriques |
| **Couverture géographique** | 8 départements IDF | Nombre de départements avec ≥ 80 % de semaines complètes |
| **Performance prédictive (MAE)** | Gain d'au moins 10 % par rapport à la meilleure référence (prévision naïve ou modèle linéaire généralisé) | MAE sur le jeu de test 2025-2026, sur l'échelle du taux |
| **Performance prédictive (RMSE)** | ≤ 20 % du taux moyen hebdomadaire de passages pour asthme | RMSE sur le jeu de test 2025-2026 |
| **Performance prédictive (R²)** | ≥ 0,50 | R² sur ensemble de test |
| **Explicabilité** | 100 % des prédictions | Toutes les prédictions accompagnées de SHAP values |
| **Incertitude** | 100 % des prédictions, couverture proche de 90 % | Intervalles [5 %, 95 %] et couverture mesurée sur le jeu de test |
| **Tests unitaires** | ≥ 80 % de couverture | Coverage des fonctions critiques (ingestion, feature engineering, modèle) |

---

### 6.2 Indicateurs d'usage (post-MVP)

| Indicateur | Cible 6 mois post-MVP | Mesure |
|------------|------------------------|--------|
| **Nombre d'utilisateurs actifs** | ≥ 10 | Nombre d'utilisateurs uniques par mois (analytics web) |
| **Nombre de consultations de cartes de risque** | ≥ 50/mois | Nombre de pages vues par mois |
| **Nombre d'exports de données** | ≥ 20/mois | Nombre de téléchargements CSV par mois |
| **Retours d'experts** | ≥ 3 retours qualitatifs | Contacts d'ARS, ORS, AASQA, chercheurs (formulaire de feedback) |
| **Publications scientifiques** | ≥ 1 article soumis | Communication congrès ou article dans revue à comité de lecture |

---

### 6.3 Indicateurs d'impact (long terme, > 1 an)

| Indicateur | Cible 2 ans | Mesure |
|------------|-------------|--------|
| **Extension géographique** | ≥ 3 régions | Nombre de régions couvertes (au-delà de l'Île-de-France) |
| **Extension multi-indicateurs** | ≥ 2 indicateurs sanitaires | Nombre d'indicateurs sanitaires intégrés (asthme, BPCO, pneumopathies) |
| **Collaborations institutionnelles** | ≥ 2 partenariats | Nombre de conventions ou collaborations formalisées (ARS, ORS, AASQA, Santé publique France) |
| **Contributions open source** | ≥ 5 contributeurs externes | Nombre de contributeurs GitHub (hors développeur principal) |
| **Réutilisations** | ≥ 3 projets dérivés | Nombre de projets réutilisant le code ou les données (GitHub forks, citations) |

---

## 7. Synthèse

**PulmoAI** est un projet **faisable** et **pertinent** pour combler un manque d'outils ouverts, transparents et scientifiquement validés d'analyse prédictive des risques respiratoires à l'échelle territoriale en France.

**Atouts :**
- Données ouvertes et accessibles (licences libres)
- Méthodologie validée (DLNM, gradient boosting, SHAP)
- Cible claire (organismes de santé publique, chercheurs, collectivités)
- Pas d'enjeu RGPD (données agrégées uniquement)

**Limites assumées :**
- Corrélation, pas causalité
- Incertitude résiduelle liée aux données et aux modèles
- Développement solitaire initial (besoin de validation externe)

**Stratégie MVP :**
- Périmètre restreint (Île-de-France, asthme, 3 polluants, pollens, 2 variables météo)
- Validation temporelle rigoureuse
- Documentation transparente des limites

**Pérennité :**
- Code open source (licence MIT ou GPL)
- Architecture modulaire et extensible
- Hébergement et outillage gratuits pour le MVP (0 €)
- Publication scientifique pour visibilité et crédibilité

---

**Auteur :** Agent IA PulmoAI  
**Date :** 9 décembre 2026, révisé le 10 décembre 2026  
**Version :** 1.1
