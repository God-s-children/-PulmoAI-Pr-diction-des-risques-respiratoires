# Rapport de synthèse PulmoAI · Cadrage validé et backlog révisé

## Dates
- Cadrage initial : 9 décembre 2026
- Révision du backlog et de la documentation : 10 décembre 2026

---

## 1. Maille temporelle retenue : la semaine

### Décision
**Département × semaine ISO** (lundi au dimanche, format AAAA-Www).

### Justification
**Source vérifiée :** https://odisse.santepubliquefrance.fr/explore/assets/asthme-passages-aux-urgences-et-actes-sos-medecins-dep/

Les données OSCOUR asthme en open data via Odissé sont publiées uniquement en **taux hebdomadaires pour 100 000 passages aux urgences**, par département. Les données quotidiennes et les effectifs existent dans le système SurSaUD® mais ne sont accessibles que par convention avec Santé publique France.

### Conséquences pour le MVP
- **Modèles DLNM** : retards exprimés en semaines (0 à 4) ; les effets aigus de quelques jours sont lissés.
- **Modèle statistique** : modèle gaussien sur log(taux + 1), puisque les données sont des taux ; un modèle de Poisson sur effectifs est prévu après le MVP si l'accès est obtenu (ticket PULMO-075).
- **Secret statistique** : Odissé masque les effectifs inférieurs à 11 ; le traitement dépend de la proportion observée (ticket PULMO-008).
- **Semaines** : les années ISO 2020 et 2026 comptent 53 semaines, soit au plus 366 semaines sur la période.

---

## 2. Backlog : 78 tickets

Le backlog compte **78 tickets** répartis en **22 epics** : **64 pour le MVP** et **14 après le MVP**. La référence est constituée des fichiers `docs/tickets/PULMO-*.yaml`, synchronisés avec les issues GitHub ; `docs/05_backlog.md`, `docs/backlog.csv` et `docs/tickets/_index.csv` en sont générés par script.

| Epic | Tickets | MVP | Après MVP |
|------|---------|-----|-----------|
| 1-Init | 5 | 5 | 0 |
| 2-Sanit | 3 | 3 | 0 |
| 3-Pollu (dont pollen) | 2 | 2 | 0 |
| 4-Meteo | 1 | 1 | 0 |
| 5-Confus | 5 | 5 | 0 |
| 6-Fusion | 2 | 2 | 0 |
| 7-BDD | 2 | 2 | 0 |
| 8-EDA | 5 | 5 | 0 |
| 9-DLNM | 10 | 10 | 0 |
| 10-ML | 6 | 6 | 0 |
| 11-SHAP | 2 | 2 | 0 |
| 12-Incert | 3 | 3 | 0 |
| 13-Valid | 2 | 2 | 0 |
| 14-API (dont couche de services) | 5 | 1 | 4 |
| 15-Front | 5 | 5 | 0 |
| 16-Tests | 4 | 3 | 1 |
| 17-Doc | 3 | 3 | 0 |
| 18-Deploy | 3 | 3 | 0 |
| 19-Monitor | 2 | 1 | 1 |
| 20-Multi | 2 | 0 | 2 |
| 21-Publi | 3 | 0 | 3 |
| 22-PostMVP | 3 | 0 | 3 |
| **Total** | **78** | **64** | **14** |

**Vérification :** `scripts/verify_backlog.py` contrôle la numérotation continue, les champs obligatoires, au moins 3 tâches, au moins 5 critères terminés par un point, au moins 2 étapes de vérification, l'absence de tirets cadratins, la validité des dépendances, l'absence de cycle et la cohérence avec `_index.csv`. Résultat au 10 décembre 2026 : **succès**.

---

## 3. Charge estimée

### Hypothèses
- Développeur seul, niveau Master 2 IA, à l'aise en Python et en apprentissage automatique, assisté d'un agent de code
- Temps partiel : 20 heures par semaine
- Barème : S = 8 h, M = 16 h, L = 32 h (calcul par `scripts/calculate_duration.py`)

### Tickets du MVP

