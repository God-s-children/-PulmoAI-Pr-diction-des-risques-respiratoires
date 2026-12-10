# Étude des sources de données pour PulmoAI

## Date
9 décembre 2026

## Objectif du document
Recenser et qualifier les sources de données disponibles pour développer une plateforme d'analyse prédictive des risques respiratoires croisant données environnementales et sanitaires agrégées en France.

---

## 1. Données sanitaires

### 1.1 Santé publique France – Odissé et OSCOUR

**URL vérifiée :** https://odisse.santepubliquefrance.fr/

**Accès :**
- Plateforme Odissé avec API REST publique
- API v2.1 : https://odisse.santepubliquefrance.fr/api-console/explore/v2.1/
- Données OSCOUR (passages aux urgences) agrégées par jour et territoire

**Format :**
- JSON et CSV via API
- Exports téléchargeables

**Maille spatiale :**
- Nationale, régionale, départementale

**Maille temporelle :**
- **Open data Odissé : Semaine** (taux pour 100 000 passages, source : https://odisse.santepubliquefrance.fr/explore/assets/asthme-passages-aux-urgences-et-actes-sos-medecins-dep/)
- **Données conventionnées SurSaUD : Jour** (effectifs absolus, accès sur convention avec SPF, non open data)

**Indicateurs disponibles :**
- Asthme : passages aux urgences et actes SOS Médecins
- Pneumopathies et infections aiguës des voies respiratoires inférieures (hors grippe)
- BPCO (bronchopneumopathie chronique obstructive)
- Causes respiratoires générales

**Historique :**
- OSCOUR : données depuis 2004
- Couverture nationale : 93,3 % des passages aux urgences en 2021 (source : https://www.santepubliquefrance.fr/surveillance-syndromique-sursaudr/reseau-oscourr - page mise à jour le 25 novembre 2021)
- Île-de-France : 85,6 % en 2021 (source : même page)
- Martinique non couverte

**Licence :**
- Licence Ouverte / Open Licence (Etalab)

**Fréquence de mise à jour :**
- Hebdomadaire (open data Odissé, nouvelles semaines ajoutées régulièrement)

**Limites :**
- **Open data : taux agrégés uniquement** (pas d'effectifs absolus ni données individuelles)
- **Maille hebdomadaire** en open data (quotidien nécessite convention SPF)
- Certains départements avec couverture < 100 %
- Dépendance à la qualité du codage CIM-10 dans les RPU
- Secret statistique : valeurs masquées si effectifs <11
- Pas de distinction fine entre types d'asthme ou BPCO

**Verdict : FAISABLE (maille semaine MVP)**  
Source opérationnelle, documentée, accessible librement via API Odissé. Maille départementale hebdomadaire exploitable en open data. Maille quotidienne POST-MVP (convention SPF).

---

### 1.2 Santé publique France – EQIS-PA

**URL vérifiée :** https://www.santepubliquefrance.fr/air/pollution-atmospherique-evaluations-quantitiques-dimpact-sur-la-sante-eqis-pa

**Accès :**
- Rapports publics téléchargeables
- Données d'impact estimées par région dans Odissé : https://odisse.santepubliquefrance.fr/explore/dataset/pollution-de-l-air-impact-sur-la-survenue-de-maladie-du-no2-et-des-pm2-5-anthro_region/

**Format :**
- CSV, JSON (via Odissé)
- PDF (rapports)

**Maille spatiale :**
- Nationale, régionale

**Maille temporelle :**
- Période 2016-2019 (étude EQIS-PA nationale)
- Pas de mise à jour quotidienne : études ponctuelles

**Indicateurs disponibles :**
- Nombre et taux de cas attribuables aux PM2,5 et NO2 pour : asthme, BPCO, pneumopathies/infections respiratoires aiguës (ALRI)
- Intervalles de confiance à 95 %
- Fraction attribuable à la pollution (FAP)

**Historique :**
- Étude 2016-2019 publiée en 2025
- Archives EQIS régionales depuis 2000 (disponibilité variable)

**Licence :**
- Licence Ouverte / Open Licence (Etalab)

**Fréquence de mise à jour :**
- Pluriannuelle (études EQIS nationales tous les 5 à 10 ans environ)

**Limites :**
- Données épidémiologiques modélisées, pas observées
- Pas de série temporelle continue : études ponctuelles
- Incertitudes méthodologiques sur les fonctions concentration-risque
- Pas de granularité départementale ou communale fine dans les publications nationales

**Verdict : USAGE COMPLÉMENTAIRE**  
Utile pour la validation scientifique et les fonctions exposition-risque, mais ne fournit pas de série temporelle exploitable pour un MVP temps réel. À utiliser en référence bibliographique et pour paramétrer les modèles (choix des RR, lag, polluants).

---

### 1.3 Réseau Sentinelles – Surveillance virale

**URL vérifiée :** https://www.sentiweb.fr/

**Accès :**
- API REST publique : https://www.sentiweb.fr/api/v1/datasets/rest/indicators
- Documentation : https://www.sentiweb.fr/france/fr/?page=api

**Format :**
- JSON, CSV, GeoJSON

**Maille spatiale :**
- Nationale, régionale, départementale (selon indicateur)

**Maille temporelle :**
- Semaine (données hebdomadaires)
- Certains indicateurs annuels

**Indicateurs disponibles :**
- Syndromes grippaux (IRA : infections respiratoires aiguës)
- Covid-19
- VRS (virus respiratoire syncytial)
- Rhinovirus, métapneumovirus (surveillance virologique)
- Gastro-entérites (pour confusion)

**Historique :**
- Grippe : depuis 1984
- Covid-19 : depuis 2020
- VRS : surveillance renforcée depuis 2014

**Licence :**
- Licence Ouverte / Open Licence (Etalab)

**Fréquence de mise à jour :**
- Hebdomadaire (publication le mercredi après-midi)

**Limites :**
- Réseau de médecins généralistes volontaires : biais de représentativité
- Maille temporelle hebdomadaire uniquement (pas de jour)
- Incidences estimées, pas de comptages exhaustifs
- Données récentes (< 3 semaines) soumises à révision

**Verdict : FAISABLE**  
Source adaptée pour le contrôle des épidémies virales (variables de confusion). Maille hebdomadaire compatible avec une agrégation semaine. API opérationnelle.

---

### 1.4 INSEE – Données démographiques

**URL vérifiée :** https://api.insee.fr/melodi/

**Accès :**
- API Melodi : https://api.insee.fr/melodi/data/DS_POPULATIONS_REFERENCE
- Inscription requise pour obtenir une clé API (gratuite)

**Format :**
- JSON, CSV

**Maille spatiale :**
- Commune, EPCI, département, région, nationale

**Maille temporelle :**
- Annuelle (recensement)
- Années de référence : 2012, 2017, 2023 (disponible en 2026)

**Indicateurs disponibles :**
- Population municipale
- Population totale par âge et sexe
- Densité de population

**Historique :**
- Recensements disponibles depuis 1968, en ligne depuis 2006

**Licence :**
- Licence Ouverte / Open Licence version 2.0

**Fréquence de mise à jour :**
- Annuelle (publication en octobre de l'année suivante)

**Limites :**
- Maille temporelle annuelle uniquement : pas de variation infra-annuelle
- Pas de population par âge au niveau départemental quotidien (nécessite interpolation linéaire)

**Verdict : FAISABLE**  
Source essentielle pour normaliser les taux d'incidence. API fonctionnelle, licence ouverte, documentation claire.

---

## 2. Données environnementales – Qualité de l'air

### 2.1 Atmo France – Atmo Data API

**URL vérifiée :** https://www.atmo-france.org/article/atmo-data-un-acces-unique-aux-donnees-produites-par-les-aasqa

**Accès :**
- Inscription requise : https://admindata.atmo-france.org/inscription-api
- API v2 avec token : https://admindata.atmo-france.org/api/doc/v2

**Format :**
- JSON, GeoJSON

**Maille spatiale :**
- Commune, EPCI (selon indice)

**Maille temporelle :**
- Jour (indice ATMO quotidien)

**Indicateurs disponibles :**
- Indices ATMO (qualité de l'air)
- Sous-indices par polluant : NO2, O3, PM10, PM2.5, SO2
- Concentrations moyennes journalières (µg/m³) disponibles en option
- Épisodes de pollution

**Historique :**
- Profondeur de rétention : un an glissant (année N-1 complète + année en cours jusqu'à J+1) - **source à vérifier** : indication trouvée dans la notice technique Atmo Data (https://www.atmo-france.org/sites/federation/files/medias/documents/2025-04/notice_Atmo_Data_1eravril2025.pdf page 5), mais la profondeur exacte accessible via API n'est pas documentée de manière explicite

**Licence :**
- ODbL 1.0 (Open Database License)

**Fréquence de mise à jour :**
- Quotidienne à partir de 13h (heure de Paris)

**Limites :**
- Historique limité (1 an glissant via API, archives plus profondes sur demande ou via AASQA régionales)
- Données modélisées pour certaines communes sans station de mesure
- Limitation du nombre de requêtes API (non documentée précisément, mais risque de throttling)
- Pas de données horaires en libre accès via l'API nationale (horaires disponibles en temps réel via data.gouv.fr)

**Verdict : FAISABLE**  
Source opérationnelle et adaptée. L'historique limité via API nécessitera un téléchargement initial via AASQA régionales ou Geod'air pour données anciennes. Licence libre (ODbL).

---

### 2.2 Geod'air (LCSQA) – Données historiques

**URL vérifiée :** https://www.geodair.fr/

**Accès :**
- Export avancé via interface web : https://www.geodair.fr/donnees/export-advanced
- API Geod'air (inscription requise) : https://www.geodair.fr/donnees/api
- Données temps réel sur data.gouv.fr : https://www.data.gouv.fr/datasets/donnees-temps-reel-de-mesure-des-concentrations-de-polluants-atmospheriques-reglementes-1

**Format :**
- CSV (export avancé)
- JSON (API)
- XML E2 (flux temps réel)

**Maille spatiale :**
- Station de mesure (géolocalisée)

**Maille temporelle :**
- Horaire (moyennes horaires)
- Export de moyennes journalières, mensuelles, annuelles possibles

**Indicateurs disponibles :**
- NO2, O3, PM10, PM2.5, SO2, CO
- Coordonnées et métadonnées des stations

**Historique :**
- Depuis 2013 pour les données validées (flux E1)
- Temps réel : 10 derniers jours environ

**Licence :**
- Licence Ouverte / Open Licence version 2.0

**Fréquence de mise à jour :**
- Horaire (temps réel)
- Données validées publiées annuellement avec délai

**Limites :**
- Données station par station : nécessite agrégation spatiale
- Pas de données modélisées : zones non couvertes par stations absentes
- Accès API temps réel limité à 1 requête par heure (recommandation)
- Couverture géographique hétérogène (urbain > rural)

**Verdict : FAISABLE**  
Complément d'Atmo Data pour historique profond et granularité horaire. Nécessite traitement spatial (affectation station → département/commune). Licence ouverte.

---

### 2.3 Copernicus CAMS – Réanalyses et prévisions européennes

**URL vérifiée :** https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-forecasts

**Accès :**
- Inscription au ADS (Atmosphere Data Store) : https://ads.atmosphere.copernicus.eu/
- API CDS avec clé personnelle
- Acceptation de la licence par dataset

**Format :**
- NetCDF, GRIB2

**Maille spatiale :**
- Grille 0,1° (~10 km) couvrant l'Europe

**Maille temporelle :**
- Horaire (prévisions jusqu'à +96h)
- Analyses quotidiennes (assimilation des observations)

**Indicateurs disponibles :**
- NO2, O3, PM2.5, PM10, SO2
- 11 modèles individuels + ensemble (médiane)
- Prévisions et analyses

**Historique :**
- Archive roulante 3 ans (ADS)
- Réanalyses historiques CAMS disponibles par ailleurs (CAMS-REG depuis 2003)

**Licence :**
- CC BY 4.0 (Creative Commons Attribution)

**Fréquence de mise à jour :**
- Quotidienne (prévisions matin, analyses après-midi)

**Limites :**
- Résolution spatiale 10 km : moins précise que données locales AASQA
- Format NetCDF nécessite traitement (extraction par coordonnées françaises)
- Quota API non documenté, mais limitation générale ECMWF
- Archive roulante 3 ans : historique plus ancien non garanti via ADS

**Verdict : USAGE COMPLÉMENTAIRE**  
Source utile pour combler les manques géographiques et temporels, et pour les prévisions. Résolution moins fine qu'Atmo Data pour l'urbain. Licence libre.

---

## 3. Données météorologiques

### 3.1 Météo-France – API publique observations

**URL vérifiée :** https://portail-api.meteofrance.fr/web/fr/api/DonneesPubliquesObservation

**Accès :**
- Inscription au portail API Météo-France (gratuite)
- Token d'authentification Bearer
- Documentation Confluence : https://confluence-meteofrance.atlassian.net/wiki/spaces/OpenDataMeteoFrance/

**Format :**
- JSON, GeoJSON

**Maille spatiale :**
- Station météorologique (liste disponible via `/liste-stations`)

**Maille temporelle :**
- 6 minutes (infra-horaire)
- Horaire
- Profondeur temporelle : 24 heures

**Indicateurs disponibles :**
- Température (Kelvin, à convertir en °C : T - 273,15)
- Humidité relative (%)
- Précipitations
- Vent (vitesse, direction)
- Pression atmosphérique
- Point de rosée

**Historique :**
- 24 heures de rétention uniquement (temps réel)
- Pas d'archive via API observations

**Licence :**
- Licence Ouverte d'Etalab

**Fréquence de mise à jour :**
- Horaire (observations horaires)
- Toutes les 6 minutes (infra-horaire)

**Limites :**
- **Profondeur limitée à 24h** : ne convient pas pour un historique
- Nécessite récupération continue et stockage local pour constituer une archive
- Données station par station : agrégation spatiale nécessaire

**Verdict : INSUFFISANT SEUL**  
L'API observations ne fournit pas d'historique. Il faut se tourner vers ERA5 ou l'API Climatologie de Météo-France pour l'historique.

---

### 3.2 ERA5 – Réanalyses climatiques Copernicus

**URL vérifiée :** https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels

**Accès :**
- Inscription au CDS (Climate Data Store) : https://cds.climate.copernicus.eu/
- API CDS avec clé personnelle
- Acceptation de la licence par dataset

**Format :**
- NetCDF, GRIB

**Maille spatiale :**
- Grille 0,25° (~30 km) ou 0,1° pour ERA5-Land

**Maille temporelle :**
- Horaire
- Depuis 1940 (ERA5) ou 1950 (ERA5-Land)

**Indicateurs disponibles :**
- Température à 2 m
- Humidité relative
- Précipitations
- Pression atmosphérique
- Vent

**Historique :**
- Complet depuis 1940 (ERA5) ou 1950 (ERA5-Land)

**Licence :**
- Licence Copernicus (libre avec attribution)

**Fréquence de mise à jour :**
- Latence ~5 jours pour données récentes
- Réanalyse historique stable

**Limites :**
- Résolution spatiale ~30 km (ERA5) : moins précise que stations locales
- Format NetCDF nécessite extraction et traitement
- Latence de quelques jours : pas adapté au temps réel strict

**Verdict : FAISABLE**  
Source idéale pour l'historique météorologique sur toute la période d'étude. Licence libre, résolution acceptable pour une échelle départementale. Complément d'API Météo-France pour le temps réel.

---

## 4. Données pollens

### 4.1 Atmo France – Indice pollen national

**URL vérifiée :** https://www.data.gouv.fr/datasets/indices-et-bulletin-pollinique

**Accès :**
- API Atmo Data v2 : https://admindata.atmo-france.org/api/doc/v2 (route `/pollen`)
- Inscription requise (même token qu'Atmo Data pollution)

**Format :**
- JSON

**Maille spatiale :**
- Communale (France métropolitaine et Corse)

**Maille temporelle :**
- Jour (indice quotidien)

**Indicateurs disponibles :**
- Indice pollen global (0-6)
- Sous-indices par taxon : aulne, bouleau, olivier, graminées, armoise, ambroisie
- Concentrations modélisées (grains/m³)

**Historique :**
- Changement d'opérateur au 1er avril 2025 : RNSA → Atmo France (source : https://www.data.gouv.fr/datasets/indices-et-bulletin-pollinique - description du jeu de données indique « Les données antérieures au 1er avril 2025 sont issues de la base de données départementales du RNSA »)
- Profondeur via API Atmo France : année en cours jusqu'à J+2 + année N-1

**Licence :**
- ODbL 1.0 (depuis avril 2025)

**Fréquence de mise à jour :**
- Quotidienne avant 12h

**Limites :**
- **Changement d'opérateur en 2025** : rupture de série historique (RNSA → Atmo France)
- Historique limité via API (1 an glissant)
- Données modélisées, pas mesurées
- Taxons limités à 6 (cyprès disponible via CartoPollen INRAE)

**Verdict : FAISABLE AVEC RESERVE**  
Source opérationnelle depuis avril 2025, mais historique pré-2025 à récupérer via archives RNSA (data.gouv.fr). Licence libre. Variable intéressante mais secondaire pour le MVP (pollens : facteur de confusion asthme).

---

### 4.2 CAMS Pollen – Copernicus

**URL vérifiée :** https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-forecasts (variable `pollen`)

**Accès :**
- Même API que CAMS pollution (ADS)

**Format :**
- NetCDF

**Maille spatiale :**
- Grille 0,1° (~10 km)

**Maille temporelle :**
- Horaire (prévisions)

**Indicateurs disponibles :**
- Bouleau, graminées, olivier (selon modèles)

**Historique :**
- Archive roulante 3 ans

**Licence :**
- CC BY 4.0

**Fréquence de mise à jour :**
- Quotidienne

**Limites :**
- Prévisions uniquement (pas de réanalyse pollen historique)
- Taxons limités
- Résolution spatiale moins fine que données nationales

**Verdict : USAGE COMPLÉMENTAIRE**  
Utile pour combler les manques pré-2025 si besoin, mais moins prioritaire qu'Atmo France.

---

## 5. Données de confusion

### 5.1 Vacances scolaires

**URL vérifiée :** https://www.data.gouv.fr/datasets/vacances-scolaires-par-zones

**Accès :**
- Téléchargement direct CSV : vacances.csv
- API Education Nationale : https://data.education.gouv.fr/api/explore/v2.0 (dataset `fr-en-calendrier-scolaire`)

**Format :**
- CSV, JSON

**Maille spatiale :**
- Zones A, B, C (académies)

**Maille temporelle :**
- Jour

**Indicateurs disponibles :**
- Booléens vacances par zone
- Nom des vacances

**Historique :**
- 1990-1991 à 2027-2028 (CSV)

**Licence :**
- Licence Ouverte / Open Licence

**Fréquence de mise à jour :**
- Annuelle (calendrier scolaire fixé à l'avance)

**Limites :**
- Maille spatiale par zones scolaires, pas par département (nécessite mapping académie → département)

**Verdict : FAISABLE**  
Source simple, historique complet, licence ouverte. Variable de confusion connue (pics respiratoires pendant les vacances scolaires pour les infections virales).

---

### 5.2 Jours fériés

**URL vérifiée :** https://www.data.gouv.fr/datasets/jours-feries-en-france/

**Accès :**
- Téléchargement direct
- Génération programmatique simple (Python : package `holidays`)

**Format :**
- CSV, ou génération en code

**Maille spatiale :**
- Nationale (avec exceptions régionales : Alsace-Moselle, départements d'outre-mer)

**Maille temporelle :**
- Jour

**Historique :**
- Calendrier connu à l'avance (Pâques mobile)

**Licence :**
- Licence Ouverte / Open Licence (ou génération libre)

**Fréquence de mise à jour :**
- Annuelle

**Limites :**
- Peu de variabilité, impact limité dans les modèles (sauf jours fériés prolongés)

**Verdict : FAISABLE**  
Facilement intégrable, source fiable.

---

## 6. Synthèse et maille commune proposée

### 6.1 Tableau de synthèse des sources

| Source | Accès | Format | Maille spatiale | Maille temporelle | Historique | Licence | Verdict |
|--------|-------|--------|----------------|-------------------|------------|---------|---------|
| **Santé publique France – Odissé/OSCOUR** | API | JSON, CSV | Département, région | Jour | Depuis 2004 | Licence Ouverte | ✅ FAISABLE |
| **Santé publique France – EQIS-PA** | Rapports + Odissé | CSV, JSON | Région | Période 2016-2019 | Ponctuel | Licence Ouverte | ⚠️ COMPLÉMENTAIRE |
| **Réseau Sentinelles** | API | JSON, CSV | National, région | Semaine | Depuis 1984 (grippe) | Licence Ouverte | ✅ FAISABLE |
| **INSEE** | API Melodi | JSON, CSV | Commune, département | Année | Depuis 2006 | Licence Ouverte 2.0 | ✅ FAISABLE |
| **Atmo France – Atmo Data** | API (inscription) | JSON | Commune, EPCI | Jour | 1 an glissant | ODbL 1.0 | ✅ FAISABLE |
| **Geod'air (LCSQA)** | API + export web | CSV, JSON | Station | Horaire | Depuis 2013 | Licence Ouverte | ✅ FAISABLE |
| **Copernicus CAMS** | API CDS (inscription) | NetCDF | Grille 0,1° (~10 km) | Horaire | 3 ans (roulant) | CC BY 4.0 | ⚠️ COMPLÉMENTAIRE |
| **Météo-France API Obs** | API (inscription) | JSON | Station | Horaire, 6 min | 24 heures | Licence Ouverte | ❌ INSUFFISANT SEUL |
| **ERA5** | API CDS (inscription) | NetCDF | Grille 0,25° (~30 km) | Horaire | Depuis 1940 | Copernicus | ✅ FAISABLE |
| **Atmo France – Pollen** | API (inscription) | JSON | Commune | Jour | Depuis avril 2025 (1 an) | ODbL 1.0 | ⚠️ FAISABLE AVEC RÉSERVE |
| **Vacances scolaires** | Téléchargement + API | CSV, JSON | Zones A/B/C | Jour | 1990-2027 | Licence Ouverte | ✅ FAISABLE |
| **Jours fériés** | Génération code | CSV | National | Jour | Illimité | Libre | ✅ FAISABLE |

---

### 6.2 Maille commune proposée

**Maille spatiale :**  
**Département**

**Justification :**
- Données sanitaires OSCOUR disponibles au niveau départemental
- Atmo Data pollution disponible au niveau communal (agrégation départementale possible)
- ERA5 météo avec grille 0,25° (~30 km) : agrégation départementale réaliste
- Population INSEE disponible par département
- Résolution suffisante pour un MVP, tout en garantissant des effectifs sanitaires robustes

**Maille temporelle retenue MVP :**  
**Semaine** (lundi-dimanche, norme ISO 8601)

**Justification :**
- **Données sanitaires OSCOUR open data : hebdomadaires** (Odissé API taux pour 100k passages, source : https://odisse.santepubliquefrance.fr/explore/assets/asthme-passages-aux-urgences-et-actes-sos-medecins-dep/)
- Données pollution Atmo Data quotidiennes → agrégation hebdomadaire (moyenne semaine)
- Données météo ERA5 horaires → agrégation hebdomadaire (moyenne semaine)
- Sentinelles : déjà hebdomadaires (compatible)

**Avantage de la maille semaine :**  
Permet de capturer les **effets retardés moyens (0 à 4 semaines)** étudiés par les modèles DLNM. Les lags modélisés sont 0, 1, 2, 3, 4 semaines (au lieu de 0-7 jours). Compatible avec données open data disponibles.

**Limitation de la maille semaine :**  
Lisse les effets aigus très courts (<7 jours), mais reste pertinent pour effets cumulés sur 1 mois. Littérature épidémiologique pollution-santé utilise majoritairement maille quotidienne, nécessitant accès données conventionnées SPF.

**POST-MVP : passage maille quotidienne**  
Demande convention SPF pour accès données OSCOUR quotidiennes avec effectifs absolus (tickets PULMO-074, 075). Permettra DLNM lags 0-7 jours et modèles Poisson offset.

---

### 6.3 Région pilote recommandée pour le MVP

**Île-de-France (IDF)**

**Justification :**
- 8 départements (75, 77, 78, 91, 92, 93, 94, 95)
- Population importante : ~12 millions d'habitants → effectifs sanitaires robustes
- Couverture OSCOUR excellente (> 85 %)
- Réseau de stations pollution dense (Airparif)
- Littérature scientifique abondante (études Airparif, Santé publique France)
- Zone à forts enjeux de santé publique (pollution urbaine)
- Données Airparif accessibles en complément

---

## 7. État de l'art scientifique

### 7.1 Modèles statistiques DLNM

**Package R :** `dlnm` (Gasparrini et al.)  
**URL :** https://github.com/gasparrini/dlnm/

**Principe :**
- Modèles de régression de Poisson ou quasi-Poisson avec sur-dispersion
- Cross-basis : capture simultanée de la non-linéarité exposition-réponse et des effets retardés (lags)
- Contrôle de la saisonnalité (splines naturelles), des tendances temporelles, et des covariables météo

**Usage :**
- Références dans la littérature pollution-santé (time-series, case-crossover)
- Interprétation causale sous hypothèse de confusion contrôlée

**Limites :**
- Nécessite expertise statistique
- Modèle explicatif plutôt que prédictif
- Pas de quantification native de l'incertitude prédictive

**Verdict :**  
Méthode de référence pour la **validation scientifique** des associations exposition-santé. À utiliser en complément des modèles ML prédictifs.

---

### 7.2 Approches case-crossover

**Principe :**
- Comparaison de l'exposition le jour de l'événement sanitaire avec l'exposition lors de jours contrôle (time-stratified : même jour de la semaine, même mois, même année)
- Contrôle par design des facteurs de confusion temporels (saisonnalité, jour de la semaine, tendances)
- Régression logistique conditionnelle ou Poisson conditionnelle

**Usage :**
- Effets aigus de la pollution (court terme, 0-7 jours de lag)
- Adapté aux données agrégées (départements, régions)

**Limites :**
- Ne capture pas les effets chroniques
- Hypothèse d'absence de tendance intra-strate (jour de la semaine)

**Verdict :**  
Approche robuste pour les **effets à court terme**. Complémentaire de DLNM. Utile pour validation croisée des résultats.

---

### 7.3 Programme PSAS de Santé publique France

**Référence :** https://www.santepubliquefrance.fr/air/notre-action

**Contenu :**
- Guides méthodologiques EQIS (évaluation quantitative d'impact sur la santé)
- Fonctions concentration-risque (FCR) validées pour PM2,5, NO2, O3
- Études nationales et régionales sur asthme, BPCO, pneumopathies

**Verdict :**  
Source méthodologique de référence pour le choix des **risques relatifs**, des **lags**, et des **polluants prioritaires**. À utiliser pour paramétrer les modèles.

---

## 8. Conclusion : faisabilité du projet

### 8.1 Verdict global : **FAISABLE**

Les données nécessaires pour le MVP sont accessibles, avec des licences ouvertes (Licence Ouverte, ODbL, CC BY), via des API documentées et opérationnelles.

---

### 8.2 Points de vigilance

1. **Historique limité de certaines sources :**
   - Atmo Data API : 1 an glissant → nécessite téléchargement initial via Geod'air ou AASQA pour données anciennes
   - Météo-France API Obs : 24h uniquement → utiliser ERA5 pour l'historique
   - Pollens Atmo France : depuis avril 2025 uniquement → archives RNSA pour pré-2025

2. **Maille spatiale hétérogène :**
   - Pollution : commune (Atmo) ou station (Geod'air) → agrégation départementale nécessaire
   - Météo : grille 0,25° (ERA5) → extraction et agrégation départementale

3. **Formats de données :**
   - NetCDF (ERA5, CAMS) : nécessite librairies spécialisées (xarray, netCDF4)
   - JSON/CSV (APIs) : traitement standard

4. **Incertitudes épidémiologiques :**
   - Données OSCOUR : qualité de codage CIM-10 variable
   - Sentinelles : réseau non exhaustif, biais de représentativité
   - Pollens : données modélisées, pas mesurées

5. **Respect du RGPD :**
   - Toutes les sources proposées sont **agrégées** : pas de données individuelles
   - Pas d'enjeu RGPD pour le projet tant que les données restent agrégées

---

### 8.3 Recommandations finales

1. **MVP : Île-de-France, département × semaine**
   - Indicateur sanitaire principal : **Passages aux urgences pour asthme** (OSCOUR)
   - Polluants : **PM2,5, NO2, O3** (prioritaires selon PSAS)
   - Météo : **température, humidité** (facteurs de confusion)
   - Confusion : **syndromes grippaux (Sentinelles), vacances scolaires, jours fériés**

2. **Sources prioritaires pour le MVP :**
   - Santé : Odissé/OSCOUR (API)
   - Pollution : Atmo Data (API) + Geod'air (historique initial)
   - Météo : ERA5 (API CDS)
   - Confusion : Sentinelles (API), vacances scolaires (CSV), jours fériés (code)
   - Population : INSEE Melodi (API)

3. **Extension post-MVP :**
   - Autres régions (multi-régions)
   - Maille temporelle jour (au lieu de semaine)
   - Autres indicateurs sanitaires (BPCO, pneumopathies)
   - Pollens (si validation asthme saisonnier)
   - Modèles spatio-temporels (au lieu de région par région)

---

**Auteur :** Agent IA PulmoAI  
**Date :** 9 décembre 2026  
**Version :** 1.0