| Estimation | Tickets | Heures unitaires | Total |
|------------|---------|------------------|-------|
| S | 17 | 8 h | 136 h |
| M | 40 | 16 h | 640 h |
| L | 7 | 32 h | 224 h |
| **Total MVP** | **64** | | **1 000 h** |

- **Durée brute :** 1 000 h ÷ 20 h = **50 semaines**
- **Avec 30 % de marge** (blocages, sources indisponibles, apprentissage de R) : 1 300 h = **65 semaines**, soit environ **15 mois** à temps partiel, ou environ 8 mois à temps plein

### Après le MVP
**14 tickets**, 280 h, soit 14 semaines supplémentaires (API, multi-régions, publications, données conventionnées, GraphQL, suivi de l'usage).

**Total :** 1 280 h, soit 64 semaines brutes et 83 semaines avec marge.

---

## 4. Révision du 10 décembre 2026

Une relecture complète des 76 tickets d'origine a conduit à corriger 46 tickets, à en ajouter 2 et à réécrire la documentation. Chaque ticket modifié porte des notes de révision, visibles dans son fichier YAML et dans l'issue GitHub.

### 4.1 Méthode statistique (DLNM)
- Cross-basis ramenée à une spline à 3 degrés de liberté et un polynôme de retard de degré 2 (au lieu de 4 et 4), avec choix par AIC et au plus 60 paramètres par modèle.
- Spline du temps à 3 degrés de liberté par an (au lieu de 7, convention des données quotidiennes).
- Cross-basis reconstruites pour chaque département.
- Indicateur Covid retiré du modèle principal (colinéaire à la spline du temps) et étudié en sensibilité ; correction du nombre de semaines Covid (840 lignes et non 832).
- Niveau de référence commun pour les courbes ; multiplicateurs pour 10 µg/m³ estimés sur des modèles à exposition linéaire.
- Méta-analyse avec correction de Knapp et Hartung et méta-analyse multivariée des courbes.
- Variantes de sensibilité rendues possibles (degré de polynôme borné par le retard maximal).

### 4.2 Données
- Humidité relative calculée à partir du point de rosée (ERA5 ne la fournit pas directement) et agrégation par surface pour que Paris et la petite couronne reçoivent des valeurs.
- Vérification préalable de la source de pollution (Atmo Data peut ne fournir que des indices), avec Airparif ou CAMS en solution de repli.
- Correction du contrôle de population ; prise en compte des années non publiées par l'INSEE.
- Format de semaine unifié (AAAA-Www) et noms de colonnes canoniques fixés à la fusion.
- **Ajout du pollen** (ticket PULMO-077), annoncé dans le README mais absent des tickets.

### 4.3 Apprentissage automatique
- Tâche de prévision définie (horizon d'une semaine) et ajout des retards autorégressifs du taux.
- Cible log(taux + 1) et métriques sur l'échelle du taux, comparables aux références.
- Validation croisée temporelle découpée sur les semaines et non sur les lignes.
- Prédiction conforme avec un jeu de calibration temporel (2024) et l'API de MAPIE 1.0.
- Validation spatiale combinée à l'exclusion de la période de test.
- Tests unitaires débarrassés des seuils de performance des modèles réels.

### 4.4 Hébergement gratuit
- Abandon du serveur payant (Hetzner, Nginx, Certbot, nom de domaine) au profit de **Streamlit Community Cloud**, de **GitHub Actions** et d'**UptimeRobot**, tous gratuits.
- **Ajout d'une couche de services Python** (ticket PULMO-078) appelée directement par l'application.
- **API FastAPI et ses tests reportés après le MVP** (tickets PULMO-048 à PULMO-051 et PULMO-060).
- Déploiement continu par une branche `deploy` avancée seulement après des tests verts.
- Site de présentation publié depuis un dépôt public dédié ; suivi de l'usage par un rapport mensuel gratuit.

### 4.5 Outillage
- Scripts adaptés à un nombre variable de tickets ; notes de révision reproduites dans les issues.
- `docs/05_backlog.md` désormais généré par `scripts/generate_backlog_md.py`.

---

## 5. Fichiers du projet

```
PulmoAI/
├── README.md
├── RAPPORT_FINAL.md                  (ce fichier)
├── requirements-dev.txt
├── docs/
│   ├── 01_etude_donnees.md           (sources et granularité)
│   ├── 02_cadrage.md                 (périmètre, risques, éthique)
│   ├── 03_methodologie.md            (DLNM, XGBoost, incertitude, SHAP)
│   ├── 04_architecture.md            (pile technique, hébergement gratuit)
│   ├── 05_backlog.md                 (généré depuis les YAML)
│   ├── backlog.csv                   (généré depuis les YAML)
│   └── tickets/
│       ├── PULMO-001.yaml … PULMO-078.yaml
│       └── _index.csv
└── scripts/
    ├── create_github_issues.py       (création des issues manquantes)
    ├── rewrite_issue_bodies.py       (mise à jour des issues depuis les YAML)
    ├── generate_backlog.py           (backlog.csv)
    ├── generate_backlog_md.py        (05_backlog.md)
    ├── verify_backlog.py             (contrôles de qualité)
    └── calculate_duration.py         (charge estimée)
```

---

## 6. Faisabilité

### Verdict : faisable, sans budget

**Arguments :**
- Données ouvertes accessibles gratuitement (Odissé, Copernicus, Sentinelles, INSEE, data.gouv.fr)
- Maille hebdomadaire suffisante pour des modèles DLNM et prédictifs pertinents
- Pile technique mature et entièrement libre
- Hébergement et outillage gratuits pour le MVP
- Durée compatible avec un projet de Master 2 (environ 15 mois à temps partiel avec marge)

**Limites méthodologiques assumées :**
- La maille hebdomadaire lisse les effets aigus de quelques jours
- Les taux ont pour dénominateur l'activité des urgences et non la population
- Biais écologique : aucune conclusion individuelle possible
- Incidence des infections respiratoires disponible seulement au niveau régional
- Périmètre limité à l'Île-de-France pour le MVP

**Risques et parades :**
- Sources indisponibles ou limitées : reprises automatiques, vérification préalable des sources, solutions de repli documentées
- Sur-ajustement : nombre de paramètres borné pour le DLNM, validations temporelle et spatio-temporelle pour XGBoost
- Colinéarité des polluants : un modèle DLNM par polluant
- Limites des offres gratuites (mémoire, mise en veille, minutes de calcul) : budget mémoire mesuré, artefacts légers, architecture portable
- Petits effectifs : traitement du secret statistique documenté

---

## 7. Prochaines étapes

| Jalon | Tickets principaux | Charge |
|-------|--------------------|--------|
| M0 | PULMO-001 à PULMO-005 : dépôt, environnements, intégration continue, configuration | 48 h |
| M1 et M1-M2 | PULMO-006, 007, 009 à 015, 077 : sources et ingestion | 168 h |
| M2 | PULMO-008, 016 à 019 : nettoyage, fusion, variables, DuckDB | 72 h |
| M3 | PULMO-020 à 024 : analyse exploratoire | 72 h |
| M4 | PULMO-025 à 034 : DLNM et rapport scientifique | 200 h |
| M5 | PULMO-035 à 047 : prédiction, SHAP, incertitude, validation | 192 h |
| M6 | PULMO-052 à 056, 078 : couche de services et application | 104 h |
| M7a | PULMO-057 à 059 : tests unitaires | 48 h |
| M7b | PULMO-061 à 063 : documentation | 64 h |
| M7c | PULMO-064 à 067 : mise en ligne gratuite, déploiement continu, surveillance | 32 h |

La marge de 30 % (300 h, soit 15 semaines) couvre les imprévus.

---

## 8. Conclusion

Le projet PulmoAI est **prêt pour le développement**, avec un backlog corrigé sur le plan méthodologique, cohérent d'un ticket à l'autre et compatible avec un **budget nul**. La documentation (README, cadrage, méthodologie, architecture, backlog) est alignée sur les 78 tickets au 10 décembre 2026.

---

**Auteur :** Agent IA PulmoAI
**Date :** 10 décembre 2026
**Version :** 1.1
