# 05. Backlog PulmoAI · 78 tickets

Ce document est généré par `scripts/generate_backlog_md.py` à partir des fichiers `docs/tickets/PULMO-*.yaml`, qui sont la référence et sont synchronisés avec les issues GitHub. Ne pas le modifier à la main.

- **Tickets :** 78 (64 MVP, 14 après le MVP)
- **Charge MVP :** 1000 h, soit 50.0 semaines à 20 h par semaine (65.0 semaines avec 30 % de marge)
- **Charge après le MVP :** 280 h, soit 14.0 semaines
- **Barème :** S = 8 h, M = 16 h, L = 32 h

## Synthèse par epic

| Epic | Tickets | MVP | Après MVP | Charge MVP (h) |
|------|---------|-----|-----------|----------------|
| 1-Init (001, 002, 003, 004, 005) | 5 | 5 | 0 | 48 |
| 2-Sanit (006, 007, 008) | 3 | 3 | 0 | 48 |
| 3-Pollu (009, 077) | 2 | 2 | 0 | 48 |
| 4-Meteo (010) | 1 | 1 | 0 | 32 |
| 5-Confus (011, 012, 013, 014, 015) | 5 | 5 | 0 | 56 |
| 6-Fusion (016, 017) | 2 | 2 | 0 | 32 |
| 7-BDD (018, 019) | 2 | 2 | 0 | 24 |
| 8-EDA (020, 021, 022, 023, 024) | 5 | 5 | 0 | 72 |
| 9-DLNM (025, 026, 027, 028, 029, 030, 031, 032, 033, 034) | 10 | 10 | 0 | 200 |
| 10-ML (035, 036, 037, 038, 039, 040) | 6 | 6 | 0 | 80 |
| 11-SHAP (041, 042) | 2 | 2 | 0 | 32 |
| 12-Incert (043, 044, 045) | 3 | 3 | 0 | 48 |
| 13-Valid (046, 047) | 2 | 2 | 0 | 32 |
| 14-API (048, 049, 050, 051, 078) | 5 | 1 | 4 | 16 |
| 15-Front (052, 053, 054, 055, 056) | 5 | 5 | 0 | 88 |
| 16-Tests (057, 058, 059, 060) | 4 | 3 | 1 | 48 |
| 17-Doc (061, 062, 063) | 3 | 3 | 0 | 64 |
| 18-Deploy (064, 065, 066) | 3 | 3 | 0 | 24 |
| 19-Monitor (067, 068) | 2 | 1 | 1 | 8 |
| 20-Multi (069, 070) | 2 | 0 | 2 | 0 |
| 21-Publi (071, 072, 073) | 3 | 0 | 3 | 0 |
| 22-PostMVP (074, 075, 076) | 3 | 0 | 3 | 0 |

---

## Epic 1-Init

### PULMO-001 · Initialisation du dépôt Git et structure du projet

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M0
- **Dépendances :** aucune

**Contexte**

PulmoAI est une plateforme d'analyse prédictive des risques respiratoires croisant données environnementales et sanitaires. Le projet nécessite un dépôt Git structuré dès le départ pour faciliter le développement, la collaboration et le déploiement. La structure initiale doit suivre les bonnes pratiques Python et R, avec une séparation claire entre code source, données, documentation et configuration.

**Objectif**

Créer le dépôt GitHub du projet PulmoAI avec une structure de dossiers cohérente, un fichier README initial et les fichiers de configuration de base pour Python et R.

**Tâches**

- Créer le dépôt GitHub public ou privé selon les préférences de l'utilisateur.
- Initialiser la structure de dossiers avec src pour le code source, data pour les données brutes et traitées, docs pour la documentation, tests pour les tests unitaires, notebooks pour les analyses exploratoires, models pour les modèles entraînés, scripts pour les scripts d'orchestration et logs pour les journaux d'exécution.
- Rédiger un fichier README.md contenant le nom du projet, une description courte, les objectifs principaux, la liste des technologies utilisées et les prochaines étapes de développement.
- Créer un fichier .gitignore adapté aux projets Python et R qui exclut les environnements virtuels, les fichiers de cache, les données sensibles, les modèles volumineux et les journaux temporaires.
- Ajouter un fichier LICENSE.md avec la licence MIT ou équivalente selon le choix de l'utilisateur.
- Effectuer le commit initial avec un message explicite et pousser sur la branche main du dépôt distant.

**Critères de validation**

- [ ] Le dépôt GitHub existe et est accessible via une URL valide du type https://github.com/utilisateur/pulmoai.
- [ ] La structure de dossiers contient au minimum les répertoires src, data, docs, tests, notebooks, models, scripts et logs, tous vides ou avec un fichier .gitkeep pour être versionnés.
- [ ] Le fichier README.md comporte au moins 30 lignes et décrit le projet PulmoAI, ses objectifs, les technologies envisagées et le contexte scientifique de l'analyse pollution-santé respiratoire.
- [ ] Le fichier .gitignore contient au moins 20 patterns couvrant les fichiers Python comme __pycache__, *.pyc, venv, .env, les fichiers R comme .Rhistory, .RData, renv/library et les fichiers système comme .DS_Store.
- [ ] Le fichier LICENSE.md existe et contient le texte d'une licence open source reconnue.
- [ ] L'historique Git montre au moins un commit initial avec un message descriptif et la branche main est à jour sur le dépôt distant.

**Comment vérifier**

1. Cloner le dépôt dans un répertoire temporaire avec git clone et vérifier que toutes les commandes s'exécutent sans erreur.
2. Lister les dossiers créés avec ls -la et compter qu'il y en a au moins 8 correspondant à la structure attendue.
3. Ouvrir le fichier README.md et vérifier qu'il contient une description claire du projet PulmoAI en au moins 30 lignes.
4. Vérifier que le fichier .gitignore contient des patterns pour Python et R en comptant les lignes non vides.
5. Consulter l'historique Git avec git log et confirmer la présence du commit initial.

```bash
git clone <url_depot>
cd pulmoai && ls -la
wc -l README.md
wc -l .gitignore
git log --oneline
```

**Hors périmètre :** Ce ticket ne couvre pas la configuration des environnements Python et R, ni l'installation des dépendances, ni la mise en place de la CI/CD. Ces éléments seront traités dans les tickets suivants.

---

### PULMO-002 · Configuration de l'environnement virtuel Python 3.11

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M0
- **Dépendances :** PULMO-001 (Initialisation du dépôt Git et structure du projet)

**Contexte**

Le projet PulmoAI utilise Python 3.11 pour l'ingestion des données, le traitement, les modèles de machine learning et l'API. Un environnement virtuel isolé est nécessaire pour gérer les dépendances sans conflits avec d'autres projets. La reproductibilité de l'environnement est essentielle pour que d'autres développeurs puissent reproduire les résultats et pour le déploiement en production.

**Objectif**

Configurer un environnement virtuel Python 3.11 avec les dépendances principales du projet et un fichier requirements.txt versionné pour garantir la reproductibilité.

**Tâches**

- Vérifier que Python 3.11 ou supérieur est installé sur le système avec python3 --version.
- Créer un environnement virtuel nommé venv dans le répertoire racine du projet avec python3 -m venv venv.
- Activer l'environnement virtuel et installer pip, setuptools et wheel dans leurs dernières versions.
- Installer les dépendances principales du projet : pandas pour la manipulation de données, requests pour les appels API, pyyaml pour la lecture des fichiers de configuration, pytest et pytest-cov pour les tests unitaires.
- Générer un fichier requirements.txt contenant toutes les dépendances avec leurs versions exactes via pip freeze.
- Documenter dans le README la procédure d'activation de l'environnement et d'installation des dépendances pour les nouveaux contributeurs.

**Critères de validation**

- [ ] Le dossier venv existe dans le répertoire racine et contient les sous-dossiers bin ou Scripts, lib et include typiques d'un environnement virtuel Python.
- [ ] La commande python --version exécutée dans l'environnement activé renvoie une version 3.11.0 ou supérieure.
- [ ] Le fichier requirements.txt existe et contient au moins 10 lignes de dépendances avec des versions épinglées au format nom==version.
- [ ] L'exécution de pip install -r requirements.txt dans un nouvel environnement virtuel se termine sans erreur et toutes les dépendances sont installées.
- [ ] Le fichier README.md contient une section dédiée à l'installation de l'environnement Python avec les commandes à exécuter.
- [ ] L'importation des modules principaux comme pandas, requests et yaml réussit sans erreur dans l'environnement activé.

**Comment vérifier**

1. Activer l'environnement virtuel et vérifier la version de Python.
2. Lister les packages installés avec pip list et compter qu'il y en a au moins 10.
3. Créer un nouvel environnement de test, installer les dépendances depuis requirements.txt et vérifier qu'aucune erreur ne survient.
4. Tester l'importation des modules principaux en Python.

```bash
source venv/bin/activate
python --version
pip list | wc -l
python -c "import pandas, requests, yaml; print('OK')"
```

**Hors périmètre :** Ce ticket ne couvre pas l'installation des packages de machine learning lourds comme XGBoost ou des outils de visualisation. Ces dépendances seront ajoutées progressivement dans les tickets ultérieurs au fur et à mesure des besoins.

---

### PULMO-003 · Configuration de l'environnement R 4.3 avec renv

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M0
- **Dépendances :** PULMO-001 (Initialisation du dépôt Git et structure du projet)

**Contexte**

Le projet PulmoAI utilise R 4.3 spécifiquement pour les modèles DLNM qui permettent d'analyser les effets retardés non linéaires de la pollution sur la santé respiratoire. Le package dlnm n'est disponible que sous R et constitue le cœur scientifique de la validation causale du projet. L'outil renv permet de gérer les dépendances R de manière reproductible, similaire à ce que fait venv pour Python.

**Objectif**

Configurer un environnement R 4.3 avec renv et installer les packages essentiels pour les analyses DLNM, en garantissant la reproductibilité de l'environnement entre différents postes de travail.

**Tâches**

- Vérifier que R 4.3 ou supérieur est installé sur le système avec R --version.
- Initialiser renv dans le projet avec renv::init() pour créer la structure de gestion des dépendances.
- Installer les packages R nécessaires aux modèles DLNM : dlnm pour les modèles à retards distribués, mgcv pour les splines de lissage, metafor pour les méta-analyses et testthat pour les tests unitaires.
- Créer un snapshot de l'environnement avec renv::snapshot() pour figer les versions des packages dans le fichier renv.lock.
- Documenter dans le README la procédure d'installation de R et de restauration de l'environnement renv pour les contributeurs.
- Vérifier que le package dlnm s'importe correctement et que ses fonctions principales sont accessibles.

**Critères de validation**

- [ ] Le dossier renv existe dans le répertoire racine avec les sous-dossiers library, local et staging.
- [ ] La commande R --version renvoie une version 4.3.0 ou supérieure.
- [ ] Le fichier renv.lock existe et contient au moins 20 packages avec leurs versions exactes au format JSON.
- [ ] L'exécution de renv::restore() dans une nouvelle session R installe tous les packages sans erreur.
- [ ] Le fichier README.md contient une section dédiée à la configuration de l'environnement R avec les commandes renv nécessaires.
- [ ] Le chargement du package dlnm avec library(dlnm) réussit et la fonction crossbasis est accessible.

**Comment vérifier**

1. Lancer R et vérifier la version installée.
2. Vérifier que renv est initialisé en listant le contenu du dossier renv.
3. Ouvrir le fichier renv.lock et compter le nombre de packages déclarés.
4. Tester la restauration de l'environnement dans une nouvelle session R avec renv::restore().
5. Charger le package dlnm et vérifier que les fonctions principales sont disponibles.

```bash
R --version
ls -la renv/
Rscript -e "renv::restore()"
Rscript -e "library(dlnm); print(crossbasis)"
```

**Hors périmètre :** Ce ticket ne couvre pas l'installation des packages R pour le data wrangling comme dplyr ou tidyr, ni les packages de visualisation comme ggplot2. Ces dépendances seront ajoutées au fur et à mesure des besoins dans les tickets d'analyse exploratoire.

---

### PULMO-004 · Mise en place de l'intégration continue GitHub Actions pour Python et R

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M0
- **Dépendances :** PULMO-001 (Initialisation du dépôt Git et structure du projet), PULMO-002 (Configuration de l'environnement virtuel Python 3.11), PULMO-003 (Configuration de l'environnement R 4.3 avec renv)

**Contexte**

PulmoAI mélange deux langages : Python 3.11 pour l'ingestion, le traitement et l'apprentissage automatique, et R 4.3 pour les modèles à retards distribués non linéaires (DLNM). Sans contrôle automatique, une erreur de style ou une régression passe facilement dans la branche principale. L'intégration continue exécute à chaque modification les contrôles de qualité et les tests, ce qui garde le dépôt fiable tout au long du projet.

**Objectif**

Configurer un workflow GitHub Actions qui vérifie automatiquement le code Python et le code R à chaque envoi sur la branche main et à chaque demande de fusion vers main, qui peut être réutilisé par le workflow de déploiement, et afficher son état par un badge dans le README.

**Tâches**

- Créer le fichier .github/workflows/ci.yml avec deux jobs indépendants nommés python-ci et r-ci, déclenchés par un envoi sur la branche main, par une demande de fusion (pull request) vers main et par un appel depuis un autre workflow (workflow_call).
- Configurer le job python-ci pour installer Python 3.11, exécuter pip install -r requirements.txt, contrôler le style du dossier src avec ruff, puis lancer pytest avec mesure de la couverture de code.
- Configurer le job r-ci pour installer R 4.3, restaurer les packages figés avec renv restore, contrôler le style avec lintr, puis mesurer la couverture des tests avec covr.
- Ajouter dans le README un badge d'état du workflow, affiché par shields.io et cliquable vers la page Actions du dépôt.
- Ouvrir une demande de fusion vide depuis une branche de développement vers main pour vérifier que le workflow se déclenche et réussit.
- Mesurer la durée totale du workflow dans les journaux de GitHub Actions.

**Critères de validation**

- [ ] Le fichier .github/workflows/ci.yml existe et définit deux jobs nommés python-ci et r-ci, déclenchés par push sur main, par pull_request vers main et par workflow_call, ce dernier déclencheur permettant au workflow de déploiement du ticket PULMO-066 de le réutiliser avec uses: ./.github/workflows/ci.yml.
- [ ] Le job python-ci installe Python 3.11, exécute pip install -r requirements.txt, puis ruff check src/ se termine avec le code de sortie 0.
- [ ] Le job python-ci exécute pytest --cov=src --cov-report=term-missing et affiche une couverture d'au moins 50 % au jalon M0, avec une cible d'au moins 80 % pour la fin du projet.
- [ ] Le job r-ci installe R 4.3, restaure l'environnement avec renv restore, puis lintr::lint_dir('src') exécuté par Rscript signale 0 erreur, le projet n'étant pas structuré en package R.
- [ ] Le job r-ci exécute les tests testthat du dossier tests et mesure la couverture des scripts R avec covr::file_coverage(), avec un minimum de 50 % au jalon M0 et une cible d'au moins 80 % pour la fin du projet.
- [ ] Le README contient un badge d'état du workflow servi par shields.io, repérable avec la commande grep 'shields.io.*github.*actions.*workflow' README.md, et ce badge renvoie vers la page Actions du dépôt.
- [ ] Une demande de fusion vide depuis une branche de développement vers main déclenche le workflow, qui se termine au vert en moins de 15 minutes, durée relevée dans les journaux de GitHub Actions.

**Comment vérifier**

1. Envoyer un commit sur la branche main avec git push origin main, puis ouvrir l'onglet Actions du dépôt et constater que le workflow se déclenche avec ses deux jobs.
2. Vérifier que le fichier ci.yml contient bien le déclencheur workflow_call.
3. Rechercher le badge dans le README avec grep puis cliquer dessus pour confirmer qu'il ouvre la page Actions.
4. Ouvrir une demande de fusion vide vers main et vérifier que les deux jobs passent au vert.
5. Relever dans les journaux la durée totale du workflow et confirmer qu'elle est inférieure à 15 minutes.

```bash
git push origin main
grep -A3 '^on:' .github/workflows/ci.yml
grep 'workflow_call' .github/workflows/ci.yml
grep 'shields.io.*github.*actions.*workflow' README.md
ruff check src/
pytest --cov=src --cov-report=term-missing
Rscript -e 'lintr::lint_dir("src")'
Rscript -e 'testthat::test_dir("tests")'
```

**Hors périmètre :** Ce ticket ne couvre ni le déploiement automatique sur le serveur, ni le relèvement du seuil de couverture à 80 % avant la fin du projet. Ces éléments seront traités dans les tickets de tests et de déploiement.

**Révisions :**

- Révision du 10/12/2026 : ajout du déclencheur workflow_call, nécessaire pour que le déploiement (#66) réutilise ce workflow ; lintr::lint_package() et covr::package_coverage() remplacés par lint_dir() et file_coverage(), car le code R n'est pas organisé en package.

---

### PULMO-005 · Fichier de configuration central avec validation de schéma

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M0
- **Dépendances :** PULMO-001 (Initialisation du dépôt Git et structure du projet), PULMO-002 (Configuration de l'environnement virtuel Python 3.11)

**Contexte**

Les paramètres du projet (départements, dates, adresses des interfaces de programmation, chemins de fichiers, réglages des modèles) sont utilisés par presque tous les scripts. Les écrire en dur dans le code les disperserait et rendrait les erreurs difficiles à repérer. Un fichier de configuration unique, validé automatiquement au chargement, garantit que tout le projet travaille avec les mêmes valeurs et qu'une faute de frappe est détectée immédiatement.

**Objectif**

Créer le fichier config/config.yaml centralisant tous les paramètres du projet, ainsi qu'un module Python qui le charge et le valide avec Pydantic, une bibliothèque de validation de données par schéma.

**Tâches**

- Rédiger le fichier config/config.yaml avec les huit départements d'Île-de-France 75, 77, 78, 91, 92, 93, 94 et 95, la période de la semaine ISO 2021-W01, première semaine publiée par Odissé (PULMO-006), à la dernière semaine publiée de 2026, et les adresses des interfaces de Odissé, Atmo, ERA5 (CDS), CAMS (ADS, pour le pollen), Sentinelles et INSEE.
- Définir dans ce fichier les chemins des dossiers de données, de modèles et de journaux, ainsi que les paramètres du modèle à retards distribués non linéaires (DLNM) : lags_max égal à 4, argvar_fun égal à ns avec argvar_df égal à 3, arglag_fun égal à poly avec arglag_degree égal à 2, time_df_per_year égal à 3, et les valeurs de référence (cen) de chaque polluant utilisées par crosspred.
- Définir les paramètres du modèle XGBoost avec n_estimators égal à 100, ainsi que le découpage temporel (fin de l'entraînement 2024-W52, début du test 2025-W01).
- Implémenter dans src/config/load_config.py la fonction load_config qui lit le fichier YAML, valide le schéma avec Pydantic, renvoie un dictionnaire et lève l'exception ConfigError si la configuration est invalide.
- Créer le fichier config.example.yaml, copie documentée du fichier de configuration qui sert de modèle aux autres contributeurs.
- Écrire les tests unitaires dans tests/test_config.py pour la configuration valide, le fichier absent, le champ manquant et le type invalide.

**Critères de validation**

- [ ] Le fichier config/config.yaml est un YAML valide, ce que prouve la commande yamllint config/config.yaml avec le code de sortie 0.
- [ ] Le fichier contient les sections obligatoires suivantes, à savoir une liste de 8 codes de départements sous forme de chaînes de 2 caractères, une plage de semaines ISO avec début et fin au format AAAA-Www, 6 adresses d'interfaces de programmation, les chemins de données, de modèles et de journaux, les paramètres du modèle DLNM (lags_max, argvar_fun, argvar_df, arglag_fun, arglag_degree, time_df_per_year et une valeur cen pour pm25, no2 et o3), ceux du modèle XGBoost et le découpage temporel.
- [ ] La validation Pydantic refuse un arglag_degree supérieur à lags_max, car un polynôme de retard ne peut pas avoir plus de coefficients que de retards observés.
- [ ] La fonction load_config() de src/config/load_config.py charge le YAML, valide le schéma Pydantic avec tous les champs requis, renvoie un dictionnaire et lève ConfigError si la configuration est invalide.
- [ ] Le fichier tests/test_config.py contient au moins 5 tests qui couvrent une configuration valide, un fichier absent, un champ manquant, un type invalide et un arglag_degree incompatible avec lags_max.
- [ ] La couverture de tests du module src/config/load_config.py est d'au moins 80 %.
- [ ] Le test de fumée python -c 'from src.config.load_config import load_config; c=load_config(); assert len(c["departements"])==8' se termine sans erreur.
- [ ] Le fichier config.example.yaml existe et contient les mêmes sections que config/config.yaml.

**Comment vérifier**

1. Lancer yamllint sur le fichier de configuration et vérifier que la commande ne signale aucune erreur.
2. Exécuter la commande Python qui appelle load_config et vérifier qu'elle affiche la liste ['75', '77', '78', '91', '92', '93', '94', '95'].
3. Lancer pytest sur tests/test_config.py avec l'option -v et vérifier que les 5 tests au minimum réussissent.
4. Supprimer volontairement un champ obligatoire du fichier et vérifier que load_config lève ConfigError avec un message clair, puis rétablir le champ.

```bash
yamllint config/config.yaml
python -c 'from src.config.load_config import load_config; c=load_config(); print(c["departements"])'
python -c 'from src.config.load_config import load_config; c=load_config(); assert len(c["departements"])==8'
pytest tests/test_config.py -v --cov=src/config
```

**Hors périmètre :** Ce ticket ne couvre pas la récupération effective des données depuis les interfaces de programmation, ni la gestion de secrets comme les clés d'accès. Ces points relèvent des tickets d'ingestion.

**Révisions :**

- Révision du 10/12/2026 : paramètres DLNM alignés sur la spécification corrigée des tickets #26 et #27 (ns df=3, poly degré 2, 3 degrés de liberté par an pour le temps, valeurs de référence cen) ; période exprimée en semaines ISO ; ajout de l'adresse CAMS pour le pollen (#77) et du découpage temporel ; codes de départements en chaînes pour correspondre au type VARCHAR(2) de la base.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

## Epic 2-Sanit

### PULMO-006 · Vérification des taux et des effectifs de passages aux urgences et décision méthodologique

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M1
- **Dépendances :** PULMO-005 (Fichier de configuration central avec validation de schéma)

**Contexte**

Les données sanitaires d'Odissé fournissent des taux de passages aux urgences pour asthme pour 100 000 passages, et non des effectifs bruts. Ce choix de nature de données conditionne le type de modèle statistique utilisable : un modèle de Poisson avec décalage (offset) exige des effectifs et un dénominateur, alors qu'un modèle gaussien s'applique à un taux transformé. Il faut donc trancher cette question avant de construire les modèles, et la documenter pour que la décision reste traçable.

**Objectif**

Vérifier les champs réellement disponibles dans l'interface de programmation d'Odissé, chercher un jeu de données complémentaire contenant des effectifs, puis documenter la décision méthodologique retenue pour le modèle à retards distribués non linéaires (DLNM).

**Tâches**

- Interroger l'interface de programmation d'Odissé pour le jeu de données asthme-passages-aux-urgences-et-actes-sos-medecins-dep et sauvegarder un échantillon JSON dans data/api_tests/oscour_sample.json.
- Lister les champs disponibles et déterminer s'ils fournissent des taux pour 100 000 passages, des effectifs ou un dénominateur.
- Rechercher un jeu de données complémentaire contenant des effectifs ou un dénominateur d'activité des urgences.
- Analyser l'échantillon pour calculer la médiane des taux et examiner la distribution de log(taux + 1), c'est-à-dire du logarithme du taux auquel on ajoute 1 pour éviter le logarithme de zéro, avec un test de normalité de Shapiro et Wilk et un histogramme.
- Rédiger le document docs/decisions/oscour_taux_vs_effectifs.md qui consigne la nature des données, la décision pour le MVP, les alternatives et les analyses de sensibilité prévues.
- Planifier deux analyses de sensibilité, une régression quasi-binomiale sur la proportion taux divisé par 100 000 et une régression bêta avec le package R betareg.

**Critères de validation**

- [ ] La commande curl 'https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/asthme-passages-aux-urgences-et-actes-sos-medecins-dep/exports/json?limit=10' renvoie du JSON valide et la réponse est sauvegardée dans data/api_tests/oscour_sample.json.
- [ ] Le document docs/decisions/oscour_taux_vs_effectifs.md contient au moins 50 lignes, ce que confirme la commande wc -l.
- [ ] Ce document décrit la nature des données comme des taux pour 100 000 passages, précise que le dénominateur est l'activité des urgences toutes causes confondues, et énonce la décision du MVP, qui est un modèle gaussien sur log(taux + 1).
- [ ] Ce document justifie la constante ajoutée dans la transformation logarithmique en s'appuyant sur la médiane observée des taux, qui doit être très supérieure à cette constante, et présente comme alternative après le MVP l'usage d'effectifs avec un modèle de Poisson et un décalage, selon la convention de Santé publique France.
- [ ] L'analyse préliminaire de l'échantillon indique la médiane des taux, qui doit être d'au moins 500 pour 100 000 pour que la constante soit négligeable, ainsi que le résultat du test de Shapiro et Wilk et l'histogramme de log(taux + 1), rapportés tels qu'observés quelle que soit l'issue.
- [ ] Le document planifie les deux analyses de sensibilité, une régression quasi-binomiale sur la proportion taux divisé par 100 000 et une régression bêta avec le package R betareg.
- [ ] Le document retient la classe d'âge « Tous âges » pour le MVP par agrégation et prévoit la classe « 00-14 ans » après le MVP si l'effectif est d'au moins 30, ce que vérifie la commande grep 'Tous âges' docs/decisions/.

**Comment vérifier**

1. Exécuter la requête curl et vérifier qu'elle renvoie un JSON non vide, puis contrôler la présence du fichier data/api_tests/oscour_sample.json.
2. Compter les lignes du document de décision avec wc -l et vérifier que le résultat est d'au moins 50.
3. Compter avec grep les lignes du document qui contiennent les expressions taux pour 100000 passages, gaussien, log(taux+1) et quasi-binomial, et vérifier que le total est d'au moins 4.
4. Relire la section sur la transformation et vérifier que la médiane, le test de normalité et l'histogramme y figurent avec leurs valeurs observées.
5. Rechercher l'expression Tous âges dans docs/decisions/ et vérifier qu'elle est présente.

```bash
curl 'https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/asthme-passages-aux-urgences-et-actes-sos-medecins-dep/exports/json?limit=10' -o data/api_tests/oscour_sample.json
wc -l docs/decisions/oscour_taux_vs_effectifs.md
grep -E '(taux pour 100000 passages|gaussien|log\(taux\+1\)|quasi-binomial)' docs/decisions/oscour_taux_vs_effectifs.md | wc -l
grep 'Tous âges' docs/decisions/oscour_taux_vs_effectifs.md
ls data/api_tests/oscour_sample.json
```

**Hors périmètre :** Ce ticket ne couvre pas le téléchargement complet des données, ni l'ajustement des modèles. Il se limite à l'analyse de la nature des données et à la décision méthodologique.

---

### PULMO-007 · Téléchargement des taux hebdomadaires d'asthme aux urgences en Île-de-France

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M1
- **Dépendances :** PULMO-005 (Fichier de configuration central avec validation de schéma), PULMO-006 (Vérification des taux et des effectifs de passages aux urgences et décision méthodologique)

**Contexte**

Les taux hebdomadaires de passages aux urgences pour asthme constituent la variable à expliquer de tout le projet. Odissé les publie par département et par semaine, en taux pour 100 000 passages aux urgences, pour la classe d'âge « Tous âges ». Un téléchargement automatisé, fiable face aux pannes réseau et reproductible, est la première brique du pipeline de données.

**Objectif**

Écrire un script Python qui télécharge, pour les 8 départements d'Île-de-France et pour les semaines de 2021 à 2026, le taux de passages pour asthme, de façon robuste, idempotente et journalisée.

**Tâches**

- Implémenter src/ingestion/fetch_oscour.py pour télécharger via l'interface d'Odissé le champ taux_passages_asthme_sau, pour les départements 75, 77, 78, 91, 92, 93, 94 et 95, de la semaine ISO 2021-W01, première semaine publiée par Odissé, à la dernière semaine publiée, pour la classe d'âge « Tous âges ».
- Noter qu'Odissé ne publie rien avant 2021-W01, que l'année ISO 2026 compte 53 semaines et que les dernières semaines de 2026 ne sont pas encore publiées, soit environ 309 semaines sur la période (2021-W01 à 2026-W49).
- Lire les paramètres depuis config/config.yaml grâce à l'option --config.
- Ajouter une reprise automatique avec attente croissante, c'est-à-dire quatre tentatives espacées de 4, 8, 16 et 32 secondes en cas d'échec réseau, d'erreur 429 ou d'erreur 5xx.
- Garantir l'idempotence, c'est-à-dire qu'une seconde exécution sur les mêmes données sources produit exactement le même fichier data/raw/oscour/oscour_brut.csv, trié par departement puis par semaine.
- Écrire des journaux au format JSON Lines, un objet JSON par ligne, dans logs/fetch_oscour.log.
- Écrire les tests dans tests/test_fetch_oscour.py avec une interface simulée.

**Critères de validation**

- [ ] La commande python src/ingestion/fetch_oscour.py --config config/config.yaml se termine avec le code de sortie 0 en moins de 5 minutes.
- [ ] Le fichier data/raw/oscour/oscour_brut.csv contient entre 2400 et 2560 lignes selon wc -l, soit 8 départements multipliés par environ 300 à 320 semaines selon la dernière semaine publiée (2472 lignes pour 2021-W01 à 2026-W49).
- [ ] Le fichier contient les champs semaine au format ISO 8601 AAAA-Www comme 2026-W49, departement parmi les codes 75 à 95 stockés en chaîne de 2 caractères, sursaud_cl_age_gene égal à « Tous âges », taux_passages_asthme_sau décimal supérieur ou égal à 0 et date_complet qui est le lundi de la semaine au format AAAA-MM-JJ.
- [ ] Les valeurs manquantes représentent moins de 2 % des cellules, ce que vérifie un calcul pandas qui affiche une valeur inférieure à 0.02.
- [ ] Deux exécutions successives, à quelques minutes d'intervalle, produisent des fichiers data/raw/oscour/oscour_brut.csv dont les empreintes md5sum sont identiques. Une différence due à une révision des données par Santé publique France entre deux exécutions éloignées n'est pas une erreur et est signalée dans les journaux.
- [ ] Le fichier logs/fetch_oscour.log est au format JSON Lines avec au moins 10 lignes, chacune contenant un horodatage ISO 8601, un niveau, un message, nb_lignes_downloaded et duree_secondes.
- [ ] Avec une adresse invalide placée temporairement dans la configuration, les journaux montrent 4 tentatives espacées d'environ 4, 8, 16 et 32 secondes, mesurées sur les horodatages.
- [ ] Le fichier tests/test_fetch_oscour.py contient au moins 5 tests (configuration valide, interface simulée avec réponse 200, interface simulée avec erreur 500 et reprise, idempotence, valeurs manquantes) pour une couverture d'au moins 80 %. Ce fichier est complété par le ticket PULMO-057.

**Comment vérifier**

1. Lancer le script, relever sa durée et compter les lignes du fichier produit avec wc -l.
2. Charger le fichier avec pandas et vérifier qu'il contient 8 départements, au moins 300 semaines distinctes et des semaines au format AAAA-Www.
3. Calculer la proportion de valeurs manquantes et vérifier qu'elle est inférieure à 0.02.
4. Lancer le script deux fois en enregistrant à chaque fois l'empreinte md5sum, puis comparer les deux empreintes avec diff.
5. Relire les journaux et le test d'adresse invalide pour confirmer les intervalles de reprise.

```bash
python src/ingestion/fetch_oscour.py --config config/config.yaml
wc -l data/raw/oscour/oscour_brut.csv
python -c 'import pandas as pd; df=pd.read_csv("data/raw/oscour/oscour_brut.csv", dtype={"departement": str}); assert df.departement.nunique()==8; assert df.semaine.nunique()>=300; assert df.semaine.str.match(r"^\d{4}-W\d{2}$").all()'
python -c 'import pandas as pd; df=pd.read_csv("data/raw/oscour/oscour_brut.csv"); print(df.isna().sum().sum()/(df.shape[0]*df.shape[1]))'
md5sum data/raw/oscour/oscour_brut.csv > /tmp/md5_1
python src/ingestion/fetch_oscour.py --config config/config.yaml
md5sum data/raw/oscour/oscour_brut.csv > /tmp/md5_2
diff /tmp/md5_1 /tmp/md5_2
pytest tests/test_fetch_oscour.py -v --cov=src.ingestion.fetch_oscour
```

**Hors périmètre :** Ce ticket ne couvre pas le nettoyage des données, ni la détection des valeurs aberrantes, ni le téléchargement des autres classes d'âge. Ces sujets sont traités dans les tickets suivants.

**Révisions :**

- Révision du 10/12/2026 : format de semaine unifié en ISO 8601 AAAA-Www (au lieu de AAAA-Sww) pour tout le projet ; prise en compte des 53 semaines de 2020 et 2026 et des semaines de fin 2026 non encore publiées ; idempotence précisée face aux révisions de données par Santé publique France ; codes de départements en chaînes.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards) ; commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.

---

### PULMO-008 · Nettoyage des données d'asthme aux urgences, cohérence temporelle, valeurs aberrantes et valeurs masquées

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M2
- **Dépendances :** PULMO-007 (Téléchargement des taux hebdomadaires d'asthme aux urgences en Île-de-France)

**Contexte**

Les données brutes d'Odissé peuvent contenir des semaines manquantes, des valeurs extrêmes et des valeurs masquées. Le secret statistique, appliqué en amont par l'éditeur, masque les effectifs inférieurs à 11, ce qui peut produire des taux nuls ou absents dans les petits ensembles. Un nettoyage tracé et chiffré protège les modèles contre des biais silencieux et rend les choix de traitement vérifiables.

**Objectif**

Nettoyer les données d'asthme aux urgences en contrôlant la cohérence temporelle, en signalant les valeurs aberrantes et en traitant les valeurs masquées selon leur proportion, puis produire un rapport de qualité.

**Tâches**

- Implémenter src/processing/clean_oscour.py qui lit les données brutes et produit data/clean/oscour_clean.csv.
- Contrôler pour chaque département la cohérence temporelle en repérant les semaines manquantes et les trous de plus de deux semaines consécutives.
- Calculer le score Z de chaque taux, c'est-à-dire son écart à la moyenne exprimé en écarts types, et signaler dans une colonne booléenne is_outlier les valeurs dont le score dépasse 3, sans les supprimer.
- Quantifier par département les valeurs masquées, nulles ou manquantes, après vérification dans la documentation d'Odissé du codage du secret statistique, puis appliquer le traitement décidé selon la proportion observée.
- Rédiger le rapport docs/rapports/qualite_oscour.md avec des tableaux de statistiques par département.
- Écrire les tests dans tests/test_clean_oscour.py.

**Critères de validation**

- [ ] La commande python src/processing/clean_oscour.py se termine avec le code de sortie 0 et produit le fichier data/clean/oscour_clean.csv.
- [ ] Pour chaque département, les semaines manquantes sont identifiées et aucun trou de plus de 2 semaines consécutives n'existe, sauf s'il est documenté dans le rapport, sachant qu'aucun trou de ce type n'est attendu en Île-de-France.
- [ ] Une colonne booléenne is_outlier signale les taux dont le score Z dépasse 3, ces valeurs sont conservées, et la proportion de valeurs signalées est inférieure à 1 %, ce que vérifie df.is_outlier.mean() inférieur à 0.01.
- [ ] Les lignes dont le taux est nul ou absent, ou égal à une valeur sentinelle, sont comptées par département, puis traitées selon la proportion observée, c'est-à-dire par imputation par la médiane du département en dessous de 2 %, par exclusion des lignes entre 2 % et 5 %, et par conservation avec une colonne is_masked au-dessus de 5 %, et la décision figure dans la section « Traitement valeurs masquées » du rapport.
- [ ] Le rapport docs/rapports/qualite_oscour.md compte au moins 80 lignes et contient les sections Couverture par département, Valeurs manquantes, Valeurs aberrantes, Valeurs masquées et traitement, et Départements exclus, avec des tableaux Markdown donnant par département le nombre de valeurs manquantes, d'outliers, de valeurs masquées et le pourcentage de couverture.
- [ ] Un département est exclu si sa couverture est inférieure à 80 %, la liste figure dans la section « Départements exclus » du rapport et aucun département d'Île-de-France n'est attendu dans cette liste, tous devant dépasser 85 % de couverture.
- [ ] Le fichier data/clean/oscour_clean.csv contient entre 2400 et 2560 lignes après traitement des valeurs masquées et son empreinte md5sum diffère de celle de oscour_brut.csv.
- [ ] Le fichier tests/test_clean_oscour.py contient au moins 6 tests (cohérence temporelle, outliers par score Z, règle des effectifs inférieurs à 11, rapport créé, départements conservés, idempotence du nettoyage) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur et crée le fichier propre.
2. Compter les lignes du fichier propre avec wc -l et du rapport avec wc -l, et vérifier les seuils de 2400 à 2560 et de 80 lignes minimum.
3. Rechercher avec grep la section Départements exclus du rapport et lire la liste qu'elle contient.
4. Calculer la proportion d'outliers et vérifier qu'elle est inférieure à 1 %.
5. Lancer pytest avec mesure de couverture et vérifier que les 6 tests au minimum réussissent.

```bash
python src/processing/clean_oscour.py
wc -l data/clean/oscour_clean.csv
wc -l docs/rapports/qualite_oscour.md
grep 'Départements exclus' docs/rapports/qualite_oscour.md
python -c 'import pandas as pd; df=pd.read_csv("data/clean/oscour_clean.csv"); assert df.is_outlier.mean()<0.01'
pytest tests/test_clean_oscour.py -v --cov=src.processing.clean_oscour
```

**Hors périmètre :** Ce ticket ne couvre pas la fusion avec les données de pollution ou de météo, ni la construction de variables dérivées. Il ne traite que le nettoyage des données sanitaires.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards) ; commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.

---

## Epic 3-Pollu

### PULMO-009 · Téléchargement et agrégation hebdomadaire départementale de la pollution de l'air

- **Estimation :** L
- **Priorité :** MVP
- **Jalon :** M1-M2
- **Dépendances :** PULMO-005 (Fichier de configuration central avec validation de schéma)

**Contexte**

La pollution de l'air est l'exposition principale étudiée par PulmoAI. Les données sanitaires sont hebdomadaires et départementales, il faut donc des concentrations quotidiennes de particules fines PM2.5, de dioxyde d'azote NO2 et d'ozone O3 agrégées dans l'espace et dans le temps pour obtenir des séries comparables, sans introduire de biais par des semaines trop peu documentées. Avant de coder, il faut vérifier que la source visée fournit bien des concentrations et pas seulement des indices de qualité de l'air.

**Objectif**

Vérifier la source des concentrations, télécharger les concentrations quotidiennes de PM2.5, de NO2 et d'O3 pour l'Île-de-France de 2021 à 2026, puis les agréger par département et par semaine dans data/clean/pollution_semaine.csv.

**Tâches**

- Interroger l'interface Atmo Data et vérifier si elle fournit des concentrations quotidiennes en microgrammes par mètre cube par commune ou par station pour PM2.5, NO2 et O3, ou seulement l'indice ATMO et ses sous-indices par classes. Sauvegarder un échantillon dans data/api_tests/atmo_sample.json.
- Rédiger docs/decisions/source_pollution.md avec le résultat. Si Atmo Data ne fournit pas de concentrations, retenir une alternative documentée, par exemple les données ouvertes d'Airparif (concentrations mesurées ou modélisées) ou la réanalyse européenne de qualité de l'air de Copernicus CAMS (grille d'environ 0,1 degré).
- Implémenter src/ingestion/fetch_atmo.py pour télécharger, depuis la source retenue, les concentrations quotidiennes de PM2.5, NO2 et O3 pour l'Île-de-France de 2021 à 2026. Le nom du script est conservé même si la source finale est Airparif ou CAMS.
- Implémenter src/processing/aggregate_pollution.py pour passer de la commune, de la station ou de la maille au département, par une moyenne pondérée par la population communale tirée de src/data/population_communes_idf.csv (INSEE) pour des données communales, ou par la surface d'intersection pour des données en grille.
- Prévoir un repli sur la moyenne simple si la pondération échoue et consigner ce repli dans les journaux.
- Agréger les valeurs quotidiennes par semaine ISO du lundi au dimanche avec une moyenne arithmétique, qui vaut NaN, c'est-à-dire valeur manquante, si moins de 4 jours sont disponibles dans la semaine. Aucune imputation n'est faite à ce stade.
- Contrôler les plages physiques des concentrations et signaler dans les journaux les valeurs au-delà du 99,9e percentile.
- Écrire les tests dans tests/test_pollution.py avec une interface simulée.

**Critères de validation**

- [ ] Le document docs/decisions/source_pollution.md indique la nature des données de la source testée (concentrations ou indices), la source retenue, sa résolution spatiale et temporelle, et ses limites.
- [ ] Le pipeline complet formé de src/ingestion/fetch_atmo.py puis de src/processing/aggregate_pollution.py se termine sans erreur en moins de 15 minutes au total, hors premier téléchargement d'une réanalyse CAMS si cette source est retenue.
- [ ] Avant l'agrégation hebdomadaire, chaque combinaison de polluant et de département couvre au moins 95 % des jours de la période d'étude (2021-W01 à la dernière semaine publiée), ce que montrent les journaux.
- [ ] L'agrégation spatiale utilise une moyenne pondérée par la population communale ou par la surface, ou une moyenne simple si la pondération échoue, ce repli étant documenté dans les journaux.
- [ ] L'agrégation temporelle calcule la moyenne de chaque polluant par semaine ISO du lundi au dimanche et donne NaN si moins de 4 jours sont disponibles dans la semaine.
- [ ] Le fichier data/clean/pollution_semaine.csv contient 8 départements sur les semaines de 2021-W01 à la dernière semaine publiée, soit entre 2400 et 2560 lignes selon wc -l (2473, en-tête compris, pour 2026-W49), avec les 8 colonnes semaine au format AAAA-Www, departement, pm25_mean, no2_mean, o3_mean, pm25_std, no2_std et o3_std.
- [ ] La proportion de valeurs manquantes après agrégation est inférieure à 3 %, c'est-à-dire que la somme des valeurs manquantes des 6 colonnes numériques divisée par le nombre de lignes multiplié par 6 est inférieure à 0.03.
- [ ] Les plages physiques sont vérifiées avec les bornes de 0 à 150 microgrammes par mètre cube pour PM2.5, de 0 à 200 pour NO2 et de 0 à 180 pour O3, et les valeurs au-delà du 99,9e percentile sont signalées dans les journaux.
- [ ] Le fichier tests/test_pollution.py contient au moins 7 tests (interface simulée, agrégation spatiale, agrégation temporelle, plages, valeurs manquantes conservées en NaN, idempotence, couverture) pour une couverture d'au moins 80 %. Ce fichier est complété par le ticket PULMO-057.

**Comment vérifier**

1. Lire docs/decisions/source_pollution.md et vérifier que la source retenue fournit bien des concentrations.
2. Lancer les deux scripts à la suite, relever la durée totale et vérifier qu'elle est inférieure à 15 minutes.
3. Compter les lignes du fichier produit avec wc -l et vérifier que le résultat est compris entre 2400 et 2560.
4. Charger le fichier avec pandas et vérifier qu'il contient 8 colonnes et que la proportion de valeurs manquantes est inférieure à 3 %.
5. Lire les journaux pour confirmer la couverture quotidienne d'au moins 95 % et l'éventuel repli sur la moyenne simple.
6. Lancer pytest et vérifier que les 7 tests au minimum réussissent.

```bash
python src/ingestion/fetch_atmo.py && python src/processing/aggregate_pollution.py
wc -l data/clean/pollution_semaine.csv
python -c 'import pandas as pd; df=pd.read_csv("data/clean/pollution_semaine.csv"); assert df.shape[1]==8; num=["pm25_mean","no2_mean","o3_mean","pm25_std","no2_std","o3_std"]; assert df[num].isna().sum().sum()/(len(df)*6)<0.03'
pytest tests/test_pollution.py -v --cov=src
```

**Hors périmètre :** Ce ticket ne couvre ni les autres polluants, ni les données horaires, ni l'estimation de l'exposition individuelle, ni le pollen (ticket PULMO-077). Il se limite aux trois polluants retenus pour le MVP.

**Révisions :**

- Révision du 10/12/2026 : ajout d'une vérification préalable de la source (Atmo Data peut ne fournir que des indices et non des concentrations) avec alternatives Airparif ou CAMS ; agrégation par surface pour les données en grille ; absence d'imputation explicitée ; calcul du taux de valeurs manquantes rapporté au nombre réel de lignes.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

### PULMO-077 · Téléchargement et agrégation hebdomadaire départementale des concentrations de pollen

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M1-M2
- **Dépendances :** PULMO-005 (Fichier de configuration central avec validation de schéma), PULMO-010 (Téléchargement et agrégation hebdomadaire départementale de la météo ERA5)

**Contexte**

Le README du projet annonce le pollen parmi les facteurs étudiés, mais aucun ticket ne le traitait. Or les pollens de graminées et de bouleau sont parmi les principaux déclencheurs de crises d'asthme au printemps et au début de l'été, période où l'ozone est aussi élevé. Sans le pollen, une partie de son effet risque d'être attribuée à tort à l'ozone. Copernicus CAMS publie des concentrations de pollen modélisées sur une grille européenne, ce qui permet de les agréger comme la pollution et la météo.

**Objectif**

Vérifier la disponibilité des données de pollen pour l'Île-de-France sur la période d'étude (2021-W01 à la dernière semaine publiée), les télécharger, puis les agréger par département et par semaine dans data/clean/pollen_semaine.csv, avec une décision documentée sur leur usage dans les modèles.

**Tâches**

- Vérifier dans le catalogue Copernicus ADS (Atmosphere Data Store) quelles espèces de pollen et quelles années sont disponibles dans les réanalyses ou analyses régionales européennes CAMS (au minimum graminées et bouleau, et si possible aulne, armoise, ambroisie et olivier), puis consigner le résultat dans docs/decisions/source_pollen.md.
- Si CAMS ne couvre pas toute la période, documenter l'alternative retenue (par exemple les comptes polliniques du RNSA, sous réserve des conditions d'accès) ou l'absence de données pour les années manquantes.
- Implémenter src/ingestion/fetch_pollen.py pour télécharger via l'interface ADS les concentrations de pollen quotidiennes ou horaires sur la grille couvrant 48 à 49,5 degrés nord et 1,5 à 3,5 degrés est, avec la clé d'accès ADS lue dans ~/.cdsapirc ou dans une variable d'environnement.
- Implémenter src/processing/aggregate_pollen.py qui agrège par département avec la même méthode spatiale que la météo (moyenne pondérée par la surface d'intersection des mailles avec le polygone, ticket PULMO-010), puis par semaine ISO du lundi au dimanche.
- Produire la variable pollen_total (somme des espèces disponibles) et une colonne par espèce.
- Écrire les tests dans tests/test_pollen.py avec une interface simulée.

**Critères de validation**

- [ ] Le document docs/decisions/source_pollen.md liste les espèces et les années disponibles, la résolution de la grille, la source retenue et les limites, et il conclut sur l'usage du pollen dans le modèle principal ou seulement en analyse de sensibilité.
- [ ] La commande python src/ingestion/fetch_pollen.py && python src/processing/aggregate_pollen.py se termine avec le code de sortie 0 en moins de 30 minutes.
- [ ] Le fichier data/clean/pollen_semaine.csv contient 8 départements sur les semaines disponibles, avec les colonnes semaine au format ISO AAAA-Www, departement, pollen_total et une colonne par espèce nommée pollen_<espece>, en grains par mètre cube.
- [ ] Les concentrations sont toutes supérieures ou égales à 0, et les valeurs au-delà du 99,9e centile sont signalées dans les journaux.
- [ ] La proportion de valeurs manquantes de pollen_total sur la période d'étude (2021-W01 à la dernière semaine publiée) est calculée et rapportée. Si elle est inférieure à 10 %, le pollen entre dans le modèle principal du DLNM (ticket PULMO-027), sinon il est utilisé en analyse de sensibilité (ticket PULMO-031), et cette décision figure dans le document de décision.
- [ ] Le fichier tests/test_pollen.py contient au moins 5 tests (interface simulée, agrégation spatiale, agrégation temporelle, valeurs négatives rejetées, idempotence) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lire le document de décision et vérifier qu'il indique les espèces, les années et l'usage retenu.
2. Lancer les deux scripts et vérifier qu'ils se terminent sans erreur.
3. Charger le fichier avec pandas, vérifier les colonnes, l'absence de valeurs négatives et afficher la proportion de valeurs manquantes.
4. Lancer pytest et vérifier que les 5 tests au minimum réussissent.

```bash
python src/ingestion/fetch_pollen.py && python src/processing/aggregate_pollen.py
python -c 'import pandas as pd; df=pd.read_csv("data/clean/pollen_semaine.csv"); assert df.departement.nunique()==8; assert (df.filter(like="pollen_")>=0).all().all(); print(df.pollen_total.isna().mean())'
pytest tests/test_pollen.py -v --cov=src
```

**Hors périmètre :** Ce ticket ne couvre pas les prévisions de pollen, ni les indices de risque allergique publiés par d'autres organismes. Il se limite aux concentrations observées ou réanalysées.

**Révisions :**

- Ticket ajouté le 10/12/2026 lors de la revue du backlog : le pollen figurait dans le README mais dans aucun ticket.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

## Epic 4-Meteo

### PULMO-010 · Téléchargement et agrégation hebdomadaire départementale de la météo ERA5

- **Estimation :** L
- **Priorité :** MVP
- **Jalon :** M1-M2
- **Dépendances :** PULMO-005 (Fichier de configuration central avec validation de schéma)

**Contexte**

La température et l'humidité modifient à la fois la pollution et la santé respiratoire. Elles doivent donc être prises en compte dans les modèles pour ne pas attribuer à la pollution un effet qui vient du climat. ERA5 est une réanalyse météorologique du centre européen Copernicus qui fournit des valeurs horaires sur une grille de 0,25 degré, qu'il faut ramener aux départements et aux semaines. ERA5 ne fournit pas directement l'humidité relative à 2 mètres : elle se calcule à partir de la température et de la température du point de rosée à 2 mètres.

**Objectif**

Télécharger la température et la température du point de rosée à 2 mètres horaires d'ERA5 pour l'Île-de-France de 2021 à 2026, calculer l'humidité relative, puis agréger par département et par semaine dans data/clean/meteo_semaine.csv.

**Tâches**

- Implémenter src/ingestion/fetch_era5.py pour télécharger via l'interface CDS de Copernicus les variables 2m_temperature (t2m) et 2m_dewpoint_temperature (d2m) du jeu reanalysis-era5-single-levels, horaires, sur la grille de 0,25 degré couvrant 48 à 49,5 degrés nord et 1,5 à 3,5 degrés est, de 2021 à 2026.
- Configurer la clé d'accès CDS dans le fichier ~/.cdsapirc ou dans une variable d'environnement.
- Calculer l'humidité relative horaire à partir de t2m et d2m avec la formule de Magnus, en pourcentage, et la borner à 100 %.
- Implémenter src/processing/aggregate_meteo.py qui calcule pour chaque département une moyenne des mailles pondérée par la surface d'intersection de chaque maille avec le polygone du département, tiré de data/geo/departements_idf.geojson obtenu depuis IGN ADMIN EXPRESS, OpenStreetMap ou data.gouv.fr. Cette méthode est nécessaire car Paris (75) et les départements de petite couronne (92, 93, 94) sont trop petits pour contenir à coup sûr le centre d'une maille de 0,25 degré.
- Agréger les valeurs horaires par semaine du lundi 00 h au dimanche 23 h, avec la moyenne de la température en degrés Celsius et de l'humidité en pourcentage.
- Vérifier les plages physiques et signaler dans les journaux les valeurs qui en sortent.
- Écrire les tests dans tests/test_meteo.py avec une interface simulée.

**Critères de validation**

- [ ] Le pipeline formé de src/ingestion/fetch_era5.py puis de src/processing/aggregate_meteo.py se termine en moins de 30 minutes, l'interface CDS étant lente, avec une clé CDS configurée dans ~/.cdsapirc ou dans une variable d'environnement.
- [ ] Les fichiers NetCDF horaires data/raw/era5/t2m_*.nc et d2m_*.nc couvrent la période 2021 à 2026 et une grille englobant l'Île-de-France, entre 48 et 49,5 degrés nord et entre 1,5 et 3,5 degrés est.
- [ ] L'humidité relative est calculée avec la formule de Magnus, RH = 100 × exp(17,625 × Td / (243,04 + Td)) / exp(17,625 × T / (243,04 + T)), avec T et Td en degrés Celsius, et elle est comprise entre 0 et 100 %.
- [ ] Pour chaque département, l'agrégation spatiale est la moyenne des mailles pondérée par leur surface d'intersection avec le polygone du département, et chacun des 8 départements, y compris 75, 92, 93 et 94, reçoit au moins une maille de poids non nul, ce qu'un test vérifie.
- [ ] L'agrégation temporelle est la moyenne par semaine du lundi 00 h au dimanche 23 h de la température en degrés Celsius et de l'humidité en pourcentage.
- [ ] Le fichier data/clean/meteo_semaine.csv contient 8 départements sur les semaines de 2021-W01 à la dernière semaine publiée, soit entre 2400 et 2560 lignes selon wc -l (2473, en-tête compris, pour 2026-W49), avec les 6 colonnes semaine au format AAAA-Www, departement, temperature_mean, temperature_std, humidity_mean et humidity_std.
- [ ] Les plages physiques sont vérifiées avec une température de moins 10 à 40 degrés Celsius et une humidité de 10 à 100 %, et les valeurs hors plage sont signalées dans les journaux.
- [ ] La proportion de valeurs manquantes après agrégation est inférieure à 2 %, c'est-à-dire que la somme des NaN des colonnes de moyennes divisée par le nombre de lignes multiplié par 2 est inférieure à 0.02.
- [ ] Le fichier tests/test_meteo.py contient au moins 7 tests (interface ERA5 simulée, calcul de l'humidité relative, agrégation spatiale pondérée, présence d'une maille pour chaque département, agrégation temporelle, plages, idempotence) pour une couverture d'au moins 80 %. Ce fichier est complété par le ticket PULMO-057.

**Comment vérifier**

1. Lancer les deux scripts à la suite et vérifier que la durée totale est inférieure à 30 minutes.
2. Vérifier la présence des fichiers NetCDF t2m et d2m dans data/raw/era5 et le nombre de lignes de meteo_semaine.csv avec wc -l.
3. Charger le fichier avec pandas et vérifier qu'il a le nombre de colonnes attendu, que la température reste entre moins 10 et 40 degrés et que l'humidité reste entre 0 et 100 %.
4. Lire les journaux pour repérer les valeurs hors plage signalées.
5. Lancer pytest et vérifier que les 7 tests au minimum réussissent.

```bash
python src/ingestion/fetch_era5.py && python src/processing/aggregate_meteo.py
ls data/raw/era5
wc -l data/clean/meteo_semaine.csv
python -c 'import pandas as pd; df=pd.read_csv("data/clean/meteo_semaine.csv", dtype={"departement": str}); assert df.shape[1]==6; assert df.departement.nunique()==8; assert df.temperature_mean.between(-10,40).all(); assert df.humidity_mean.between(0,100).all()'
pytest tests/test_meteo.py -v --cov=src
```

**Hors périmètre :** Ce ticket ne couvre ni les autres variables météorologiques comme le vent, la pression ou les précipitations, ni la création de variables dérivées comme les vagues de chaleur. Elles pourront être ajoutées dans des tickets ultérieurs.

**Révisions :**

- Révision du 10/12/2026 : ERA5 ne fournit pas d'humidité relative à 2 m, elle est désormais calculée à partir du point de rosée (d2m) ; l'agrégation par centre de maille est remplacée par une pondération par surface d'intersection, car Paris et la petite couronne risquaient de ne recevoir aucune maille.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

## Epic 5-Confus

### PULMO-011 · Téléchargement de l'incidence hebdomadaire des infections respiratoires aiguës du réseau Sentinelles

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M1
- **Dépendances :** PULMO-005 (Fichier de configuration central avec validation de schéma)

**Contexte**

Les infections respiratoires aiguës, comme la grippe, la bronchiolite ou les rhumes, augmentent les passages aux urgences pour asthme en dehors de toute pollution. Les ignorer fausserait l'estimation de l'effet de la pollution, car l'épidémie saisonnière peut coïncider avec les pics de polluants. Le réseau Sentinelles publie une incidence hebdomadaire seulement au niveau régional, qui sert ici de variable de confusion approchée pour les 8 départements.

**Objectif**

Télécharger l'incidence hebdomadaire régionale des infections respiratoires aiguës pour l'Île-de-France de 2021 à 2026, puis la répliquer sur les 8 départements dans data/clean/sentinelles_semaine.csv.

**Tâches**

- Implémenter src/ingestion/fetch_sentinelles.py pour télécharger via l'interface du réseau Sentinelles l'incidence hebdomadaire régionale des infections respiratoires aiguës pour l'Île-de-France de 2021 à 2026.
- Répliquer l'incidence régionale sur chacun des 8 départements 75, 77, 78, 91, 92, 93, 94 et 95, puisqu'elle sert de variable approchée au niveau départemental.
- Produire le fichier data/clean/sentinelles_semaine.csv avec les champs semaine, departement, ira_incidence_regional et source.
- Lire les paramètres depuis config/config.yaml grâce à l'option --config.
- Écrire les tests dans tests/test_sentinelles.py avec une interface simulée.

**Critères de validation**

- [ ] La commande python src/ingestion/fetch_sentinelles.py --config config/config.yaml se termine avec le code de sortie 0 en moins de 3 minutes.
- [ ] Environ 309 lignes régionales pour l'Île-de-France, une par semaine de 2021-W01 à la dernière semaine publiée, sont téléchargées, puis répliquées sur les 8 départements pour donner 2472 lignes finales (2026-W49) à 2 % près.
- [ ] Le fichier contient les champs semaine au format ISO, departement parmi les codes 75 à 95, ira_incidence_regional exprimée en taux pour 100 000 habitants et répliquée sur tous les départements, et source égale à Sentinelles.
- [ ] La proportion de valeurs manquantes est inférieure à 5 %, c'est-à-dire que la somme des NaN divisée par le nombre de lignes fois 2 est inférieure à 0.05, seuil plus élevé car les données régionales hebdomadaires sont parfois incomplètes.
- [ ] Le fichier data/clean/sentinelles_semaine.csv contient entre 2400 et 2560 lignes selon wc -l.
- [ ] Les valeurs d'incidence sont toutes supérieures ou égales à 0, ce que vérifie la commande Python indiquée dans la procédure de vérification.
- [ ] Le fichier tests/test_sentinelles.py contient au moins 5 tests (interface simulée, réplication sur les départements, valeurs manquantes, plages d'incidence supérieures ou égales à 0, idempotence) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine en moins de 3 minutes sans erreur.
2. Compter les lignes du fichier avec wc -l et vérifier qu'elles sont entre 2400 et 2560.
3. Charger le fichier avec pandas et vérifier qu'il contient 8 départements et que l'incidence minimale est supérieure ou égale à 0.
4. Vérifier que la proportion de valeurs manquantes est inférieure à 5 %.
5. Lancer pytest et vérifier que les 5 tests au minimum réussissent.

```bash
python src/ingestion/fetch_sentinelles.py --config config/config.yaml
wc -l data/clean/sentinelles_semaine.csv
python -c 'import pandas as pd; df=pd.read_csv("data/clean/sentinelles_semaine.csv"); assert df.departement.nunique()==8; assert df.ira_incidence_regional.min()>=0'
pytest tests/test_sentinelles.py -v --cov=src.ingestion.fetch_sentinelles
```

**Hors périmètre :** Ce ticket ne couvre pas la recherche de données d'infections respiratoires à l'échelle départementale. L'usage d'une valeur régionale comme variable approchée est une limite à documenter dans l'article.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards) ; commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.

---

### PULMO-012 · Téléchargement du calendrier des vacances scolaires des zones A, B et C

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M1
- **Dépendances :** PULMO-005 (Fichier de configuration central avec validation de schéma)

**Contexte**

Les vacances scolaires modifient les contacts entre enfants, donc la circulation des virus respiratoires, ainsi que les déplacements et l'exposition à la pollution. Elles constituent donc une variable de confusion à contrôler dans les modèles. Toute l'Île-de-France est en zone C, la variable ne varie donc que dans le temps et pas d'un département à l'autre.

**Objectif**

Télécharger le calendrier des vacances scolaires des zones A, B et C depuis data.gouv.fr, associer les 8 départements d'Île-de-France à la zone C et produire une variable hebdomadaire de vacances.

**Tâches**

- Implémenter src/ingestion/fetch_vacances.py pour télécharger le fichier CSV du calendrier scolaire des zones A, B et C depuis data.gouv.fr pour 2020 à 2026 et l'enregistrer dans data/raw/vacances_scolaires.csv.
- Associer chacun des départements 75, 77, 78, 91, 92, 93, 94 et 95 à la zone C.
- Produire le fichier data/clean/vacances_semaine.csv avec les colonnes semaine, departement, zone et vacances, cette dernière étant booléenne.
- Vérifier que la variable est identique pour tous les départements d'Île-de-France et ne varie que dans le temps.
- Écrire les tests dans tests/test_vacances.py.

**Critères de validation**

- [ ] La commande python src/ingestion/fetch_vacances.py se termine avec le code de sortie 0 en moins de 2 minutes.
- [ ] Le fichier data/raw/vacances_scolaires.csv contient les zones A, B et C et les dates de vacances de 2020 à 2026, avec data.gouv.fr comme source.
- [ ] Les 8 départements d'Île-de-France, soit 75, 77, 78, 91, 92, 93, 94 et 95, sont tous associés à la zone C, sans variation entre départements et avec une variation seulement dans le temps.
- [ ] Le fichier data/clean/vacances_semaine.csv contient 8 départements sur les semaines de 2021-W01 à la dernière semaine publiée, soit entre 2400 et 2560 lignes selon wc -l (2473, en-tête compris, pour 2026-W49), avec les colonnes semaine, departement, zone et vacances de type booléen.
- [ ] La colonne zone vaut C sur toutes les lignes du fichier data/clean/vacances_semaine.csv.
- [ ] Le fichier tests/test_vacances.py contient au moins 4 tests (téléchargement du CSV, association de la zone C aux 8 départements, format booléen, idempotence) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 2 minutes.
2. Compter les lignes du fichier hebdomadaire avec wc -l et vérifier qu'elles sont entre 2400 et 2560.
3. Charger le fichier avec pandas et vérifier qu'il contient 8 départements, que la colonne vacances est booléenne et que la zone est toujours C.
4. Lancer pytest et vérifier que les 4 tests au minimum réussissent.

```bash
python src/ingestion/fetch_vacances.py
wc -l data/clean/vacances_semaine.csv
python -c 'import pandas as pd; df=pd.read_csv("data/clean/vacances_semaine.csv"); assert df.departement.nunique()==8; assert df.vacances.dtype==bool; assert (df.zone=="C").all()'
pytest tests/test_vacances.py -v --cov=src.ingestion.fetch_vacances
```

**Hors périmètre :** Ce ticket ne couvre pas les vacances des autres régions ni les ponts. Il ne traite que le calendrier scolaire officiel pour l'Île-de-France.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards) ; commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.

---

### PULMO-013 · Génération des jours fériés français de 2020 à 2026

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M1
- **Dépendances :** aucune

**Contexte**

Les jours fériés modifient le recours aux urgences, car les cabinets de ville sont fermés, et les déplacements, donc l'exposition à la pollution. Ils sont aussi une variable de confusion à contrôler dans les modèles. Le package Python holidays fournit le calendrier officiel sans téléchargement externe, ce qui rend ce ticket indépendant des autres.

**Objectif**

Générer la liste des jours fériés français de 2020 à 2026 avec le package holidays, puis produire une variable hebdomadaire indiquant la présence d'au moins un jour férié dans la semaine.

**Tâches**

- Implémenter src/ingestion/generate_feries.py qui génère les jours fériés avec holidays.France(years=range(2020,2027)).
- Écrire le fichier data/raw/jours_feries.csv avec les colonnes date au format AAAA-MM-JJ et nom_ferie.
- Associer chaque jour férié à sa semaine ISO.
- Produire le fichier data/clean/feries_semaine.csv avec les colonnes semaine, departement et ferie, cette dernière valant vrai si au moins un jour férié tombe dans la semaine, pour chacun des 8 départements.
- Écrire les tests dans tests/test_feries.py.

**Critères de validation**

- [ ] La commande python src/ingestion/generate_feries.py se termine avec le code de sortie 0 en moins de 1 minute.
- [ ] Le fichier data/raw/jours_feries.csv contient entre 75 et 85 lignes selon wc -l, soit 11 à 12 jours fériés par an sur 7 ans, avec les colonnes date au format AAAA-MM-JJ et nom_ferie.
- [ ] Le script utilise le package holidays avec import holidays puis fr_holidays = holidays.France(years=range(2020,2027)).
- [ ] Le fichier data/clean/feries_semaine.csv contient 8 départements sur les semaines de 2021-W01 à la dernière semaine publiée, soit entre 2400 et 2560 lignes selon wc -l (2473, en-tête compris, pour 2026-W49), avec les colonnes semaine, departement et ferie de type booléen.
- [ ] La colonne ferie vaut vrai si et seulement si la semaine ISO contient au moins un jour férié.
- [ ] Le fichier tests/test_feries.py contient au moins 4 tests (génération avec holidays, nombre de jours fériés par an d'environ 11 à 12, association à la semaine, format booléen) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 1 minute.
2. Compter les lignes du fichier des jours fériés avec wc -l et vérifier qu'elles sont entre 75 et 85.
3. Compter les lignes du fichier hebdomadaire avec wc -l et vérifier qu'elles sont entre 2400 et 2560.
4. Charger le fichier hebdomadaire avec pandas et vérifier que la colonne ferie est de type booléen.
5. Lancer pytest et vérifier que les 4 tests au minimum réussissent.

```bash
python src/ingestion/generate_feries.py
wc -l data/raw/jours_feries.csv
wc -l data/clean/feries_semaine.csv
python -c 'import pandas as pd; df=pd.read_csv("data/clean/feries_semaine.csv"); assert df.ferie.dtype==bool'
pytest tests/test_feries.py -v --cov=src.ingestion.generate_feries
```

**Hors périmètre :** Ce ticket ne couvre ni les jours fériés propres à l'Alsace-Moselle, ni les ponts, ni les jours de grève. Seul le calendrier national est utilisé.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards) ; commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.

---

### PULMO-014 · Téléchargement de la population départementale INSEE

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M1
- **Dépendances :** PULMO-005 (Fichier de configuration central avec validation de schéma)

**Contexte**

La population des départements permet de pondérer les agrégations et de vérifier la cohérence des données, par exemple le total de l'Île-de-France qui avoisine 12 millions d'habitants. L'INSEE la publie par année, avec un décalage de plusieurs années pour les populations légales, alors que le projet travaille par semaine. Il faut donc récupérer les populations annuelles disponibles, compléter les années non encore publiées de façon documentée, et les répliquer sur les semaines de chaque année.

**Objectif**

Télécharger la population des 8 départements d'Île-de-France par année de 2020 à 2026 via l'interface Melodi de l'INSEE, ou à défaut via le fichier de population légale de data.gouv.fr, compléter les années manquantes, puis la répliquer sur les semaines.

**Tâches**

- Implémenter src/ingestion/fetch_population.py pour télécharger la population des 8 départements par année de 2020 à 2026 via l'interface Melodi de l'INSEE ou via le CSV de population légale de data.gouv.fr.
- Pour les années dont la population n'est pas encore publiée, reprendre la dernière année disponible (ou une estimation provisoire de l'INSEE si elle existe) et l'indiquer dans une colonne booléenne population_estimee.
- Enregistrer le résultat dans data/raw/population_dept_annee.csv avec les colonnes departement, annee, population et population_estimee.
- Répliquer la population annuelle sur toutes les semaines ISO de chaque année, soit 52 ou 53 semaines, pour produire data/clean/population_semaine.csv.
- Contrôler dans les journaux que la somme des populations des 8 départements avoisine 12 millions d'habitants pour chaque année.
- Lire les paramètres depuis config/config.yaml grâce à l'option --config.
- Écrire les tests dans tests/test_population.py avec une interface simulée.

**Critères de validation**

- [ ] La commande python src/ingestion/fetch_population.py --config config/config.yaml se termine avec le code de sortie 0 en moins de 3 minutes.
- [ ] Le fichier data/raw/population_dept_annee.csv contient 56 lignes de données, soit 8 départements sur 7 ans, avec les colonnes departement, annee, population et population_estimee, et les années complétées sont marquées population_estimee égal à vrai.
- [ ] Pour chaque année, la somme des populations des 8 départements est comprise entre 11,5 et 13 millions d'habitants, ce que montrent les journaux.
- [ ] Le fichier data/clean/population_semaine.csv contient 8 départements sur les semaines de 2021-W01 à la dernière semaine publiée, soit entre 2400 et 2560 lignes selon wc -l (2473, en-tête compris, pour 2026-W49), avec les colonnes semaine au format AAAA-Www, departement, annee et population, la population annuelle étant répliquée sur les 52 ou 53 semaines ISO de l'année.
- [ ] Le contrôle Python qui divise la somme de la colonne population par le nombre de semaines distinctes donne un résultat compris entre 11,5 et 13 millions.
- [ ] Le fichier tests/test_population.py contient au moins 5 tests (interface ou CSV simulé, somme de population proche de 12 millions, réplication sur 52 ou 53 semaines, complément des années non publiées, idempotence) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 3 minutes.
2. Compter les lignes du fichier annuel et du fichier hebdomadaire avec wc -l, et vérifier qu'elles valent 57 (en-tête compris) et entre 2400 et 2560.
3. Exécuter le contrôle Python sur la somme de population et vérifier qu'il ne lève aucune erreur.
4. Lancer pytest et vérifier que les 5 tests au minimum réussissent.

```bash
python src/ingestion/fetch_population.py --config config/config.yaml
wc -l data/raw/population_dept_annee.csv
wc -l data/clean/population_semaine.csv
python -c 'import pandas as pd; df=pd.read_csv("data/clean/population_semaine.csv"); m=df.population.sum()/df.semaine.nunique(); assert 11.5e6<m<13e6, m'
pytest tests/test_population.py -v --cov=src.ingestion.fetch_population
```

**Hors périmètre :** Ce ticket ne couvre pas la population par classe d'âge ni la population communale, qui est utilisée dans le ticket de pollution. Il se limite aux totaux départementaux annuels.

**Révisions :**

- Révision du 10/12/2026 : le contrôle de population était faux (la somme divisée par 365 × 7 donne environ 1,8 million, et non plus de 10 millions) ; il divise désormais par le nombre de semaines ; ajout du traitement des années non encore publiées par l'INSEE et des années à 53 semaines.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards) ; commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.

---

### PULMO-015 · Création de l'indicateur de la période Covid de 2020 et 2021

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M1
- **Dépendances :** aucune

**Contexte**

Les confinements, le télétravail et les gestes barrières de 2020 et 2021 ont modifié à la fois la pollution et le recours aux urgences pour asthme. Un indicateur simple de cette période permet de contrôler ces perturbations dans les modèles d'apprentissage automatique et de mener les analyses de sensibilité du modèle à retards distribués non linéaires (DLNM). Dans le modèle DLNM principal, en revanche, une spline du temps est déjà présente : un indicateur en marche d'escalier sur deux années entières lui serait presque colinéaire, il n'y figure donc pas (voir le ticket PULMO-027).

**Objectif**

Créer une variable binaire periode_covid valant vrai pour les semaines ISO de 2020 et 2021, pour chacun des 8 départements, dans data/clean/covid_semaine.csv.

**Tâches**

- Implémenter src/processing/create_covid_indicator.py qui crée la variable binaire periode_covid, vraie si l'année ISO de la semaine est 2020 ou 2021, c'est-à-dire de 2020-W01 à 2021-W52, et fausse sinon.
- Produire le fichier data/clean/covid_semaine.csv avec les colonnes semaine au format AAAA-Www, departement et periode_covid de type booléen, pour 8 départements sur environ 366 semaines.
- Vérifier que les semaines de 2020-W01 à 2021-W52 sont marquées vraies, soit 105 semaines pour chacun des 8 départements, l'année ISO 2020 comptant 53 semaines.
- Écrire les tests dans tests/test_covid_indicator.py.

**Critères de validation**

- [ ] La commande python src/processing/create_covid_indicator.py se termine avec le code de sortie 0 en moins de 1 minute.
- [ ] Le fichier data/clean/covid_semaine.csv contient 8 départements sur environ 366 semaines, soit entre 2850 et 2980 lignes selon wc -l, avec les colonnes semaine, departement et periode_covid de type booléen.
- [ ] Les semaines de 2020-W01 à 2021-W52 ont periode_covid égal à vrai, ce qui donne 105 semaines (53 en 2020 et 52 en 2021) multipliées par 8 départements, soit 840 lignes vraies, et toutes les autres lignes sont fausses.
- [ ] La commande python -c 'import pandas as pd; df=pd.read_csv("data/clean/covid_semaine.csv"); assert df.periode_covid.sum() == 840' se termine sans erreur.
- [ ] La colonne periode_covid est de type booléen, ce que vérifie df.periode_covid.dtype==bool.
- [ ] Le fichier tests/test_covid_indicator.py contient au moins 5 tests (logique des années ISO 2020 et 2021, présence de la semaine 2020-W53, format booléen, nombre de lignes vraies égal à 840, idempotence) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 1 minute.
2. Compter les lignes du fichier avec wc -l et vérifier qu'elles sont entre 2850 et 2980.
3. Exécuter le contrôle Python et vérifier que la somme de periode_covid vaut 840 et que le type est booléen.
4. Lancer pytest et vérifier que les 5 tests au minimum réussissent.

```bash
python src/processing/create_covid_indicator.py
wc -l data/clean/covid_semaine.csv
python -c 'import pandas as pd; df=pd.read_csv("data/clean/covid_semaine.csv"); assert df.periode_covid.sum()==840; assert df.periode_covid.dtype==bool; assert (df.semaine=="2020-W53").any()'
pytest tests/test_covid_indicator.py -v --cov=src.processing.create_covid_indicator
```

**Hors périmètre :** Ce ticket ne couvre pas la modélisation fine des confinements, par exemple leur intensité semaine par semaine. Il se limite à un indicateur binaire de la période.

**Révisions :**

- Révision du 10/12/2026 : l'année ISO 2020 compte 53 semaines, il y a donc 840 lignes vraies et non 832 ; l'indicateur est défini sur l'année ISO et non sur les dates civiles ; précision sur son usage (modèles d'apprentissage automatique et sensibilité, mais pas le DLNM principal où il est colinéaire à la spline du temps).
- Révision du 12/12/2026 : commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.

---

## Epic 6-Fusion

### PULMO-016 · Fusion des tables par département et par semaine

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M2
- **Dépendances :** PULMO-008 (Nettoyage des données d'asthme aux urgences, cohérence temporelle, valeurs aberrantes et valeurs masquées), PULMO-009 (Téléchargement et agrégation hebdomadaire départementale de la pollution de l'air), PULMO-010 (Téléchargement et agrégation hebdomadaire départementale de la météo ERA5), PULMO-011 (Téléchargement de l'incidence hebdomadaire des infections respiratoires aiguës du réseau Sentinelles), PULMO-012 (Téléchargement du calendrier des vacances scolaires des zones A, B et C), PULMO-013 (Génération des jours fériés français de 2020 à 2026), PULMO-014 (Téléchargement de la population départementale INSEE), PULMO-015 (Création de l'indicateur de la période Covid de 2020 et 2021), PULMO-077 (Téléchargement et agrégation hebdomadaire départementale des concentrations de pollen)

**Contexte**

Les données sanitaires, la pollution, le pollen, la météo et les variables de confusion sont produites par des scripts séparés, chacun dans son propre fichier. Les modèles ont besoin d'une seule table où chaque ligne représente un département pendant une semaine, avec toutes les variables alignées. La fusion est une étape sensible, car une clé mal jointe ou une ligne perdue fausserait toutes les analyses suivantes. C'est aussi l'endroit où les noms de colonnes sont fixés une fois pour toutes pour la suite du projet.

**Objectif**

Fusionner les 9 tables nettoyées sur la clé formée du département et de la semaine, sans perdre de lignes sanitaires, avec des noms de colonnes canoniques, et produire un rapport de couverture.

**Tâches**

- Implémenter src/processing/merge_data.py qui fusionne les 9 tables oscour_clean, pollution_semaine, pollen_semaine, meteo_semaine, sentinelles_semaine, vacances_semaine, feries_semaine, covid_semaine et population_semaine sur la clé formée de departement (chaîne de 2 caractères) et de semaine (format AAAA-Www).
- Utiliser une jointure à gauche depuis oscour_clean, qui est la table principale, afin de préserver toutes ses lignes.
- Renommer taux_passages_asthme_sau en taux_asthme. Les noms canoniques utilisés par tous les tickets suivants sont taux_asthme, pm25_mean, no2_mean, o3_mean, pollen_total, temperature_mean, humidity_mean, ira_incidence_regional, vacances, ferie, periode_covid et population.
- Conserver les valeurs manquantes sans imputation automatique et les signaler dans un rapport pour une décision ultérieure.
- Produire le fichier data/merged/data_merged.csv, trié par departement puis par semaine.
- Écrire dans logs/merge_report.log un rapport de couverture avec le pourcentage de lignes complètes par département et le pourcentage de valeurs manquantes par colonne.
- Écrire les tests dans tests/test_merge_data.py.

**Critères de validation**

- [ ] La commande python src/processing/merge_data.py se termine avec le code de sortie 0 et produit le fichier data/merged/data_merged.csv.
- [ ] La fusion utilise la clé formée de departement et de semaine par une jointure à gauche depuis oscour_clean, toutes les lignes de oscour_clean sont préservées et le couple departement, semaine est unique.
- [ ] Le fichier data/merged/data_merged.csv contient entre 2400 et 2560 lignes (2472 pour 2021-W01 à 2026-W49), selon le nombre de lignes de oscour_clean après nettoyage, et au moins 20 colonnes dont les 12 colonnes canoniques taux_asthme, pm25_mean, no2_mean, o3_mean, pollen_total, temperature_mean, humidity_mean, ira_incidence_regional, vacances, ferie, periode_covid et population.
- [ ] Le fichier logs/merge_report.log contient le pourcentage de lignes complètes, c'est-à-dire sans aucune valeur manquante, par département, ainsi que le pourcentage de valeurs manquantes par colonne, avec au moins 90 % de lignes complètes attendues hors colonnes de pollen. Le pollen est rapporté à part, sa couverture dépendant de la source retenue dans le ticket PULMO-077.
- [ ] Les valeurs manquantes sont conservées sans imputation automatique et signalées dans le rapport pour une décision ultérieure.
- [ ] Le fichier tests/test_merge_data.py contient au moins 5 tests (fusion des clés, préservation des lignes de oscour, gestion des valeurs manquantes, rapport créé, colonnes canoniques présentes) pour une couverture d'au moins 80 %. Ce fichier est complété par le ticket PULMO-058.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur et crée le fichier fusionné.
2. Compter les lignes avec wc -l et vérifier qu'elles sont entre 2400 et 2560.
3. Charger le fichier avec pandas, vérifier qu'il contient au moins 20 colonnes dont les colonnes canoniques, et afficher le pourcentage de lignes complètes.
4. Lire logs/merge_report.log et vérifier la présence des pourcentages par département et par colonne.
5. Lancer pytest et vérifier que les 5 tests au minimum réussissent.

```bash
python src/processing/merge_data.py
wc -l data/merged/data_merged.csv
python -c 'import pandas as pd; df=pd.read_csv("data/merged/data_merged.csv"); cols=["taux_asthme","pm25_mean","no2_mean","o3_mean","pollen_total","temperature_mean","humidity_mean","ira_incidence_regional","vacances","ferie","periode_covid","population"]; assert set(cols)<=set(df.columns); assert df.shape[1]>=20; assert not df.duplicated(["departement","semaine"]).any(); print("Couverture", round(df.drop(columns=[c for c in df.columns if c.startswith("pollen")]).notna().all(axis=1).mean()*100, 1), "%")'
pytest tests/test_merge_data.py -v --cov=src.processing.merge_data
```

**Hors périmètre :** Ce ticket ne couvre ni l'imputation des valeurs manquantes ni la création de variables dérivées. Ces opérations relèvent des tickets suivants.

**Révisions :**

- Révision du 10/12/2026 : ajout de la table de pollen (#77), soit 9 tables ; fixation des noms de colonnes canoniques (taux_asthme, ferie, etc.) utilisés par tous les tickets suivants, pour supprimer les écarts de noms entre tickets ; contrôle d'unicité de la clé.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards) ; commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.

---

### PULMO-017 · Création des variables dérivées avec retards de 0 à 4 semaines et variables cycliques

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M2
- **Dépendances :** PULMO-016 (Fusion des tables par département et par semaine)

**Contexte**

Les effets de la pollution et de la météo sur l'asthme ne sont pas immédiats et peuvent se répartir sur plusieurs semaines. Pour les modèles d'apprentissage automatique, il faut donc fournir les valeurs des semaines précédentes, appelées retards (lags), de 0 à 4 semaines. Le taux d'asthme des semaines passées est aussi un prédicteur essentiel : sans lui, un modèle de prévision a peu de chances de battre la référence naïve du ticket PULMO-036, qui l'utilise. La saisonnalité doit enfin être représentée de façon continue, ce que permettent des variables cycliques construites avec un sinus et un cosinus du numéro de la semaine.

**Objectif**

Créer les variables dérivées utiles aux modèles, soit les retards des expositions et du taux d'asthme, les variables cycliques et les moyennes mobiles, puis les documenter dans docs/features.md.

**Tâches**

- Implémenter src/processing/feature_engineering.py qui lit data/merged/data_merged.csv et produit data/features/features.csv. Tous les calculs de retards et de moyennes mobiles se font par département (groupby departement) sur des données triées par semaine.
- Créer les retards de 0 à 4 semaines pour la pollution (pm25, no2, o3) et pour la météo (temperature, humidity), les retards 0 et 1 pour le pollen (pollen_total) et pour l'incidence des infections respiratoires aiguës (ira).
- Créer les retards autorégressifs du taux d'asthme taux_asthme_lag1 à taux_asthme_lag4, strictement passés, sans retard 0 qui serait la cible elle-même.
- Créer les variables cycliques week_of_year_sin et week_of_year_cos à partir du numéro de la semaine.
- Créer les moyennes mobiles arrière sur 2 et 4 semaines pour les trois polluants, calculées sur la semaine courante et les semaines précédentes uniquement.
- Supprimer les 4 premières semaines de chaque département, pour lesquelles les retards ne sont pas définis, plutôt que de les imputer.
- Rédiger la documentation docs/features.md avec un tableau décrivant chaque variable.
- Écrire les tests dans tests/test_feature_engineering.py.

**Critères de validation**

- [ ] La commande python src/processing/feature_engineering.py se termine avec le code de sortie 0 et produit le fichier data/features/features.csv.
- [ ] Les retards de pollution sont créés, soit pm25_lag0 à pm25_lag4 et les colonnes équivalentes pour no2 et o3, ce qui fait 15 variables.
- [ ] Les retards de météo sont créés, soit temperature_lag0 à temperature_lag4 et humidity_lag0 à humidity_lag4, ce qui fait 10 variables.
- [ ] Les retards ira_lag0, ira_lag1, pollen_lag0 et pollen_lag1 sont créés, ce qui fait 4 variables.
- [ ] Les retards autorégressifs taux_asthme_lag1 à taux_asthme_lag4 sont créés, ce qui fait 4 variables, et un test vérifie que taux_asthme_lag1 de la semaine t est égal à taux_asthme de la semaine t moins 1 du même département.
- [ ] Les variables cycliques sont définies par week_of_year_sin égal à sin(2π fois week_of_year divisé par 52,18) et week_of_year_cos égal à cos(2π fois week_of_year divisé par 52,18).
- [ ] Les moyennes mobiles pm25_ma2, pm25_ma4, no2_ma2, no2_ma4, o3_ma2 et o3_ma4 sont créées, soit 6 variables calculées comme des moyennes mobiles arrière sur 2 et 4 semaines, c'est-à-dire sur la semaine courante et les semaines précédentes uniquement, et pour chaque département la valeur de chaque variable dérivée à la semaine t ne dépend d'aucune donnée postérieure à t, ce qu'un test vérifie en modifiant les semaines après t et en constatant que la valeur à la semaine t reste identique.
- [ ] Le fichier data/features/features.csv contient au moins 50 colonnes, variables d'origine comprises, et entre 2370 et 2530 lignes (2440 pour 2021-W05 à 2026-W49) après la suppression des 4 premières semaines de chaque département.
- [ ] Le fichier docs/features.md contient un tableau indiquant pour chaque variable son nom, sa description, son unité, son type et sa plage attendue, et le fichier tests/test_feature_engineering.py contient au moins 7 tests (retards de pollution, retards de météo, retards autorégressifs, variables cycliques, moyennes mobiles, absence de fuite du futur, idempotence) pour une couverture d'au moins 80 %. Ce fichier est complété par le ticket PULMO-058.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur et produit le fichier de variables.
2. Compter les lignes avec wc -l et vérifier qu'elles sont entre 2370 et 2530.
3. Charger le fichier avec pandas, vérifier qu'il contient au moins 50 colonnes et que les colonnes pm25_lag4 et taux_asthme_lag1 existent.
4. Vérifier que docs/features.md décrit chaque colonne du fichier.
5. Lancer pytest et vérifier que les 7 tests au minimum réussissent.

```bash
python src/processing/feature_engineering.py
wc -l data/features/features.csv
python -c 'import pandas as pd; df=pd.read_csv("data/features/features.csv"); print("Colonnes", df.shape[1]); assert df.shape[1]>=50; assert {"pm25_lag4","taux_asthme_lag1","taux_asthme_lag4"}<=set(df.columns)'
pytest tests/test_feature_engineering.py -v --cov=src.processing.feature_engineering
```

**Hors périmètre :** Ce ticket ne couvre ni la sélection de variables ni l'entraînement des modèles. Il ne fait que construire et documenter les variables candidates.

**Révisions :**

- Révision du 10/12/2026 : ajout des retards autorégressifs du taux d'asthme (indispensables pour la prévision, voir #37) et des retards du pollen (#77) ; calculs explicitement faits par département ; premières semaines supprimées plutôt qu'imputées ; critère de longueur de la documentation remplacé par la description de chaque colonne.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards) ; commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.

---

## Epic 7-BDD

### PULMO-018 · Schéma de la base DuckDB à la maille hebdomadaire

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M2
- **Dépendances :** PULMO-002 (Configuration de l'environnement virtuel Python 3.11)

**Contexte**

DuckDB est une base de données analytique qui fonctionne sans serveur, directement dans un fichier, ce qui convient à un projet mené par une seule personne. Le projet a besoin d'un schéma explicite pour garantir l'intégrité des données, par exemple l'absence de doublons pour un même département et une même semaine, et pour que l'application et les modèles lisent les mêmes tables.

**Objectif**

Écrire le script SQL qui crée les 8 tables de la base DuckDB avec leurs contraintes et leurs types, et documenter le schéma avec un diagramme entité relation.

**Tâches**

- Écrire le fichier src/db/schema.sql avec une instruction CREATE TABLE pour chacune des 8 tables oscour, pollution, meteo, sentinelles, vacances, feries, covid et features.
- Définir pour chaque table une clé primaire id et une contrainte d'unicité sur le couple departement et semaine pour éviter les doublons.
- Choisir les types de colonnes, soit DATE pour la semaine qui est le lundi de la semaine, VARCHAR(2) pour le département, FLOAT pour les mesures et BOOLEAN pour les indicateurs.
- Ajouter des clés étrangères lorsqu'elles sont applicables.
- Rédiger la documentation docs/schema_bdd.md avec un diagramme entité relation en Mermaid ou en texte, la description des tables, des colonnes, des types et des contraintes.

**Critères de validation**

- [ ] Le fichier src/db/schema.sql contient 8 instructions CREATE TABLE pour les tables oscour, pollution, meteo, sentinelles, vacances, feries, covid et features.
- [ ] Chaque table possède une clé primaire id et une contrainte UNIQUE sur le couple departement et semaine, afin d'éviter les doublons.
- [ ] Les types sont appropriés, avec semaine de type DATE qui désigne le lundi de la semaine, departement de type VARCHAR(2) pour les codes 75 à 95, et FLOAT pour taux_passages_asthme_sau, pm25_mean et temperature_mean, et BOOLEAN pour vacances et periode_covid.
- [ ] La commande duckdb pulmoai.duckdb < src/db/schema.sql se termine avec le code de sortie 0 et crée une base vide pulmoai.duckdb de moins de 10 Mo.
- [ ] La commande duckdb pulmoai.duckdb -c '.tables' affiche les 8 tables.
- [ ] Le fichier docs/schema_bdd.md contient au moins 60 lignes, avec un diagramme entité relation en Mermaid ou en texte, la description des 8 tables, de leurs colonnes, de leurs types et de leurs contraintes.

**Comment vérifier**

1. Exécuter le script SQL dans DuckDB et vérifier qu'il se termine sans erreur.
2. Lister les tables avec la commande .tables et compter qu'il y en a 8.
3. Mesurer la taille du fichier de base avec du -h et vérifier qu'elle est inférieure à 10 Mo.
4. Compter les lignes de docs/schema_bdd.md et vérifier qu'elles sont au moins 60.

```bash
duckdb pulmoai.duckdb < src/db/schema.sql
duckdb pulmoai.duckdb -c '.tables'
du -h pulmoai.duckdb
wc -l docs/schema_bdd.md
```

**Hors périmètre :** Ce ticket ne couvre pas le chargement des données, qui fait l'objet du ticket suivant. Il ne crée que la structure vide de la base.

---

### PULMO-019 · Import des fichiers CSV dans DuckDB

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M2
- **Dépendances :** PULMO-017 (Création des variables dérivées avec retards de 0 à 4 semaines et variables cycliques), PULMO-018 (Schéma de la base DuckDB à la maille hebdomadaire)

**Contexte**

Une fois le schéma créé, la base doit être remplie à partir des fichiers CSV nettoyés. Un import automatisé et contrôlé garantit que la base contient exactement les mêmes données que les fichiers sources, ce qui évite que l'application et les modèles travaillent sur des chiffres différents.

**Objectif**

Importer dans la base DuckDB les 8 tables à partir des fichiers CSV nettoyés, vérifier le nombre de lignes de chaque table et journaliser l'opération.

**Tâches**

- Implémenter src/db/import_data.py qui importe les fichiers CSV dans pulmoai.duckdb avec COPY INTO ou duckdb.read_csv().
- Importer les 8 tables oscour, pollution, meteo, sentinelles, vacances, feries, covid et features.
- Comparer pour chaque table le nombre de lignes importées avec celui du fichier source obtenu par wc -l.
- Écrire les résultats dans logs/import_data.log.
- Écrire les tests dans tests/test_import_data.py.

**Critères de validation**

- [ ] La commande python src/db/import_data.py se termine avec le code de sortie 0 et remplit la base pulmoai.duckdb.
- [ ] Les 8 tables oscour, pollution, meteo, sentinelles, vacances, feries, covid et features sont importées avec COPY INTO ou duckdb.read_csv().
- [ ] Le fichier logs/import_data.log contient le nombre de lignes importées par table et la comparaison avec le nombre de lignes des fichiers sources donné par wc -l, avec un écart inférieur à 1 %.
- [ ] La base remplie pulmoai.duckdb pèse moins de 500 Mo, ce que montre la commande du -h.
- [ ] La requête SELECT COUNT(*) FROM features renvoie un nombre compris entre 2370 et 2530 (2440 pour 2021-W05 à 2026-W49).
- [ ] La requête SELECT DISTINCT departement FROM features renvoie les 8 départements.
- [ ] Le fichier tests/test_import_data.py contient au moins 4 tests (import réussi, nombres de lignes corrects, intégrité des départements, idempotence) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur.
2. Mesurer la taille de la base avec du -h et vérifier qu'elle est inférieure à 500 Mo.
3. Exécuter les requêtes de comptage et de départements distincts et vérifier les résultats attendus.
4. Relire logs/import_data.log et vérifier que l'écart de lignes est inférieur à 1 % pour chaque table.
5. Lancer pytest et vérifier que les 4 tests au minimum réussissent.

```bash
python src/db/import_data.py
du -h pulmoai.duckdb
duckdb pulmoai.duckdb -c 'SELECT COUNT(*) FROM features'
duckdb pulmoai.duckdb -c 'SELECT DISTINCT departement FROM features'
pytest tests/test_import_data.py -v --cov=src.db.import_data
```

**Hors périmètre :** Ce ticket ne couvre ni l'optimisation des requêtes, ni la mise à jour hebdomadaire des données, qui sera traitée dans le ticket d'automatisation.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards) ; commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.

---

## Epic 8-EDA

### PULMO-020 · Analyse exploratoire de la qualité des données

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M3
- **Dépendances :** PULMO-017 (Création des variables dérivées avec retards de 0 à 4 semaines et variables cycliques)

**Contexte**

Avant de modéliser, il faut connaître l'état réel des données, sans présumer de leur qualité. Une analyse exploratoire en notebook Jupyter documente les valeurs manquantes, les valeurs aberrantes, les valeurs masquées par le secret statistique, la couverture temporelle et la forme des distributions. Ses conclusions décident des variables à exclure ou à imputer avant les modèles.

**Objectif**

Produire un notebook d'analyse de qualité des données et un rapport PDF qui recommande, pour chaque problème rencontré, une décision de traitement.

**Tâches**

- Créer le notebook notebooks/01_qualite.ipynb exécutable de bout en bout en moins de 5 minutes.
- Analyser les valeurs manquantes, avec un tableau du pourcentage de valeurs manquantes par variable et une carte de chaleur par département et par variable.
- Détecter les valeurs aberrantes avec la méthode du score Z supérieur à 3 et avec la méthode de l'écart interquartile, c'est-à-dire les valeurs au-delà de Q1 moins 1,5 fois cet écart ou de Q3 plus 1,5 fois cet écart.
- Décrire le traitement des valeurs masquées ou nulles d'Odissé réalisé dans le ticket PULMO-008 et en interpréter l'impact sur les analyses.
- Calculer la couverture temporelle par département de 2020 à 2026 et produire les distributions univariées sous forme d'histogrammes et de boîtes à moustaches.
- Générer le rapport PDF docs/rapports/rapport_qualite_eda.pdf avec une section de conclusions et de décisions.

**Critères de validation**

- [ ] Le notebook notebooks/01_qualite.ipynb s'exécute en moins de 5 minutes, ce que prouve la commande jupyter nbconvert --execute --to notebook --inplace 01_qualite.ipynb avec le code de sortie 0.
- [ ] Le notebook contient un tableau du pourcentage de valeurs manquantes pour au moins 20 variables et une carte de chaleur des valeurs manquantes par département et par variable.
- [ ] Les valeurs aberrantes sont identifiées par variable avec la méthode du score Z supérieur à 3 et avec la méthode de l'écart interquartile (Q1 moins 1,5 fois l'écart, Q3 plus 1,5 fois l'écart), et leur proportion est rapportée, une proportion inférieure à 1 % étant l'objectif.
- [ ] Les lignes de valeurs masquées ou nulles traitées dans PULMO-008 sont comptées selon qu'elles ont été imputées, exclues ou signalées, le pourcentage par département est rapporté et l'impact sur les analyses est interprété.
- [ ] La couverture temporelle par département est calculée sur la période publiée (2021-W01 à la dernière semaine publiée), avec une couverture d'au moins 95 % visée en Île-de-France, et rapportée aussi sur les 366 semaines théoriques de 2020 à 2026.
- [ ] Au moins 10 graphiques sont enregistrés dans docs/figures/, dont des histogrammes de distributions, des boîtes à moustaches par département, la carte de chaleur des valeurs manquantes et des nuages de points des valeurs aberrantes.
- [ ] Le rapport docs/rapports/rapport_qualite_eda.pdf est généré avec nbconvert vers le format pdf, compte au moins 15 pages et contient une section « Conclusions et décisions » qui recommande les variables à exclure ou à imputer.

**Comment vérifier**

1. Exécuter le notebook avec jupyter nbconvert et vérifier qu'il se termine sans erreur en moins de 5 minutes.
2. Compter les fichiers png de docs/figures et vérifier qu'il y en a au moins 10.
3. Vérifier la présence du rapport PDF et son nombre de pages avec pdfinfo.
4. Ouvrir le rapport et lire la section de conclusions pour vérifier que chaque recommandation est justifiée par un chiffre.

```bash
jupyter nbconvert --execute --to notebook --inplace notebooks/01_qualite.ipynb
ls docs/rapports/rapport_qualite_eda.pdf
ls docs/figures/*.png | wc -l
pdfinfo docs/rapports/rapport_qualite_eda.pdf | grep Pages
```

**Hors périmètre :** Ce ticket ne couvre pas l'analyse des relations entre la pollution et la santé, qui fait l'objet des tickets d'analyse suivants. Il se limite à la qualité des données.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

### PULMO-021 · Analyse de la saisonnalité et des tendances par décomposition STL

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M3
- **Dépendances :** PULMO-017 (Création des variables dérivées avec retards de 0 à 4 semaines et variables cycliques)

**Contexte**

Les passages aux urgences pour asthme et la pollution suivent des cycles saisonniers marqués. L'hypothèse de départ, tirée de la littérature en épidémiologie respiratoire, est que les pics d'asthme se situent en septembre et octobre, avec la rentrée scolaire, et en hiver. Cette hypothèse doit être testée sur les données et non supposée, car la saisonnalité commune à la pollution et à l'asthme est une source de confusion à contrôler dans les modèles.

**Objectif**

Décomposer les séries d'asthme et de pollution en tendance, saison et résidu avec la méthode STL, comparer les périodes avant, pendant et après le Covid, et mesurer l'autocorrélation du taux d'asthme.

**Tâches**

- Créer le notebook notebooks/02_saisonnalite.ipynb exécutable de bout en bout en moins de 5 minutes.
- Appliquer la décomposition STL (Seasonal-Trend decomposition using Loess, c'est-à-dire séparation d'une série en tendance, saison et résidu par lissage local) avec statsmodels.tsa.seasonal.STL au taux d'asthme et aux polluants PM2.5, NO2 et O3 agrégés pour l'Île-de-France, avec une période saisonnière de 52 semaines.
- Identifier les pics saisonniers à partir de la composante saisonnière et les rapprocher de la pollution et de la météo.
- Comparer la période du Covid couverte par les données (2021, Odissé commençant en 2021-W01) et la période après le Covid (2022 à 2026), avec des moyennes mobiles sur 4 semaines et un test de Kruskal et Wallis, test non paramétrique de comparaison de plusieurs groupes.
- Estimer la tendance du taux d'asthme par une régression linéaire sur le temps et tracer l'autocorrélation (ACF) et l'autocorrélation partielle (PACF).
- Enregistrer les graphiques dans docs/figures/.

**Critères de validation**

- [ ] Le notebook notebooks/02_saisonnalite.ipynb s'exécute de bout en bout en moins de 5 minutes.
- [ ] La décomposition STL est réalisée avec statsmodels.tsa.seasonal.STL sur le taux d'asthme et sur PM2.5, NO2 et O3 agrégés pour l'Île-de-France, avec une période saisonnière de 52 semaines, et produit des graphiques de tendance, de saison et de résidu.
- [ ] Les pics du taux d'asthme sont identifiés par les semaines où la composante saisonnière est maximale, leurs périodes sont documentées quelles qu'elles soient, et leur lien avec la pollution et la météo est examiné par corrélation.
- [ ] La comparaison des périodes affiche les moyennes mobiles sur 4 semaines du taux d'asthme pendant le Covid (2021) et après le Covid (2022 à 2026), l'absence de données avant le Covid (Odissé commence en 2021-W01) étant signalée, avec un test de Kruskal et Wallis dont la valeur p est rapportée avec un seuil de 0,05.
- [ ] La tendance est estimée par régression linéaire du taux d'asthme sur le temps, avec la pente et sa valeur p rapportées, et son interprétation est notée comme augmentation, diminution ou stabilité selon le résultat observé.
- [ ] Les graphiques d'autocorrélation et d'autocorrélation partielle du taux d'asthme sont produits, l'autocorrélation aux retards de 1 à 4 semaines est identifiée et son implication pour le contrôle temporel des modèles est expliquée.
- [ ] Au moins 8 graphiques sont enregistrés dans docs/figures/, dont les décompositions STL, les comparaisons de périodes, les tendances et les graphiques d'autocorrélation.

**Comment vérifier**

1. Exécuter le notebook avec jupyter nbconvert et vérifier qu'il se termine sans erreur en moins de 5 minutes.
2. Compter les fichiers docs/figures/*saisonnalite*.png et vérifier qu'il y en a au moins 8.
3. Rechercher dans le notebook les mots septembre, rentrée, hiver et pic, et vérifier que les résultats observés sont commentés.
4. Vérifier que la valeur p du test de Kruskal et Wallis et celle de la pente de tendance sont affichées.

```bash
jupyter nbconvert --execute --to notebook --inplace notebooks/02_saisonnalite.ipynb
ls docs/figures/*saisonnalite*.png | wc -l
grep -E '(septembre|rentrée|hiver|pic)' notebooks/02_saisonnalite.ipynb
```

**Hors périmètre :** Ce ticket ne couvre pas la modélisation de l'effet de la pollution, qui est traitée dans les tickets du modèle à retards distribués non linéaires. Il ne fait qu'explorer la saisonnalité et les tendances.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

### PULMO-022 · Corrélations croisées entre l'exposition et l'asthme pour les retards de 0 à 4 semaines

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M3
- **Dépendances :** PULMO-017 (Création des variables dérivées avec retards de 0 à 4 semaines et variables cycliques)

**Contexte**

La corrélation croisée mesure, pour un décalage donné en semaines, le lien entre deux séries, ici une exposition comme la pollution ou la température et le taux d'asthme. Elle donne une première idée des retards auxquels l'effet est le plus marqué avant de construire un modèle complexe. L'hypothèse tirée de la littérature est que les retards optimaux se situent entre 0 et 2 semaines pour la pollution et entre 0 et 1 semaine pour la température, une corrélation supérieure à 0,3 étant jugée substantielle, mais elle doit être vérifiée sur les données.

**Objectif**

Calculer les corrélations croisées entre PM2.5, NO2, O3 ou température et le taux d'asthme pour les retards de 0 à 4 semaines, identifier les retards optimaux et en déduire le retard maximal à retenir pour le modèle DLNM.

**Tâches**

- Créer le notebook notebooks/03_ccf.ipynb exécutable de bout en bout en moins de 5 minutes.
- Calculer les corrélations croisées (CCF, Cross-Correlation Function) avec statsmodels.tsa.stattools.ccf pour PM2.5, NO2, O3 et la température face au taux d'asthme, pour des retards de moins 4 à plus 4 semaines, en se concentrant sur les retards positifs de 0 à 4, et enregistrer les résultats dans un fichier CSV.
- Identifier pour chaque variable le retard où la corrélation est maximale et rapporter sa valeur.
- Comparer la moyenne pour l'Île-de-France aux résultats individuels des 8 départements et quantifier l'hétérogénéité.
- Produire les graphiques dans docs/figures/.
- Rédiger la section « Lags retenus DLNM » qui recommande le retard maximal à partir des résultats observés.

**Critères de validation**

- [ ] Le notebook notebooks/03_ccf.ipynb s'exécute de bout en bout en moins de 5 minutes.
- [ ] Les corrélations croisées sont calculées avec statsmodels.tsa.stattools.ccf pour PM2.5, NO2, O3 et la température face au taux d'asthme, pour des retards de moins 4 à plus 4 semaines, et les résultats sont tabulés dans un fichier CSV.
- [ ] Pour chaque polluant, le retard où la corrélation croisée est maximale est identifié et documenté quel que soit le retard observé, avec la valeur de la corrélation rapportée.
- [ ] La comparaison des départements présente la corrélation croisée moyenne pour l'Île-de-France et les corrélations individuelles des 8 départements, et quantifie l'hétérogénéité par l'écart type et l'étendue de la corrélation au retard optimal.
- [ ] Au moins 12 graphiques sont enregistrés dans docs/figures/, dont les courbes de corrélation croisée par polluant, une carte de chaleur des retards optimaux par département et une comparaison entre polluants.
- [ ] La section « Lags retenus DLNM » recommande le retard maximal du modèle à partir des résultats observés, avec une justification reproductible.

**Comment vérifier**

1. Exécuter le notebook avec jupyter nbconvert et vérifier qu'il se termine sans erreur en moins de 5 minutes.
2. Compter les fichiers docs/figures/*ccf*.png et vérifier qu'il y en a au moins 12.
3. Rechercher dans le notebook les expressions lag optimal, CCF maximum et 0-4 semaines, et vérifier qu'elles figurent dans les commentaires.
4. Relire la section « Lags retenus DLNM » et vérifier que la recommandation s'appuie sur les valeurs observées.

```bash
jupyter nbconvert --execute --to notebook --inplace notebooks/03_ccf.ipynb
ls docs/figures/*ccf*.png | wc -l
grep -E '(lag optimal|CCF maximum|0-4 semaines)' notebooks/03_ccf.ipynb
```

**Hors périmètre :** Ce ticket ne couvre pas l'estimation de l'effet de la pollution, qui sera faite par le modèle DLNM. Une corrélation croisée ne contrôle ni la saisonnalité ni les variables de confusion.

---

### PULMO-023 · Analyse de la colinéarité entre polluants par le facteur d'inflation de la variance

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M3
- **Dépendances :** PULMO-017 (Création des variables dérivées avec retards de 0 à 4 semaines et variables cycliques)

**Contexte**

Les polluants PM2.5, NO2 et O3 varient souvent ensemble, car ils partagent des sources comme le trafic. Lorsque deux variables sont très corrélées, un modèle qui les inclut toutes les deux peine à séparer leurs effets. L'hypothèse de départ est que PM2.5 et NO2 sont corrélés entre 0,6 et 0,8 et que O3 est anticorrélé autour de moins 0,3, ce qui conduirait à des modèles séparés par polluant, mais ce sont les valeurs observées qui décident.

**Objectif**

Mesurer la colinéarité entre les trois polluants par les corrélations de Pearson et le facteur d'inflation de la variance, puis décider et documenter si les modèles DLNM sont séparés par polluant ou multipolluants.

**Tâches**

- Créer le notebook notebooks/04_vif.ipynb exécutable de bout en bout en moins de 3 minutes.
- Calculer la matrice de corrélation de Pearson entre PM2.5, NO2 et O3 et en produire une carte de chaleur.
- Calculer le facteur d'inflation de la variance (VIF, Variance Inflation Factor, qui mesure de combien la variance d'un coefficient augmente à cause de la colinéarité) avec statsmodels.stats.outliers_influence.variance_inflation_factor pour chaque polluant.
- Appliquer la règle de décision selon laquelle des modèles séparés sont retenus si le VIF dépasse 5 pour au moins deux polluants, et un modèle multipolluant reste possible sinon.
- Rédiger le document docs/decisions/collinearite_polluants.md avec les valeurs observées et la décision justifiée.

**Critères de validation**

- [ ] Le notebook notebooks/04_vif.ipynb s'exécute de bout en bout en moins de 3 minutes.
- [ ] La matrice de corrélation de Pearson entre PM2.5, NO2 et O3 est calculée et rapportée pour chaque paire, une carte de chaleur est générée et les corrélations supérieures à 0,7 sont identifiées quelle que soit la valeur observée.
- [ ] Le VIF de chaque polluant est calculé avec statsmodels.stats.outliers_influence.variance_inflation_factor, les valeurs sont rapportées, et l'interprétation précise qu'un VIF supérieur à 5 est problématique et qu'un VIF supérieur à 10 est sévère.
- [ ] La règle de décision appliquée est documentée, soit des modèles séparés si le VIF dépasse 5 pour au moins deux polluants et un modèle multipolluant possible sinon, et la décision est justifiée par les valeurs de VIF observées.
- [ ] Le document docs/decisions/collinearite_polluants.md contient au moins 30 lignes avec les valeurs de VIF en tableau, les corrélations rapportées et la décision finale, modèles séparés ou multipolluant, justifiée par les résultats observés.
- [ ] Ce document contient au moins 3 lignes mentionnant VIF, modèles séparés ou colinéarité, ce que vérifie la commande grep indiquée plus bas.

**Comment vérifier**

1. Exécuter le notebook avec jupyter nbconvert et vérifier qu'il se termine sans erreur en moins de 3 minutes.
2. Compter les lignes du document de décision avec wc -l et vérifier qu'elles sont au moins 30.
3. Compter avec grep les lignes contenant VIF, modèles séparés ou colinéarité et vérifier que le total est d'au moins 3.
4. Relire la décision et vérifier qu'elle cite les valeurs de VIF observées.

```bash
jupyter nbconvert --execute --to notebook --inplace notebooks/04_vif.ipynb
wc -l docs/decisions/collinearite_polluants.md
grep -E '(VIF|modèles séparés|colinéarité)' docs/decisions/collinearite_polluants.md | wc -l
```

**Hors périmètre :** Ce ticket ne couvre pas l'ajustement des modèles DLNM, qui suivra la décision prise ici. Il ne traite pas non plus la colinéarité entre retards d'une même variable.

---

### PULMO-024 · Comparaison des 8 départements d'Île-de-France

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M3
- **Dépendances :** PULMO-017 (Création des variables dérivées avec retards de 0 à 4 semaines et variables cycliques)

**Contexte**

Les 8 départements d'Île-de-France diffèrent par leur densité, leur trafic et leur population. L'hypothèse de départ est que les départements urbains denses, comme Paris (75), se distinguent des départements périurbains, comme la Seine-et-Marne (77). Cette comparaison éclaire le choix d'un modèle par département suivi d'une méta-analyse, et permet de repérer les départements atypiques avant de modéliser.

**Objectif**

Comparer les distributions de l'asthme, de la pollution et de la météo entre les 8 départements, tester leurs différences et identifier les départements atypiques.

**Tâches**

- Créer le notebook notebooks/05_interdept.ipynb exécutable de bout en bout en moins de 5 minutes.
- Tracer par département les boîtes à moustaches du taux d'asthme, de PM2.5, de NO2, d'O3, de la température et de l'humidité.
- Appliquer le test de Kruskal et Wallis, test non paramétrique qui compare plusieurs groupes, avec scipy.stats.kruskal sur le taux d'asthme entre les 8 départements.
- Calculer pour chaque département un score Z agrégé, moyenne des scores Z du taux d'asthme, de la pollution et de la météo, et lister les départements dont ce score dépasse 2.
- Produire des cartes choroplèthes, c'est-à-dire colorées selon une valeur par territoire, avec folium ou geopandas, pour les moyennes de 2021 à 2026 du taux d'asthme et de PM2.5.
- Enregistrer les graphiques et cartes dans docs/figures/.

**Critères de validation**

- [ ] Le notebook notebooks/05_interdept.ipynb s'exécute de bout en bout en moins de 5 minutes.
- [ ] Les boîtes à moustaches du taux d'asthme, de PM2.5, de NO2, d'O3, de la température et de l'humidité sont tracées par département, soit 6 variables pour 8 départements, sous forme de 48 boîtes ou de 6 graphiques multiples.
- [ ] Le test scipy.stats.kruskal est appliqué au taux d'asthme entre les 8 départements, sa valeur p est calculée et rapportée, et les différences sont déclarées significatives si la valeur p est inférieure à 0,05, quel que soit le résultat observé.
- [ ] Le score Z agrégé, moyenne des scores Z du taux d'asthme, de la pollution et de la météo, est calculé pour les 8 départements et les départements dont le score dépasse 2 sont listés, quels qu'ils soient.
- [ ] Des cartes choroplèthes réalisées avec folium ou geopandas présentent les moyennes de 2021 à 2026 du taux d'asthme et de PM2.5 par département à partir des contours des départements d'Île-de-France, et sont enregistrées dans docs/figures/ au format html ou png.
- [ ] Au moins 10 graphiques sont enregistrés dans docs/figures/, dont des boîtes à moustaches, des cartes, des nuages de points entre départements et une carte de chaleur des corrélations spatiales.

**Comment vérifier**

1. Exécuter le notebook avec jupyter nbconvert et vérifier qu'il se termine sans erreur en moins de 5 minutes.
2. Compter les fichiers docs/figures/*interdept*.png et vérifier qu'il y en a au moins 10.
3. Vérifier que la valeur p du test de Kruskal et Wallis et la liste des départements atypiques sont affichées dans le notebook.
4. Ouvrir les cartes et vérifier que les 8 départements y sont colorés.

```bash
jupyter nbconvert --execute --to notebook --inplace notebooks/05_interdept.ipynb
ls docs/figures/*interdept*.png | wc -l
grep -E '(Kruskal|atypique|hétérogénéité)' notebooks/05_interdept.ipynb
```

**Hors périmètre :** Ce ticket ne couvre pas l'explication causale des différences entre départements ni la modélisation spatiale. Il décrit et compare seulement les départements.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

## Epic 9-DLNM

### PULMO-025 · Préparation des données pour le modèle DLNM et export par département

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M4
- **Dépendances :** PULMO-016 (Fusion des tables par département et par semaine), PULMO-017 (Création des variables dérivées avec retards de 0 à 4 semaines et variables cycliques)

**Contexte**

Les modèles à retards distribués non linéaires (DLNM) sont ajustés en R, un département à la fois, alors que les variables ont été construites en Python. Il faut donc exporter une table par département contenant uniquement les colonnes nécessaires, dans un format simple à lire en R. Le package dlnm construit lui-même les retards à partir de la série d'exposition (fonction crossbasis), il a donc besoin des séries brutes ordonnées dans le temps plutôt que de colonnes de retards déjà calculées. Ce transfert doit aussi vérifier la proportion de valeurs manquantes pour éviter d'ajuster un modèle sur des données incomplètes sans le savoir.

**Objectif**

Exporter les données en 8 fichiers CSV, un par département, avec les colonnes utiles au DLNM, un contrôle des valeurs manquantes et une documentation.

**Tâches**

- Implémenter src/models/prepare_dlnm_data.py qui lit data/merged/data_merged.csv et écrit 8 fichiers data/dlnm/dept_75.csv, dept_77.csv, dept_78.csv, dept_91.csv, dept_92.csv, dept_93.csv, dept_94.csv et dept_95.csv, triés par semaine et sans semaine manquante dans la séquence (une semaine absente est insérée avec des valeurs NaN pour que les retards construits par crossbasis restent alignés).
- Sélectionner les colonnes nécessaires au DLNM, avec les noms canoniques du ticket PULMO-016 : semaine, time (indice de la semaine de 1 à n), taux_asthme, pm25_mean, no2_mean, o3_mean, pollen_total, temperature_mean, humidity_mean, ira_lag0, vacances, ferie, periode_covid, week_of_year et population.
- Vérifier pour chaque département que la proportion de valeurs manquantes est inférieure à 5 % (hors pollen, rapporté à part) et émettre un avertissement dans les journaux dans le cas contraire.
- Rédiger la documentation data/dlnm/README_dlnm_data.md avec la description des colonnes, leurs unités, leur source et la recommandation d'utiliser la transformation log(taux_asthme + 1).
- Écrire les tests dans tests/test_prepare_dlnm.py.

**Critères de validation**

- [ ] La commande python src/models/prepare_dlnm_data.py se termine avec le code de sortie 0 et produit 8 fichiers CSV data/dlnm/dept_*.csv.
- [ ] Les 8 fichiers dept_75.csv, dept_77.csv, dept_78.csv, dept_91.csv, dept_92.csv, dept_93.csv, dept_94.csv et dept_95.csv existent et comptent chacun entre 300 et 321 lignes selon wc -l (310, en-tête compris, pour 2021-W01 à 2026-W49), soit une ligne par semaine de la période, sans trou dans la séquence des semaines.
- [ ] Les 15 colonnes sélectionnées sont semaine, time, taux_asthme comme variable dépendante, pm25_mean, no2_mean, o3_mean, pollen_total, temperature_mean, humidity_mean, ira_lag0, vacances, ferie, periode_covid, week_of_year et population. Les retards d'exposition sont construits en R par crossbasis et ne sont pas exportés.
- [ ] Pour chaque département, la proportion de valeurs manquantes hors pollen, calculée comme la somme des NaN divisée par le produit du nombre de lignes et du nombre de colonnes, est inférieure à 0.05, et un avertissement est écrit dans les journaux dans le cas contraire.
- [ ] Le fichier data/dlnm/README_dlnm_data.md décrit chaque colonne avec son unité et sa source, et recommande la transformation log(taux_asthme + 1).
- [ ] Le fichier tests/test_prepare_dlnm.py contient au moins 5 tests (8 fichiers créés, colonnes attendues, séquence de semaines sans trou, valeurs manquantes inférieures à 5 %, idempotence) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur.
2. Compter les fichiers data/dlnm/dept_*.csv et vérifier qu'il y en a 8.
3. Compter les lignes de dept_75.csv avec wc -l et vérifier qu'elles sont entre 300 et 321, en-tête compris.
4. Charger dept_75.csv avec pandas et vérifier qu'il contient les 15 colonnes et que la colonne time va de 1 à n sans trou.
5. Lancer pytest et vérifier que les 5 tests au minimum réussissent.

```bash
python src/models/prepare_dlnm_data.py
ls data/dlnm/dept_*.csv | wc -l
wc -l data/dlnm/dept_75.csv
python -c 'import pandas as pd; df=pd.read_csv("data/dlnm/dept_75.csv"); assert df.shape[1]==15; assert (df.time.diff().dropna()==1).all()'
pytest tests/test_prepare_dlnm.py -v --cov=src.models.prepare_dlnm_data
```

**Hors périmètre :** Ce ticket ne couvre pas l'ajustement des modèles, qui est fait en R dans les tickets suivants. Il n'applique pas la transformation logarithmique et se contente de la recommander dans la documentation.

**Révisions :**

- Révision du 10/12/2026 : le DLNM construit lui-même les retards avec crossbasis, l'export fournit donc les séries brutes complètes (sans perdre les premières semaines) plutôt que 25 colonnes de retards ; ajout de time et du pollen ; noms canoniques (taux_asthme, ferie) ; séquence de semaines sans trou.
- Révision du 12/12/2026 : commande de couverture écrite avec le nom du module (--cov=src.x.y) pour mesurer le bon fichier.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : 309 semaines par département de 2021-W01 à 2026-W49, nombre de lignes attendu ramené à 300 à 321 (310 avec l'en-tête).

---

### PULMO-026 · Construction des cross-basis de pollution et de température

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M4
- **Dépendances :** PULMO-025 (Préparation des données pour le modèle DLNM et export par département)

**Contexte**

Un modèle DLNM décrit l'effet d'une exposition à la fois selon son niveau et selon le délai écoulé. Cette double dépendance est représentée par une cross-basis, c'est-à-dire un produit de deux familles de fonctions, l'une pour la relation exposition-réponse et l'autre pour la relation retard-réponse. Le nombre de paramètres d'une cross-basis est le produit des deux dimensions : avec environ 360 semaines par département, il faut rester sobre. Un paramétrage ns(df=4) par poly(degree=4) donnerait 20 paramètres par cross-basis, 40 pour la pollution et la température, et un polynôme de degré 4 sur seulement 5 retards ne lisserait rien. La spécification de départ est donc ns(df=3) pour l'exposition et un polynôme de degré 2 pour le retard, soit 9 paramètres par cross-basis, et la comparaison des critères d'information tranche entre quelques variantes.

**Objectif**

Écrire en R une fonction qui construit les cross-basis de PM2.5, NO2, O3 et de la température pour n'importe quel département, choisir le paramétrage sur Paris par comparaison d'AIC, documenter le choix et l'enregistrer dans la configuration.

**Tâches**

- Implémenter src/models/dlnm_crossbasis.R avec une fonction build_crossbasis(x, cfg) qui construit avec dlnm::crossbasis une cross-basis à partir d'une série d'exposition et des paramètres de config/config.yaml, avec des retards de 0 à 4 semaines. Cette fonction est appelée pour chaque département dans les tickets suivants, car une cross-basis dépend des données du département et ne peut pas être réutilisée telle quelle d'un département à l'autre.
- Utiliser par défaut pour l'exposition des splines naturelles argvar=list(fun='ns', df=3) et pour le retard un polynôme arglag=list(fun='poly', degree=2).
- Sur le département 75, ajuster le modèle complet du ticket PULMO-027 pour chaque combinaison de argvar df parmi 2, 3 et 4, de arglag degree parmi 1 et 2, et de degrés de liberté par an de la spline du temps parmi 2, 3 et 4, soit 18 combinaisons par polluant, et les comparer par le critère d'information d'Akaike (AIC).
- Retenir une seule combinaison commune aux trois polluants (celle qui minimise la somme des AIC, ou la plus simple à moins de 2 points d'AIC), l'écrire dans config/config.yaml et la justifier.
- Sauvegarder à titre d'exemple les 4 cross-basis du département 75 dans models/crossbasis_75_pm25.rds, crossbasis_75_no2.rds, crossbasis_75_o3.rds et crossbasis_75_temperature.rds.
- Rédiger la documentation docs/dlnm_crossbasis_params.md avec le tableau des AIC, le nombre total de paramètres du modèle retenu et les surfaces tridimensionnelles enregistrées dans docs/figures/crossbasis_*.png.
- Écrire les tests testthat dans tests/test_dlnm_crossbasis.R.

**Critères de validation**

- [ ] La commande Rscript src/models/dlnm_crossbasis.R se termine avec le code de sortie 0 en moins de 5 minutes.
- [ ] La fonction build_crossbasis(x, cfg) renvoie un objet de classe crossbasis construit avec dlnm::crossbasis(x, lag=4, argvar=list(fun='ns', df=cfg$argvar_df), arglag=list(fun='poly', degree=cfg$arglag_degree)), et elle refuse un degré de polynôme supérieur au retard maximal.
- [ ] Les 18 combinaisons sont comparées par AIC pour PM2.5, NO2 et O3 sur le département 75, soit 54 modèles, et le tableau des AIC est enregistré dans models/crossbasis_aic.csv.
- [ ] Le modèle retenu compte au plus 60 paramètres pour environ 360 observations, soit au moins 6 observations par paramètre, et ce nombre est rapporté.
- [ ] La combinaison retenue est écrite dans config/config.yaml (argvar_df, arglag_degree, time_df_per_year) et justifiée dans docs/dlnm_crossbasis_params.md, qui présente aussi le tableau des AIC et les surfaces tridimensionnelles enregistrées dans docs/figures/crossbasis_*.png.
- [ ] Les quatre fichiers models/crossbasis_75_pm25.rds, crossbasis_75_no2.rds, crossbasis_75_o3.rds et crossbasis_75_temperature.rds sont sauvegardés.
- [ ] Le fichier tests/test_dlnm_crossbasis.R contient au moins 5 tests testthat (objet de classe crossbasis, dimensions égales au produit des degrés de liberté, refus d'un degré supérieur au retard, construction possible pour un autre département que 75, paramètres dans les plages testées) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lancer le script avec Rscript et vérifier qu'il se termine sans erreur en moins de 5 minutes.
2. Lire models/crossbasis_aic.csv et vérifier qu'il compte 54 lignes de modèles.
3. Relire un des fichiers RDS dans R et vérifier que sa classe est crossbasis et que son nombre de colonnes est égal à argvar_df multiplié par arglag_degree plus 1.
4. Vérifier que config/config.yaml contient les paramètres retenus.
5. Lancer les tests testthat et vérifier que les 5 tests au minimum réussissent.

```bash
Rscript src/models/dlnm_crossbasis.R
Rscript -e 'a <- read.csv("models/crossbasis_aic.csv"); stopifnot(nrow(a)==54)'
Rscript -e 'cb <- readRDS("models/crossbasis_75_pm25.rds"); print(class(cb)); print(dim(cb))'
grep -E 'argvar_df|arglag_degree|time_df_per_year' config/config.yaml
Rscript -e 'testthat::test_file("tests/test_dlnm_crossbasis.R")'
```

**Hors périmètre :** Ce ticket ne couvre pas l'ajustement des 24 modèles complets, traité dans le ticket suivant. Le choix du paramétrage se fait sur Paris, la fonction de construction servant à tous les départements.

**Révisions :**

- Révision du 10/12/2026 : spécification ns(df=4) × poly(degree=4) remplacée par ns(df=3) × poly(degree=2) avec comparaison d'AIC sur une grille incluant les degrés de liberté de la spline du temps ; limite sur le nombre de paramètres ; fonction de construction par département au lieu de réutiliser les cross-basis de Paris pour les autres départements.

---

### PULMO-027 · Ajustement des 24 modèles DLNM gaussiens, 8 départements et 3 polluants

- **Estimation :** L
- **Priorité :** MVP
- **Jalon :** M4
- **Dépendances :** PULMO-026 (Construction des cross-basis de pollution et de température), PULMO-077 (Téléchargement et agrégation hebdomadaire départementale des concentrations de pollen)

**Contexte**

Le modèle à retards distribués non linéaires (DLNM) est la méthode scientifique centrale du projet pour estimer l'effet retardé de chaque polluant sur l'asthme. Un modèle est ajusté pour chacun des 8 départements et chacun des 3 polluants, soit 24 modèles, dont les résultats seront combinés ensuite par méta-analyse. Les modèles contrôlent les variables de confusion que sont la température, l'humidité, la tendance et la saisonnalité, les infections respiratoires, le pollen, les vacances et les jours fériés, et leurs résidus doivent être diagnostiqués avant toute interprétation.

Sur des données hebdomadaires, la convention de 7 degrés de liberté par an pour la spline du temps, issue des études quotidiennes, est trop forte : elle placerait un nœud toutes les 7 semaines environ et absorberait une grande partie des variations de pollution que l'on veut étudier. Le nombre retenu (3 par an par défaut) est fixé par le ticket PULMO-026. L'indicateur periode_covid n'entre pas dans le modèle principal, car il est presque colinéaire à la spline du temps ; son effet est étudié en analyse de sensibilité (ticket PULMO-031).

**Objectif**

Ajuster en R les 24 modèles gaussiens sur log(taux_asthme + 1) avec les cross-basis construites pour chaque département, contrôler les variables de confusion, diagnostiquer les résidus et sauvegarder les modèles et leurs statistiques d'ajustement.

**Tâches**

- Implémenter src/models/dlnm_fit.R qui, pour chacun des 8 départements, lit data/dlnm/dept_XX.csv, construit avec la fonction build_crossbasis du ticket PULMO-026 la cross-basis de chaque polluant et celle de la température à partir des données de ce département, puis ajuste pour chacun des 3 polluants PM2.5, NO2 et O3 le modèle glm(log(taux_asthme+1) ~ cb.polluant + cb.temperature + ns(humidity_mean, df=3) + ns(time, df=time_df_per_year*nb_years) + ira_lag0 + vacances + ferie [+ ns(pollen_total, df=3)], family=gaussian()), où nb_years est le nombre d'années de la période et où le terme de pollen est inclus si la décision du ticket PULMO-077 le prévoit.
- Contrôler que chaque modèle a convergé avec glm$converged égal à TRUE et rapporter le nombre de paramètres et le nombre d'observations utilisées.
- Diagnostiquer les résidus avec le test de Ljung et Box, qui détecte l'autocorrélation, par Box.test avec lag=10, avec le test de Shapiro et Wilk, qui évalue la normalité, et avec le graphique d'autocorrélation partielle des résidus.
- Si l'autocorrélation résiduelle est forte, ajouter en sensibilité un terme autorégressif (résidus retardés d'une semaine) et documenter son effet sur les coefficients.
- Sauvegarder chaque modèle dans models/dlnm_dept75_pm25.rds jusqu'à models/dlnm_dept95_o3.rds, soit 24 fichiers, avec la cross-basis utilisée.
- Écrire le fichier models/dlnm_fit_stats.csv avec les statistiques d'ajustement de chaque modèle.
- Écrire les tests testthat dans tests/test_dlnm_fit.R.

**Critères de validation**

- [ ] La commande Rscript src/models/dlnm_fit.R se termine avec le code de sortie 0 en moins de 20 minutes pour les 24 modèles.
- [ ] Les 24 modèles, soit 8 départements multipliés par 3 polluants, sont ajustés avec family=gaussian() sur log(taux_asthme+1), chacun avec des cross-basis construites sur les données de son propre département, et ont tous convergé, ce que vérifie glm$converged égal à TRUE.
- [ ] Chaque modèle contrôle les variables de confusion suivantes : la cross-basis de température, ns(humidity_mean, df=3), ns(time) avec time_df_per_year degrés de liberté par an lu dans la configuration, ira_lag0, vacances, ferie, et le pollen si sa couverture le permet. L'indicateur periode_covid n'est pas dans le modèle principal.
- [ ] Chaque modèle compte au plus 60 paramètres et au moins 6 observations par paramètre, valeurs rapportées dans le fichier de statistiques.
- [ ] Le test de Ljung et Box (Box.test avec lag=10) et le test de Shapiro et Wilk sur les résidus sont calculés pour chaque modèle et leurs valeurs p sont rapportées telles qu'observées. La proportion de modèles dont la valeur p de Ljung et Box dépasse 0,01 est rapportée, avec un objectif d'au moins 80 % et une explication documentée, ainsi que le résultat de la sensibilité autorégressive, si elle est inférieure.
- [ ] Les 24 fichiers models/dlnm_dept75_pm25.rds jusqu'à models/dlnm_dept95_o3.rds sont sauvegardés et chacun pèse moins de 5 Mo.
- [ ] Le fichier models/dlnm_fit_stats.csv contient 24 lignes avec les colonnes dept, polluant, n_obs, n_params, AIC, BIC, R2_ajuste, dispersion_param, Ljung_Box_p, Shapiro_p et converged.
- [ ] Le fichier tests/test_dlnm_fit.R contient au moins 5 tests testthat (convergence des modèles, cross-basis propre à chaque département, diagnostics des résidus, fichiers RDS sauvegardés, fichier de statistiques avec les colonnes attendues) pour une couverture d'au moins 80 %.

**Comment vérifier**

1. Lancer le script avec Rscript et vérifier qu'il se termine sans erreur en moins de 20 minutes.
2. Compter les fichiers models/dlnm_dept*.rds et vérifier qu'il y en a 24.
3. Compter les lignes de models/dlnm_fit_stats.csv avec wc -l et vérifier qu'il y en a 25, en-tête compris.
4. Lire le fichier de statistiques dans R, afficher le résumé de Ljung_Box_p, vérifier que tous les modèles ont convergé et que n_obs divisé par n_params est au moins 6.
5. Lancer les tests testthat et vérifier que les 5 tests au minimum réussissent.

```bash
Rscript src/models/dlnm_fit.R
ls models/dlnm_dept*.rds | wc -l
wc -l models/dlnm_fit_stats.csv
Rscript -e 'stats <- read.csv("models/dlnm_fit_stats.csv"); print(summary(stats$Ljung_Box_p)); stopifnot(mean(stats$converged)==1, all(stats$n_obs/stats$n_params>=6))'
Rscript -e 'testthat::test_file("tests/test_dlnm_fit.R")'
```

**Hors périmètre :** Ce ticket ne couvre ni la méta-analyse des 24 modèles ni les analyses de sensibilité avec les régressions quasi-binomiale ou bêta. Ces éléments sont traités dans les tickets suivants.

**Révisions :**

- Révision du 10/12/2026 : spline du temps à 3 degrés de liberté par an (au lieu de 7, convention des données quotidiennes) ; retrait de periode_covid du modèle principal (colinéaire à la spline du temps) ; cross-basis reconstruites pour chaque département ; noms canoniques (taux_asthme, ira_lag0, ferie) ; ajout du pollen ; contrôle du nombre de paramètres ; sensibilité autorégressive en cas d'autocorrélation résiduelle.

---

### PULMO-028 · Prédictions du modèle DLNM et courbes exposition-réponse

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M4
- **Dépendances :** PULMO-027 (Ajustement des 24 modèles DLNM gaussiens, 8 départements et 3 polluants)

**Contexte**

Les 24 modèles DLNM (modèle à retards distribués non linéaires, qui décrit comment l'effet d'un polluant varie à la fois selon son niveau et selon le délai écoulé) ont été ajustés dans le ticket précédent. Leurs coefficients bruts sont difficiles à lire seuls. Il faut les traduire en courbes d'exposition-réponse, qui montrent comment le taux de passages aux urgences évolue quand le polluant augmente. Avec une spline sur l'exposition, un effet ne se lit que par rapport à un niveau de référence (l'argument cen de crosspred) : ce niveau doit être fixé explicitement et identique pour tous les départements, sinon les courbes ne sont pas comparables. Ces courbes servent ensuite à l'interprétation scientifique, à la méta-analyse et à la publication.

**Objectif**

Produire, pour chacun des 24 modèles, les prédictions DLNM par rapport à un niveau de référence commun, trois familles de graphiques (effet cumulé, surface en trois dimensions, effet par retard) et un fichier de résultats exploitable.

**Tâches**

- Fixer dans config/config.yaml un niveau de référence commun par polluant (paramètre cen), égal par défaut au 5e centile régional du polluant calculé sur l'ensemble de l'Île-de-France, et documenter ce choix. Une analyse complémentaire avec les valeurs guides 2021 de l'Organisation mondiale de la santé (5 µg/m³ pour PM2.5, 10 µg/m³ pour NO2) peut être ajoutée si ces valeurs sont dans la plage observée.
- Écrire le script R src/models/dlnm_predict.R qui charge les 24 modèles ajustés et leurs cross-basis, puis boucle sur les huit départements et les trois polluants.
- Calculer pour chaque modèle les prédictions avec la fonction dlnm::crosspred, avec cen égal à la référence du polluant, sur 50 niveaux d'exposition allant du minimum observé au 95e centile du polluant dans le département, avec effet cumulé activé.
- Tracer pour chaque modèle la courbe de l'effet cumulé sur 0 à 4 semaines, avec l'intervalle de confiance à 95 % en zone ombrée et la référence marquée.
- Tracer pour chaque modèle la surface en trois dimensions croisant le niveau d'exposition et le retard.
- Tracer pour chaque modèle les courbes de l'effet par retard (0, 1, 2, 3 et 4 semaines) aux 25e, 50e et 75e centiles d'exposition.
- Enregistrer pour chaque modèle un fichier CSV de prédictions contenant l'exposition, le retard, l'effet et les bornes de l'intervalle de confiance.
- Écrire les tests testthat qui contrôlent la classe des objets produits, la présence des fichiers et l'absence de valeurs manquantes.

**Critères de validation**

- [ ] La commande Rscript src/models/dlnm_predict.R se termine avec le code de sortie 0 en moins de 15 minutes pour les 24 modèles.
- [ ] Le niveau de référence de chaque polluant est lu dans config/config.yaml, il est identique pour les 8 départements, et sa valeur ainsi que sa justification figurent dans docs/dlnm_reference.md.
- [ ] Les prédictions sont calculées pour chacun des 24 modèles avec dlnm::crosspred(cb, model, cen=reference, at=niveaux), sur 50 niveaux d'exposition entre le minimum observé et le 95e centile du polluant, avec un pas de retard de 0,2 et l'effet cumulé activé, et l'effet vaut 1 (multiplicateur) au niveau de référence.
- [ ] Les courbes de l'effet cumulé sont enregistrées en 24 fichiers docs/figures/dlnm_overall_dept*.png, chacun avec l'intervalle de confiance à 95 % en zone ombrée et une ligne verticale au niveau de référence.
- [ ] Les surfaces en trois dimensions croisant exposition et retard sont enregistrées en 24 fichiers docs/figures/dlnm_3d_*.png, tracées avec les angles de vue theta égal à 240 et phi égal à 40.
- [ ] Les courbes de l'effet par retard, tracées aux 25e, 50e et 75e centiles d'exposition pour les retards 0, 1, 2, 3 et 4 semaines, sont enregistrées en 24 fichiers docs/figures/dlnm_lags_*.png.
- [ ] Les 24 fichiers models/dlnm_predictions_dept*_*.csv contiennent les colonnes exposition, retard, effet, ci_lower et ci_upper, pour permettre les analyses ultérieures.
- [ ] Les tests testthat de tests/test_dlnm_predict.R sont au nombre d'au moins 5 et vérifient que l'objet produit est de classe crosspred, que l'effet vaut 1 au niveau de référence, que les PNG et les CSV sont créés et que les intervalles de confiance ne contiennent aucune valeur manquante.
- [ ] La couverture de code des tests R est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script avec Rscript et vérifier qu'il se termine sans erreur en moins de 15 minutes.
2. Compter les fichiers PNG de chaque famille et constater que chacune en compte 24.
3. Compter les fichiers CSV de prédictions et constater qu'il y en a 24.
4. Ouvrir deux ou trois figures au hasard et vérifier que les axes sont nommés, que la zone ombrée de l'intervalle de confiance est visible et que la référence est marquée.
5. Lancer les tests testthat et constater qu'au moins 5 tests réussissent sans échec.

```bash
Rscript src/models/dlnm_predict.R
ls docs/figures/dlnm_overall_*.png | wc -l
ls docs/figures/dlnm_3d_*.png | wc -l
ls docs/figures/dlnm_lags_*.png | wc -l
ls models/dlnm_predictions_*.csv | wc -l
Rscript -e 'testthat::test_file("tests/test_dlnm_predict.R")'
```

**Hors périmètre :** Ce ticket ne couvre pas le calcul des multiplicateurs pour une hausse de 10 µg/m³ ni leur interprétation, traités dans le ticket suivant, ni la méta-analyse entre départements.

**Révisions :**

- Révision du 10/12/2026 : ajout d'un niveau de référence commun (cen) obligatoire pour lire un effet avec une spline sur l'exposition ; plage d'exposition à partir du minimum observé plutôt que de 0 (souvent hors données pour l'ozone) ; un fichier de prédictions par modèle.

---

### PULMO-029 · Estimation des multiplicateurs de taux exponentiés (pseudo risques relatifs)

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M4
- **Dépendances :** PULMO-027 (Ajustement des 24 modèles DLNM gaussiens, 8 départements et 3 polluants), PULMO-028 (Prédictions du modèle DLNM et courbes exposition-réponse)

**Contexte**

Les courbes d'exposition-réponse montrent la forme de l'effet, mais les épidémiologistes lisent plutôt un chiffre simple : de combien le taux de passages aux urgences est multiplié quand le polluant augmente de 10 µg/m³. Avec une spline sur l'exposition, cet effet change selon le niveau de départ, et il n'existe pas « un coefficient pour 10 unités ». Pour obtenir un chiffre unique par département, comparable à la littérature, on ajuste donc une version des modèles où la dimension de l'exposition est linéaire (argvar=list(fun='lin')), avec la même structure de retard et les mêmes variables de confusion que le ticket PULMO-027. Comme le modèle est gaussien sur le logarithme du taux, l'exponentielle d'un effet est un multiplicateur de taux et non un risque relatif strict, qui supposerait un modèle de Poisson.

**Objectif**

Ajuster les 24 modèles à exposition linéaire, calculer pour chacun les multiplicateurs de taux par retard et cumulé pour une hausse de 10 µg/m³, avec leur intervalle de confiance à 95 %, et rédiger leur guide de lecture.

**Tâches**

- Écrire le script R src/models/dlnm_rr.R qui, pour chaque département et chaque polluant, construit une cross-basis avec argvar=list(fun='lin') et l'arglag du ticket PULMO-026, puis ajuste le modèle avec les mêmes variables de confusion que le ticket PULMO-027.
- Calculer avec crosspred(cb, model, at=10, cen=0) le multiplicateur pour une hausse de 10 µg/m³ à chaque retard de 0 à 4 semaines (matRRfit, matRRlow, matRRhigh) et l'effet cumulé sur 0 à 4 semaines (allRRfit, allRRlow, allRRhigh), les intervalles étant calculés par crosspred à partir de la matrice de variance-covariance des coefficients.
- Enregistrer aussi, pour la méta-analyse, l'effet cumulé sur l'échelle logarithmique (allfit) et son erreur standard (allse).
- Comparer, pour chaque modèle, l'AIC du modèle linéaire à celui du modèle spline du ticket PULMO-027, et signaler les cas où la relation est nettement non linéaire.
- Enregistrer trois tableaux CSV, un par polluant, contenant une ligne par département.
- Rédiger le document docs/dlnm_rr_interpretation.md qui explique comment lire un multiplicateur de taux et quelles sont ses limites.
- Écrire les tests testthat qui vérifient la cohérence des multiplicateurs, des intervalles et des fichiers produits.

**Critères de validation**

- [ ] La commande Rscript src/models/dlnm_rr.R se termine avec le code de sortie 0 en moins de 10 minutes.
- [ ] Les 24 modèles à exposition linéaire sont ajustés avec argvar=list(fun='lin'), la même structure de retard et les mêmes variables de confusion que les modèles principaux, et ils ont tous convergé.
- [ ] Les multiplicateurs pour une hausse de 10 µg/m³ sont obtenus avec crosspred(cb, model, at=10, cen=0), séparément pour les retards 0, 1, 2, 3 et 4 semaines, soit cinq valeurs par modèle, et cumulés sur 0 à 4 semaines, avec leurs intervalles de confiance à 95 %.
- [ ] Les fichiers models/dlnm_rr_pm25.csv, models/dlnm_rr_no2.csv et models/dlnm_rr_o3.csv comptent chacun 8 lignes de départements et les colonnes dept, lag0_rr, lag0_ci_lower, lag0_ci_upper, puis les mêmes colonnes pour les retards 1 à 4, cumul_rr, cumul_ci_lower, cumul_ci_upper, cumul_log et cumul_se, ainsi que aic_lin et aic_spline.
- [ ] Le document docs/dlnm_rr_interpretation.md explique que le résultat est un multiplicateur de taux et non un risque relatif strict puisque le modèle est gaussien sur le logarithme, donne l'exemple qu'un multiplicateur de 1,05 signifie une hausse de 5 % du taux pour 10 µg/m³ supplémentaires, précise que ce chiffre résume une relation supposée linéaire et renvoie aux courbes du ticket PULMO-028 pour la forme réelle, et décrit les limites, dont le fait que le dénominateur est l'activité des urgences et non la population.
- [ ] Les tests testthat de tests/test_dlnm_rr.R sont au nombre d'au moins 5 et vérifient que les multiplicateurs sont strictement positifs, que la borne basse est inférieure au multiplicateur lui-même, lui-même inférieur à la borne haute, que les 3 CSV sont créés, que exp(cumul_log) est égal à cumul_rr et que le document d'interprétation existe.
- [ ] La couverture de code des tests R est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script avec Rscript et vérifier qu'il se termine sans erreur en moins de 10 minutes.
2. Compter les fichiers models/dlnm_rr_*.csv et constater qu'il y en a 3.
3. Compter les lignes du fichier models/dlnm_rr_pm25.csv et constater qu'il y en a 9, soit l'en-tête et les 8 départements.
4. Lire le tableau des multiplicateurs cumulés et vérifier que toutes les valeurs sont strictement positives et cohérentes avec cumul_log.
5. Lancer les tests testthat et constater qu'au moins 5 tests réussissent.

```bash
Rscript src/models/dlnm_rr.R
ls models/dlnm_rr_*.csv | wc -l
wc -l models/dlnm_rr_pm25.csv
Rscript -e 'rr <- read.csv("models/dlnm_rr_pm25.csv"); print(summary(rr$cumul_rr)); stopifnot(all(rr$cumul_rr > 0), all(abs(exp(rr$cumul_log) - rr$cumul_rr) < 1e-6))'
Rscript -e 'testthat::test_file("tests/test_dlnm_rr.R")'
```

**Hors périmètre :** Ce ticket ne couvre pas la combinaison des résultats des huit départements, qui relève de la méta-analyse du ticket suivant, ni les tracés des courbes d'exposition-réponse.

**Révisions :**

- Révision du 10/12/2026 : avec une spline sur l'exposition il n'existe pas de coefficient unique « pour 10 unités » ; les multiplicateurs sont désormais calculés sur des modèles à exposition linéaire (fun='lin') avec crosspred, qui fournit directement les intervalles (plus besoin de méthode delta ou de bootstrap) ; ajout de l'effet cumulé en logarithme et de son erreur standard pour la méta-analyse.

---

### PULMO-030 · Méta-analyse des résultats DLNM sur les 8 départements

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M4
- **Dépendances :** PULMO-029 (Estimation des multiplicateurs de taux exponentiés (pseudo risques relatifs))

**Contexte**

Chaque département a son propre modèle, ce qui donne huit estimations par polluant. Pour dégager un effet régional, il faut les combiner par une méta-analyse, c'est-à-dire une moyenne pondérée par l'inverse de la variance de chaque estimation. Il faut aussi mesurer l'hétérogénéité entre départements. Avec seulement 8 départements, la variance entre départements est estimée de façon imprécise : la correction de Knapp et Hartung est donc recommandée pour des intervalles de confiance honnêtes. Les 8 départements partagent par ailleurs des variables régionales (incidence Sentinelles, vacances, météo voisine), leurs estimations ne sont donc pas totalement indépendantes, ce qui doit figurer dans les limites. L'hypothèse de travail est que les départements urbains et périurbains pourraient différer sensiblement, mais cette hypothèse doit être testée et non supposée, et les critères ci-dessous sont valables quel que soit le résultat observé.

**Objectif**

Combiner pour chacun des trois polluants les effets cumulés linéaires des 8 départements, quantifier l'hétérogénéité avec la statistique Q de Cochran et l'indice I au carré, produire les graphiques et tableaux associés et, en complément, combiner les courbes non linéaires par une méta-analyse multivariée.

**Tâches**

- Écrire le script R src/models/dlnm_metaanalysis.R qui lit, dans les fichiers du ticket PULMO-029, l'effet cumulé sur l'échelle logarithmique (cumul_log) et son erreur standard (cumul_se) pour chaque polluant et chaque département.
- Ajuster pour chaque polluant une méta-analyse à effets aléatoires avec metafor::rma(yi=cumul_log, sei=cumul_se, method='REML', test='knha'), et comparer avec un modèle à effet fixe pondéré par l'inverse de la variance.
- Calculer le test d'hétérogénéité Q de Cochran, avec sa valeur p, et l'indice I au carré, qui exprime la part de variation entre départements non due au hasard.
- Tracer pour chaque polluant un diagramme en forêt avec metafor::forest, où chaque ligne est un département et le losange représente l'effet combiné, sur l'échelle des multiplicateurs.
- En complément, réduire chaque modèle spline du ticket PULMO-027 à sa courbe cumulée avec dlnm::crossreduce, combiner les coefficients des 8 départements avec mixmeta::mixmeta, et tracer la courbe exposition-réponse régionale.
- Enregistrer les résultats dans trois fichiers CSV, un par polluant.
- Écrire les tests testthat qui vérifient la convergence, la validité de Q et de I au carré et la création des fichiers.

**Critères de validation**

- [ ] La commande Rscript src/models/dlnm_metaanalysis.R se termine avec le code de sortie 0 en moins de 5 minutes.
- [ ] Trois méta-analyses sont réalisées, une pour PM2.5, une pour NO2 et une pour O3, chacune combinant les 8 départements avec metafor::rma sur cumul_log et cumul_se, avec la méthode REML à effets aléatoires et la correction de Knapp et Hartung (test='knha'), et la convergence de l'algorithme est vérifiée.
- [ ] Le test de Cochran est rapporté avec la statistique Q, 7 degrés de liberté et la valeur p, et l'interprétation indique qu'une valeur p inférieure à 0,05 signifie une hétérogénéité significative, en rappelant que ce test a peu de puissance avec 8 départements, quel que soit le résultat observé.
- [ ] L'indice I au carré, égal à Q moins les degrés de liberté, divisé par Q, multiplié par 100, et borné à 0, est calculé et rapporté, avec la lecture documentée suivante, faible en dessous de 25 %, modérée de 25 à 50 %, substantielle au dessus de 50 %, quelle que soit la valeur observée.
- [ ] Trois diagrammes en forêt sont enregistrés dans docs/figures/dlnm_forest_*.png, avec une ligne par département, un losange pour l'effet combiné et l'intervalle de confiance à 95 %, sur l'échelle des multiplicateurs pour 10 µg/m³.
- [ ] Trois courbes exposition-réponse régionales issues de crossreduce et mixmeta sont enregistrées dans docs/figures/dlnm_meta_curve_*.png, avec le niveau de référence du ticket PULMO-028.
- [ ] Les fichiers models/dlnm_meta_pm25.csv, models/dlnm_meta_no2.csv et models/dlnm_meta_o3.csv contiennent les colonnes polluant, pooled_rr, pooled_ci_lower, pooled_ci_upper, Q, Q_p, I2 et tau2.
- [ ] La section des limites du rapport mentionne la non-indépendance partielle des 8 estimations, due aux variables régionales partagées.
- [ ] Les tests testthat de tests/test_dlnm_meta.R sont au nombre d'au moins 5 et vérifient que l'ajustement converge, que Q est calculé, que I au carré est compris entre 0 et 100 %, que les diagrammes en forêt sont créés et que les fichiers CSV sont enregistrés.
- [ ] La couverture de code des tests R est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script avec Rscript et vérifier qu'il se termine sans erreur en moins de 5 minutes.
2. Compter les fichiers models/dlnm_meta_*.csv et les diagrammes docs/figures/dlnm_forest_*.png et constater qu'il y en a 3 de chaque.
3. Lire le fichier du polluant PM2.5 et vérifier que la valeur de I au carré est comprise entre 0 et 100.
4. Ouvrir un diagramme en forêt et vérifier que les 8 départements et le losange de l'effet combiné sont visibles.
5. Lancer les tests testthat et constater qu'au moins 5 tests réussissent.

```bash
Rscript src/models/dlnm_metaanalysis.R
ls models/dlnm_meta_*.csv | wc -l
ls docs/figures/dlnm_forest_*.png | wc -l
ls docs/figures/dlnm_meta_curve_*.png | wc -l
Rscript -e 'meta <- read.csv("models/dlnm_meta_pm25.csv"); print(meta); stopifnot(all(meta$I2 >= 0 & meta$I2 <= 100))'
Rscript -e 'testthat::test_file("tests/test_dlnm_meta.R")'
```

**Hors périmètre :** Ce ticket ne couvre pas l'explication des différences entre départements par des caractéristiques locales, ni le recalcul des modèles individuels.

**Révisions :**

- Révision du 10/12/2026 : méta-analyse sur l'effet cumulé en logarithme issu des modèles linéaires (#29) ; correction de Knapp et Hartung pour 8 départements ; ajout de la méta-analyse multivariée des courbes (crossreduce et mixmeta), approche de référence de Gasparrini ; mention de la non-indépendance des estimations ; colonnes renommées pooled_rr.

---

### PULMO-031 · Analyses de sensibilité du DLNM, sans la période Covid et avec d'autres paramètres

- **Estimation :** L
- **Priorité :** MVP
- **Jalon :** M4
- **Dépendances :** PULMO-030 (Méta-analyse des résultats DLNM sur les 8 départements)

**Contexte**

Les résultats du DLNM (modèle à retards distribués non linéaires) dépendent de choix méthodologiques, comme le nombre de degrés de liberté des splines (courbes lisses qui décrivent la forme de la relation), la souplesse de la spline du temps, la durée maximale des retards ou le traitement de la période Covid, pendant laquelle les comportements de recours aux urgences ont été atypiques. Une conclusion n'est crédible que si elle résiste à ces variations. Ce ticket mesure à quel point les effets des modèles principaux changent quand on modifie ces choix, sans présupposer le résultat.

**Objectif**

Réajuster les modèles DLNM avec des variantes méthodologiques et quantifier les écarts relatifs de leurs effets cumulés par rapport aux modèles principaux.

**Tâches**

- Écrire le script R src/models/dlnm_sensitivity.R qui reprend la spécification des modèles principaux des tickets PULMO-027 (splines) et PULMO-029 (exposition linéaire), en réutilisant la fonction build_crossbasis du ticket PULMO-026.
- Mesurer deux quantités pour chaque variante : l'effet cumulé pour 10 µg/m³ des modèles à exposition linéaire (cumul_log du ticket PULMO-029), et, pour les variantes qui touchent la forme de l'exposition, le multiplicateur cumulé des modèles splines au 75e centile régional du polluant par rapport au niveau de référence du ticket PULMO-028.
- Période Covid : réajuster les modèles en excluant les semaines où periode_covid vaut TRUE (2021 dans les données, Odissé commençant en 2021-W01), puis en ajoutant l'indicateur periode_covid au modèle.
- Spline du temps : réajuster avec 2, 4, 5 puis 6 degrés de liberté par an, en plus du choix principal lu dans la configuration, pour mesurer la part de confusion saisonnière dans les effets des modèles principaux.
- Forme de l'exposition : réajuster les modèles splines avec 2 puis 4 degrés de liberté pour l'exposition, en plus du choix principal.
- Retards : réajuster avec des retards maximaux de 2 puis 3 semaines, en plus du choix principal à 4 semaines, avec un degré de polynôme de retard égal au minimum entre le degré principal et le retard maximal, et avec un polynôme de degré 1 au lieu de 2.
- Pollen : si le pollen est dans le modèle principal, réajuster sans lui, sinon réajuster avec lui sur les semaines où il est disponible.
- Modèle multipolluant (décision du ticket PULMO-023) : réajuster pour chaque département un modèle qui contient les cross-basis linéaires des trois polluants ensemble, avec les mêmes variables de confusion, et en tirer l'effet cumulé pour 10 µg/m³ de chaque polluant ajusté sur les deux autres.
- Terme autorégressif : réajuster les modèles à exposition linéaire avec le résidu de la semaine précédente du modèle principal comme covariable, comme la sensibilité du ticket PULMO-027, et comparer l'effet et la valeur p de Ljung et Box.
- Rassembler dans un tableau les effets de toutes les variantes et calculer les écarts relatifs avec les modèles principaux.
- Rédiger le rapport docs/dlnm_sensitivity_report.md avec les graphiques de comparaison entre modèle principal et variantes.
- Écrire les tests testthat qui vérifient la convergence, la structure du modèle multipolluant, la création du tableau, le calcul des écarts et l'existence du rapport.

**Critères de validation**

- [ ] La commande Rscript src/models/dlnm_sensitivity.R se termine avec le code de sortie 0 en moins de 30 minutes, malgré le grand nombre de modèles alternatifs.
- [ ] Pour chacune des 24 combinaisons de département et de polluant, les variantes sans_covid, avec_covid, time2, time4, time5, time6, lag2, lag3, arglag1, pollen, multipolluant et ar1 sont ajustées sur le modèle à exposition linéaire, et les variantes df2 et df4 sur le modèle spline, et tous les modèles ont convergé.
- [ ] Aucune variante n'utilise un degré de polynôme de retard supérieur au retard maximal, ce que vérifie un test.
- [ ] Le fichier models/dlnm_sensitivity.csv compte 24 lignes de données (8 départements multipliés par 3 polluants) avec les colonnes dept, polluant, coef_principal, coef_sans_covid, coef_avec_covid, coef_time2, coef_time4, coef_time5, coef_time6, coef_lag2, coef_lag3, coef_arglag1, coef_pollen, coef_multipolluant, coef_ar1, eff_p75_principal, eff_p75_df2, eff_p75_df4, ainsi que les écarts relatifs calculés.
- [ ] Le rapport docs/dlnm_sensitivity_report.md présente les écarts relatifs moyens par variante, des graphiques de dispersion comparant le modèle principal à chaque variante, et une lecture de la robustesse selon laquelle un écart relatif inférieur à 20 % est jugé robuste, en notant qu'un écart relatif est instable quand l'effet principal est proche de zéro et qu'il faut alors comparer aussi les intervalles de confiance. Il contient une section sur la confusion saisonnière qui indique comment évoluent les effets de PM2.5, NO2 et O3 quand la spline du temps passe de 2 à 6 degrés de liberté par an, quand les trois polluants sont dans le même modèle et quand le terme autorégressif est ajouté.
- [ ] Les tests testthat de tests/test_dlnm_sensitivity.R sont au nombre d'au moins 5 et vérifient que les modèles convergent, que les degrés de retard sont valides, que le modèle multipolluant contient bien les trois cross-basis, que le CSV est créé, que les écarts sont calculés et que le rapport existe.
- [ ] La couverture de code des tests R est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script avec Rscript et vérifier qu'il se termine sans erreur en moins de 30 minutes.
2. Compter les lignes du fichier models/dlnm_sensitivity.csv et constater qu'il y en a 25, en-tête compris.
3. Afficher le résumé statistique du tableau et vérifier qu'aucune colonne d'effet ne contient de valeur manquante, hors coef_pollen si le pollen est indisponible.
4. Lire le rapport et vérifier que les graphiques de comparaison sont présents.
5. Lancer les tests testthat et constater qu'au moins 5 tests réussissent.

```bash
Rscript src/models/dlnm_sensitivity.R
wc -l models/dlnm_sensitivity.csv
Rscript -e 'sens <- read.csv("models/dlnm_sensitivity.csv"); print(summary(sens)); stopifnot(nrow(sens)==24)'
Rscript -e 'testthat::test_file("tests/test_dlnm_sensitivity.R")'
```

**Hors périmètre :** Ce ticket ne couvre pas le changement de famille de distribution, traité dans le ticket suivant, ni la modification des modèles principaux eux-mêmes.

**Révisions :**

- Révision du 10/12/2026 : avec le paramétrage d'origine (polynôme de degré 4), les variantes à 2 ou 3 semaines de retard ne pouvaient pas être ajustées ; le degré est désormais borné par le retard maximal. Ajout des variantes sur la spline du temps, sur l'indicateur Covid (retiré du modèle principal) et sur le pollen ; distinction entre l'effet linéaire pour 10 µg/m³ et l'effet spline au 75e centile.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).
- Révision du 12/12/2026 (résultats des tickets PULMO-027 à PULMO-029) : les modèles monopolluants donnent des effets anormalement forts pour PM2.5 et NO2 et un effet protecteur de l'ozone, signe probable de confusion saisonnière. Ajout des variantes time5, time6, multipolluant (le modèle multipolluant de la décision PULMO-023 passe en sensibilité, les modèles principaux restant monopolluants) et ar1, et d'une section du rapport sur la confusion saisonnière.

---

### PULMO-032 · Analyse de sensibilité avec les familles quasi-binomiale et bêta

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M4
- **Dépendances :** PULMO-027 (Ajustement des 24 modèles DLNM gaussiens, 8 départements et 3 polluants)

**Contexte**

Le modèle principal est gaussien sur le logarithme du taux plus un. C'est simple, mais le taux pour 100 000 passages est une proportion bornée, ce qui peut justifier d'autres familles de distribution. Le modèle quasi-binomial gère une proportion avec une dispersion libre, et la régression bêta (package betareg) est conçue pour des valeurs strictement comprises entre 0 et 1. Ce ticket les compare au modèle principal sur un département test pour vérifier que les conclusions ne dépendent pas de la famille retenue.

**Objectif**

Ajuster des modèles quasi-binomial et bêta pour Paris et les trois polluants, comparer leurs coefficients à ceux du modèle gaussien et documenter les limites de chaque approche.

**Tâches**

- Écrire le script R src/models/dlnm_alternative_families.R qui traite le département test de Paris, numéro 75, pour les trois polluants.
- Ajuster trois modèles quasi-binomial avec la fonction glm sur la proportion du taux rapporté à 100 000, et vérifier leur convergence.
- Ajuster trois modèles de régression bêta avec la fonction betareg::betareg, en transformant le taux en proportion strictement comprise entre 0 et 1, et vérifier leur convergence.
- Comparer les coefficients des trois familles avec ceux du modèle principal gaussien du ticket PULMO-027 dans un tableau CSV, avec l'écart relatif.
- Rédiger le document docs/dlnm_alternative_families.md avec les équations, l'interprétation des coefficients et les limites de chaque famille.
- Écrire les tests testthat qui vérifient la convergence, la création du tableau et du document, et la validité des coefficients.

**Critères de validation**

- [ ] La commande Rscript src/models/dlnm_alternative_families.R se termine avec le code de sortie 0 en moins de 10 minutes.
- [ ] Trois modèles quasi-binomial sont ajustés avec glm(cbind(taux, 100000 - taux) ~ cb.polluant + ..., family = quasibinomial()), un par polluant PM2.5, NO2 et O3, pour le département 75, et leur convergence est vérifiée.
- [ ] Trois modèles de régression bêta sont ajustés avec betareg::betareg sur la variable (taux + 0,01) divisée par 100000,01, ce qui garantit une proportion strictement comprise entre 0 et 1, et leur convergence est vérifiée.
- [ ] Le fichier models/dlnm_alternative_families.csv compte 4 lignes, l'en-tête et les 3 polluants, avec les colonnes polluant, coef_gaussien, coef_quasibinom, coef_beta et ecart_relatif_pct.
- [ ] Le document docs/dlnm_alternative_families.md compte au moins 50 lignes et présente les équations des trois modèles, l'interprétation de leurs coefficients, à savoir un multiplicateur de taux pour le gaussien, un rapport de cotes pour le quasi-binomial et un changement de proportion pour le bêta.
- [ ] Ce même document décrit les limites, le modèle gaussien étant simple mais approximatif et le modèle bêta plus précis mais exigeant une transformation plus complexe, et il énonce la recommandation finale de garder le gaussien pour le produit minimal viable et d'utiliser les autres familles en analyse de sensibilité.
- [ ] Les tests testthat de tests/test_dlnm_alternative.R sont au nombre d'au moins 4 et vérifient que les 3 modèles convergent, que le CSV est créé, que le document est créé et que tous les coefficients sont des nombres finis.
- [ ] La couverture de code des tests R est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script avec Rscript et vérifier qu'il se termine sans erreur en moins de 10 minutes.
2. Compter les lignes du fichier de comparaison et constater qu'il y en a 4.
3. Ouvrir le tableau et vérifier que chaque polluant a un coefficient pour les trois familles, sans valeur manquante.
4. Compter les lignes du document et constater qu'il y en a au moins 50.
5. Lancer les tests testthat et constater qu'au moins 4 tests réussissent.

```bash
Rscript src/models/dlnm_alternative_families.R
wc -l models/dlnm_alternative_families.csv
wc -l docs/dlnm_alternative_families.md
Rscript -e 'testthat::test_dir("tests/")'
```

**Hors périmètre :** Ce ticket ne couvre que le département de Paris et ne généralise pas à tous les départements. Il ne remplace pas le modèle principal gaussien.

---

### PULMO-033 · Comparaison des résultats avec la littérature scientifique

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M4
- **Dépendances :** PULMO-029 (Estimation des multiplicateurs de taux exponentiés (pseudo risques relatifs)), PULMO-030 (Méta-analyse des résultats DLNM sur les 8 départements)

**Contexte**

Des multiplicateurs de taux n'ont de valeur que s'ils sont situés par rapport à ce que la recherche a déjà publié. Les références françaises sont le Programme de surveillance air et santé, appelé PSAS, et l'évaluation quantitative des impacts sanitaires de la pollution atmosphérique de Santé publique France, appelée EQIS-PA et couvrant 2016 à 2019. S'y ajoutent des études internationales, comme les méta-analyses de l'Organisation mondiale de la santé et de l'Agence européenne pour l'environnement. Les méthodes diffèrent, avec un modèle gaussien sur le logarithme des taux ici contre un modèle de Poisson sur des comptages ailleurs, ce qui explique une partie des écarts attendus.

**Objectif**

Rédiger un document qui compare les multiplicateurs de taux de PulmoAI avec les risques relatifs publiés et qui discute les écarts méthodologiques.

**Tâches**

- Rechercher et lire au moins 10 sources pertinentes, dont les publications de Santé publique France, les lignes directrices de l'Organisation mondiale de la santé, les rapports de l'Agence européenne pour l'environnement, la méta-analyse d'Atkinson de 2014 et l'étude de Pascal de 2013 sur la France.
- Rédiger la revue de littérature dans le document docs/dlnm_comparison_literature.md avec les huit sections demandées.
- Construire un tableau comparatif au format Markdown qui place les résultats poolés de PulmoAI en regard d'au moins 5 études de la littérature.
- Calculer les écarts relatifs entre PulmoAI et la littérature, puis les interpréter en distinguant les causes méthodologiques.
- Rédiger la liste des références au format APA ou Vancouver, avec les liens et les dates de consultation.

**Critères de validation**

- [ ] Le document docs/dlnm_comparison_literature.md compte au moins 80 lignes et comporte les sections Introduction, Rappel de la méthodologie PulmoAI, Revue de la littérature, Tableau comparatif, Discussion des écarts, Limites, Conclusion et Références.
- [ ] La revue de littérature cite au moins 10 sources, parmi lesquelles Santé publique France pour le PSAS et l'EQIS-PA, les lignes directrices de qualité de l'air de l'Organisation mondiale de la santé, les rapports de l'Agence européenne pour l'environnement, Atkinson 2014 et Pascal 2013, au format bibliographique APA ou Vancouver.
- [ ] Le tableau comparatif au format Markdown comporte les colonnes Étude, Polluant, Population, Période, Maille temporelle, Modèle, Risque relatif pour 10 microgrammes par mètre cube et Intervalle de confiance à 95 %.
- [ ] Le tableau comparatif contient une ligne pour PulmoAI, à partir des coefficients du ticket PULMO-029 poolés par le ticket PULMO-030, et au moins 5 lignes d'études issues de la littérature.
- [ ] La discussion calcule les écarts relatifs en pourcentage entre PulmoAI et chaque étude, interprète les différences méthodologiques, à savoir le modèle gaussien contre le modèle de Poisson, le dénominateur d'activité des urgences contre la population, l'inclusion de la période Covid et la géographie de l'Île-de-France contre la France ou l'Europe, et commente la cohérence des ordres de grandeur.
- [ ] La section Références compte au moins 10 sources, chacune avec une adresse accessible, soit un identifiant DOI soit un lien de Santé publique France, et une date de consultation.

**Comment vérifier**

1. Compter les lignes du document et constater qu'il y en a au moins 80.
2. Compter les identifiants DOI présents et constater qu'il y en a au moins 5.
3. Rechercher les mentions des sources majeures PSAS, EQIS, Pascal, Atkinson et OMS et constater qu'il y en a au moins 5.
4. Compter les lignes du tableau Markdown et constater qu'il y en a au moins 10, en-tête compris.
5. Ouvrir trois liens de la section Références au hasard et vérifier qu'ils mènent bien à la source citée.

```bash
wc -l docs/dlnm_comparison_literature.md
grep -c '10\..*/' docs/dlnm_comparison_literature.md
grep -E '(PSAS|EQIS|Pascal|Atkinson|WHO|OMS)' docs/dlnm_comparison_literature.md | wc -l
grep '|' docs/dlnm_comparison_literature.md | wc -l
```

**Hors périmètre :** Ce ticket ne produit aucun nouveau calcul statistique et ne couvre pas le rapport scientifique complet, traité dans le ticket suivant.

---

### PULMO-034 · Rapport scientifique complet sur le DLNM

- **Estimation :** L
- **Priorité :** MVP
- **Jalon :** M4
- **Dépendances :** PULMO-033 (Comparaison des résultats avec la littérature scientifique)

**Contexte**

Les résultats du DLNM (modèle à retards distribués non linéaires) doivent être rassemblés dans un rapport scientifique autonome, qui puisse être relu par des tiers et servir de base à une publication. Il suit la structure IMRaD, c'est-à-dire Introduction, Méthodes, Résultats et Discussion, et il est contrôlé avec la liste STROBE, une grille internationale de 22 items qui garantit la qualité de présentation des études observationnelles. Le rapport doit être reproductible et honnête sur ses limites.

**Objectif**

Produire le rapport docs/rapport_dlnm.pdf, rédigé en LaTeX ou en Word, qui présente la méthode, les résultats avec leurs intervalles de confiance, la discussion et les références.

**Tâches**

- Rédiger l'introduction, qui présente le contexte de la pollution et de la santé respiratoire ainsi que les objectifs de PulmoAI.
- Rédiger les méthodes, qui décrivent les données OSCOUR (surveillance des urgences), Atmo (qualité de l'air) et ERA5 (météorologie), les équations du DLNM avec ses bases croisées, ses splines et ses polynômes, la justification du modèle gaussien sur le logarithme du taux plus un, et le contrôle des facteurs de confusion.
- Rédiger les résultats, avec les tableaux de multiplicateurs de taux, les courbes d'exposition-réponse, les diagrammes en forêt de la méta-analyse et les analyses de sensibilité.
- Rédiger la discussion, avec la comparaison à la littérature, l'interprétation des multiplicateurs de taux et les limites liées au dénominateur et à la maille hebdomadaire.
- Rédiger la conclusion et la liste d'au moins 15 références.
- Faire appliquer par un relecteur extérieur la liste STROBE et en joindre le résultat en annexe.
- Générer le fichier PDF avec pdflatex, ou avec pandoc à partir de Word.

**Critères de validation**

- [ ] Le fichier docs/rapport_dlnm.pdf est généré avec pdflatex ou avec pandoc à partir de Word, et il contient les sections complètes Introduction, Méthodes, Résultats et Discussion selon la structure IMRaD.
- [ ] Tous les résultats chiffrés, qu'il s'agisse des coefficients du DLNM, des méta-analyses ou des analyses de sensibilité, sont présentés avec leur intervalle de confiance à 95 %, et aucun résultat chiffré n'apparaît sans intervalle.
- [ ] Chaque figure cite le script source, par exemple un fichier src/models/dlnm_*.R ou un carnet notebooks/*.ipynb, et les commandes de reproduction sont documentées en annexe ou dans le fichier README.
- [ ] La discussion consacre une partie d'au moins 2 pages aux limites, qui couvrent le fait que le taux n'est pas un effectif et que le dénominateur est l'activité des urgences, l'agrégation à la semaine, le biais écologique qui consiste à tirer des conclusions sur des individus à partir de données de population, et l'absence de données individuelles sur les comorbidités.
- [ ] Les références comptent au moins 15 sources, dont Gasparrini pour le package dlnm et ses études de séries temporelles de 2010 à 2016, et Santé publique France pour le PSAS et l'EQIS-PA, au format APA ou Vancouver, avec un fichier bibtex ou équivalent.
- [ ] La liste STROBE, grille de 22 items de présentation des études observationnelles, est appliquée par un relecteur extérieur à l'équipe, chacun des 22 items est évalué, et l'annexe du rapport liste les items validés avec une justification pour tout item jugé non applicable.

**Comment vérifier**

1. Lire les métadonnées du PDF avec pdfinfo et vérifier que le fichier existe et qu'il compte plusieurs pages.
2. Extraire le texte du PDF et vérifier que les titres des quatre sections IMRaD apparaissent au moins une fois chacun.
3. Compter les mentions d'intervalle de confiance à 95 % dans le texte extrait et constater qu'il y en a au moins 15.
4. Vérifier que la mention STROBE figure dans le rapport ou dans son annexe, avec les 22 items évalués.
5. Rechercher dans les sources du rapport les références Gasparrini, PSAS et EQIS et constater qu'il y en a au moins 3.

```bash
pdfinfo docs/rapport_dlnm.pdf
pdftotext docs/rapport_dlnm.pdf - | grep -E '(Introduction|Méthodes|Résultats|Discussion)' | wc -l
pdftotext docs/rapport_dlnm.pdf - | grep -ciE 'IC 95 ?%|CI 95 ?%|95 ?% CI|confidence interval'
pdftotext docs/rapport_dlnm.pdf - | grep -i 'STROBE'
grep -E '(Gasparrini|PSAS|EQIS)' docs/rapport_dlnm.tex docs/rapport_dlnm.md | wc -l
```

**Hors périmètre :** Ce ticket ne couvre pas la partie de prédiction par apprentissage automatique, qui fera l'objet d'un rapport distinct, ni la soumission du rapport à une revue.

---

## Epic 10-ML

### PULMO-035 · Découpage temporel des données en entraînement et test

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-017 (Création des variables dérivées avec retards de 0 à 4 semaines et variables cycliques)

**Contexte**

Pour évaluer honnêtement un modèle de prévision, il faut le tester sur des périodes qu'il n'a jamais vues. Avec des séries temporelles, un tirage au hasard fuiterait l'information du futur vers l'entraînement. Ce ticket sépare donc les données de façon chronologique, avec les années ISO 2021 à 2024 pour l'entraînement et 2025 à la dernière semaine publiée de 2026 pour le test, et il contrôle qu'il n'y a aucune fuite temporelle.

**Objectif**

Découper le fichier des variables en un jeu d'entraînement et un jeu de test chronologiques, vérifier l'absence de fuite et comparer les distributions des deux jeux.

**Tâches**

- Écrire le script Python src/models/split_data.py qui lit le fichier data/features/features.csv.
- Séparer les données avec les semaines de 2021-W05 (première semaine après la suppression des 4 premières semaines par PULMO-017) à 2024-W52 pour l'entraînement et de 2025-W01 à la dernière semaine disponible pour le test, les bornes étant lues dans config/config.yaml, puis enregistrer data/models/train.csv et data/models/test.csv.
- Vérifier automatiquement que la dernière semaine du jeu d'entraînement précède strictement la première semaine du jeu de test, en comparant des dates (lundi de chaque semaine) et non des chaînes de caractères.
- Calculer les moyennes et les écarts types du taux d'asthme, des polluants PM2.5, NO2 et O3 et de la température dans chaque jeu, et comparer leurs distributions avec le test de Kolmogorov-Smirnov, qui mesure si deux échantillons suivent la même loi.
- Enregistrer ces statistiques dans le fichier logs/split_stats.log.
- Écrire les tests pytest correspondants.

**Critères de validation**

- [ ] La commande python src/models/split_data.py se termine avec le code de sortie 0 et produit les fichiers data/models/train.csv et data/models/test.csv.
- [ ] Le jeu d'entraînement contient les semaines de 2021-W05 à 2024-W52, soit les 208 semaines de 2021 à 2024 moins les 4 premières supprimées par la construction des retards, donc 204 semaines pour 8 départements, soit 1632 lignes, et le jeu de test contient les semaines de 2025-W01 à la dernière semaine disponible, soit environ 100 semaines pour 8 départements et environ 800 lignes.
- [ ] La part de lignes d'entraînement est calculée et enregistrée dans le journal, et elle est comprise entre 65 % et 85 % du total.
- [ ] La vérification automatique du script confirme que la plus grande semaine du jeu d'entraînement est strictement antérieure à la plus petite semaine du jeu de test.
- [ ] Le fichier logs/split_stats.log contient les moyennes et écarts types du taux d'asthme, de PM2.5, de NO2, d'O3 et de la température pour chaque jeu, ainsi que le résultat du test de Kolmogorov-Smirnov, une valeur p inférieure ou égale à 0,05 produisant un avertissement non bloquant.
- [ ] Le fichier data/models/train.csv compte entre 1550 et 1700 lignes selon le nettoyage appliqué après la construction des variables, et le fichier data/models/test.csv compte entre 750 et 850 lignes.
- [ ] Les tests pytest de tests/test_split_data.py sont au nombre d'au moins 5 et vérifient la part d'entraînement, l'absence de fuite temporelle, la création des fichiers, l'identité des colonnes entre les deux jeux et le calcul des statistiques.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur.
2. Compter les lignes des deux fichiers et constater qu'elles respectent les fourchettes attendues.
3. Comparer le lundi de la dernière semaine du jeu d'entraînement et celui de la première semaine du jeu de test avec une commande Python et constater que le premier est antérieur au second.
4. Ouvrir le journal des statistiques et vérifier que chaque variable apparaît pour les deux jeux.
5. Lancer pytest et constater qu'au moins 5 tests réussissent.

```bash
python src/models/split_data.py
wc -l data/models/train.csv
wc -l data/models/test.csv
python -c 'import pandas as pd; f=lambda s: pd.to_datetime(s+"-1", format="%G-W%V-%u"); train = pd.read_csv("data/models/train.csv"); test = pd.read_csv("data/models/test.csv"); assert f(train.semaine).max() < f(test.semaine).min()'
pytest tests/test_split_data.py -v
```

**Hors périmètre :** Ce ticket ne couvre pas la validation croisée pour le réglage des hyperparamètres, qui utilisera un découpage temporel dédié, ni l'entraînement des modèles.

**Révisions :**

- Révision du 10/12/2026 : format de semaine AAAA-Www ; prise en compte des 53 semaines de 2020 et des semaines de fin 2026 non encore publiées ; comparaison des semaines par dates et non par chaînes.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

### PULMO-036 · Modèles de référence, moyenne mobile saisonnière et modèle linéaire généralisé

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-035 (Découpage temporel des données en entraînement et test)

**Contexte**

Un modèle d'apprentissage automatique ne vaut que s'il fait mieux que des méthodes simples. Ce ticket construit deux modèles de référence, appelés baselines, qui serviront d'étalon pour toute la suite. Le premier est une prévision naïve, qui prédit le taux de la semaine à partir de la moyenne des quatre semaines précédentes. Le second est un modèle linéaire généralisé de type quasi-Poisson, qui relie le taux aux polluants, à la météo et à la saisonnalité par une fonction logarithmique.

**Objectif**

Entraîner les deux modèles de référence sur le jeu d'entraînement, les évaluer sur le jeu de test avec quatre métriques et les sauvegarder.

**Tâches**

- Écrire le script Python src/models/baselines.py qui lit les jeux data/models/train.csv et data/models/test.csv.
- Implémenter la prévision naïve, qui prédit pour chaque département le taux de la semaine t comme la moyenne des taux des semaines t moins 4 à t moins 1.
- Gérer le début des séries, où il manque des semaines précédentes, en complétant avec la moyenne globale du département.
- Ajuster avec statsmodels le modèle linéaire généralisé du taux en fonction des polluants PM2.5, NO2 et O3, de la température et de l'humidité au retard 0, de deux termes saisonniers, le sinus et le cosinus de 2 pi fois le numéro de semaine divisé par 52, et d'un effet fixe par département (indicatrices, Paris en référence).
- Calculer sur le jeu de test l'erreur absolue moyenne, la racine de l'erreur quadratique moyenne, le coefficient de détermination et l'erreur absolue moyenne en pourcentage.
- Sauvegarder les modèles et le tableau des métriques, puis écrire les tests pytest.

**Critères de validation**

- [ ] La commande python src/models/baselines.py se termine avec le code de sortie 0 en moins de 5 minutes.
- [ ] La prévision naïve prédit pour chaque département le taux de la semaine t comme la moyenne des taux des semaines t moins 4 à t moins 1, sur une fenêtre glissante de 4 semaines, et le début des séries est complété par la moyenne globale.
- [ ] Le modèle linéaire généralisé est ajusté avec statsmodels.api.GLM sur la famille sm.families.Poisson avec le lien logarithmique sm.families.links.log(), avec une dispersion estimée pour le traitement quasi-Poisson, puis ses prédictions sur le jeu de test sont obtenues avec model.predict(X_test).
- [ ] Les métriques MAE, RMSE, R2 et MAPE sont calculées sur le jeu de test pour chaque référence et enregistrées dans models/baseline_metrics.csv, avec les colonnes baseline, MAE, RMSE, R2 et MAPE.
- [ ] Les fichiers models/baseline_naive.pkl, qui contient le dictionnaire des moyennes mobiles par département, et models/baseline_glm.pkl, qui contient l'objet de résultats statsmodels, sont sauvegardés et pèsent chacun moins de 5 Mo.
- [ ] Les tests pytest de tests/test_baselines.py sont au nombre d'au moins 6 et vérifient le calcul correct de la prévision naïve, la convergence du modèle linéaire généralisé, la forme des prédictions, le calcul des métriques, la sauvegarde des fichiers pkl et l'idempotence, c'est-à-dire qu'une seconde exécution donne les mêmes résultats.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 5 minutes.
2. Lister les deux fichiers pkl et vérifier qu'ils existent et pèsent moins de 5 Mo.
3. Compter les lignes du fichier des métriques et constater qu'il y en a 3, l'en-tête et les 2 références.
4. Afficher le tableau des métriques et vérifier qu'aucune valeur n'est manquante.
5. Lancer pytest et constater qu'au moins 6 tests réussissent.

```bash
python src/models/baselines.py
ls -lh models/baseline_naive.pkl models/baseline_glm.pkl
wc -l models/baseline_metrics.csv
python -c 'import pandas as pd; m = pd.read_csv("models/baseline_metrics.csv"); print(m); assert m.shape[0] == 2'
pytest tests/test_baselines.py -v
```

**Hors périmètre :** Ce ticket ne couvre pas l'entraînement de modèles d'apprentissage automatique comme XGBoost, ni le réglage des hyperparamètres.

**Révisions :**

- Révision du 12/12/2026 (résultats réels) : sans effet département, le modèle linéaire généralisé prédit le même taux pour les 8 départements et n'explique presque rien sur le jeu de test (R2 de 0,03) ; un effet fixe par département est ajouté pour que la référence soit un étalon utile à la règle des 10 % de PULMO-037.

---

### PULMO-037 · Entraînement d'un modèle XGBoost et comparaison aux modèles de référence

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-036 (Modèles de référence, moyenne mobile saisonnière et modèle linéaire généralisé)

**Contexte**

XGBoost est un algorithme d'arbres de décision en cascade, réputé efficace sur les données tabulaires. Il n'est toutefois adopté que s'il apporte un gain net par rapport aux modèles de référence du ticket précédent. La règle du projet est stricte : l'erreur absolue moyenne, appelée MAE, de XGBoost doit être inférieure d'au moins 10 % à la meilleure des deux références. Dans le cas contraire, la meilleure référence est conservée et l'échec est documenté.

Pour que la comparaison ait un sens, la tâche de prévision doit être définie précisément. Le modèle prédit le taux d'asthme de la semaine t d'un département à partir des taux observés jusqu'à la semaine t moins 1 (retards autorégressifs du ticket PULMO-017), des expositions jusqu'à la semaine t, de l'incidence des infections respiratoires et des variables de calendrier. En production, les expositions de la semaine t viennent des mesures de la semaine écoulée ou, pour une vraie prévision, de prévisions de qualité de l'air et de météo ; cette hypothèse est documentée. La cible d'entraînement est log(taux_asthme + 1), et toutes les métriques sont calculées sur l'échelle du taux après transformation inverse, comme pour les modèles de référence.

**Objectif**

Entraîner un XGBoost avec ses hyperparamètres de départ, l'évaluer sur le jeu de test et appliquer la règle d'amélioration d'au moins 10 % par rapport aux références.

**Tâches**

- Écrire le script Python src/models/train_xgboost.py qui entraîne un xgboost.XGBRegressor sur le jeu d'entraînement, avec la cible log(taux_asthme + 1).
- Utiliser comme variables les retards autorégressifs taux_asthme_lag1 à taux_asthme_lag4, les retards d'exposition, les retards de l'incidence des infections respiratoires et du pollen, les moyennes mobiles, les variables cycliques, vacances, ferie, periode_covid et le département codé en variables indicatrices, la liste étant enregistrée dans les métadonnées.
- Documenter dans docs/ml_tache_prevision.md la définition de la tâche (cible, horizon d'une semaine, informations disponibles à chaque instant).
- Calculer sur le jeu de test, après la transformation inverse exp(y) moins 1, la MAE, la racine de l'erreur quadratique moyenne, le coefficient de détermination et l'erreur absolue moyenne en pourcentage, puis les enregistrer.
- Comparer la MAE de XGBoost à celles de la prévision naïve et du modèle linéaire généralisé du ticket PULMO-036, calculées sur la même échelle et les mêmes lignes de test, et calculer le pourcentage d'amélioration.
- Appliquer la règle de décision et écrire le résultat SUCCESS ou FAILURE dans le journal logs/xgboost_vs_baselines.md, en documentant les causes possibles en cas d'échec.
- Sauvegarder le modèle et ses métadonnées.
- Écrire les tests pytest correspondants.

**Critères de validation**

- [ ] La commande python src/models/train_xgboost.py se termine avec le code de sortie 0 en moins de 10 minutes.
- [ ] Le modèle est entraîné avec xgboost.XGBRegressor(n_estimators=100, max_depth=6, learning_rate=0.1, random_state=42, objective='reg:squarederror') puis fit(X_train, y_train) avec y_train égal à log(taux_asthme + 1).
- [ ] Les variables d'entrée comprennent les retards autorégressifs taux_asthme_lag1 à taux_asthme_lag4 et ne comprennent ni taux_asthme de la semaine t ni aucune variable calculée à partir de semaines postérieures à t, ce qu'un test vérifie.
- [ ] Le document docs/ml_tache_prevision.md définit la cible, l'horizon d'une semaine et les informations supposées disponibles au moment de la prévision.
- [ ] Les métriques MAE, RMSE, R2 et MAPE sont calculées sur le jeu de test sur l'échelle du taux pour 100 000 passages, après transformation inverse, et enregistrées dans models/xgboost_baseline_metrics.csv.
- [ ] La MAE de XGBoost est comparée à celles de la prévision naïve et du modèle linéaire généralisé du ticket PULMO-036, sur les mêmes lignes de test et la même échelle, et le gain est calculé par la formule improvement_pct égale à la différence entre la plus petite MAE des références et la MAE de XGBoost, divisée par la plus petite MAE des références, multipliée par 100.
- [ ] Si improvement_pct est supérieur ou égal à 10, XGBoost est validé et le journal indique SUCCESS, sinon la meilleure référence est conservée, le journal indique FAILURE et le fichier logs/xgboost_vs_baselines.md documente les causes possibles, comme le surapprentissage, des données insuffisantes ou des variables peu pertinentes.
- [ ] Le fichier models/xgboost_baseline_v1.pkl pèse moins de 50 Mo et le fichier models/xgboost_baseline_metadata.json contient les hyperparamètres, la liste ordonnée des variables, la transformation de la cible, les métriques et la valeur de improvement_pct.
- [ ] Les tests pytest de tests/test_xgboost_baseline.py sont au nombre d'au moins 6 et vérifient l'entraînement, l'absence de la cible et de variables futures dans les entrées, la transformation inverse, le calcul des métriques, la comparaison aux références et la sauvegarde du pkl et des métadonnées.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 10 minutes.
2. Vérifier que le fichier pkl et le fichier de métadonnées JSON existent et que le pkl pèse moins de 50 Mo.
3. Lire la valeur de improvement_pct dans les métadonnées et vérifier qu'elle est cohérente avec le calcul à partir des MAE enregistrées.
4. Rechercher le mot SUCCESS ou FAILURE dans le journal de comparaison et vérifier qu'il correspond à la règle des 10 %.
5. Lancer pytest et constater qu'au moins 6 tests réussissent.

```bash
python src/models/train_xgboost.py
ls -lh models/xgboost_baseline_v1.pkl models/xgboost_baseline_metadata.json
python -c "import json; m = json.load(open('models/xgboost_baseline_metadata.json')); print('Improvement', round(m['improvement_pct'], 1)); assert 'MAE' in m; assert 'taux_asthme' not in m['features']; assert 'taux_asthme_lag1' in m['features']"
grep -E '(SUCCESS|FAILURE)' logs/xgboost_vs_baselines.md
pytest tests/test_xgboost_baseline.py -v
```

**Hors périmètre :** Ce ticket ne couvre pas le réglage des hyperparamètres, traité dans le ticket suivant, ni l'explication des prédictions.

**Révisions :**

- Révision du 10/12/2026 : définition explicite de la tâche (cible, horizon d'une semaine, informations disponibles) ; ajout des retards autorégressifs du taux, sans lesquels le modèle a peu de chances de battre la référence naïve ; cible en log(taux + 1) et métriques calculées sur l'échelle du taux pour rester comparables aux références.

---

### PULMO-038 · Optimisation des hyperparamètres de XGBoost par recherche sur grille

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-037 (Entraînement d'un modèle XGBoost et comparaison aux modèles de référence)

**Contexte**

Les hyperparamètres sont les réglages d'un algorithme, comme le nombre d'arbres ou leur profondeur, qui ne sont pas appris à partir des données. Les valeurs par défaut du ticket précédent ne sont pas forcément les meilleures. Pour les choisir sans tricher, on les teste par validation croisée temporelle, une méthode qui entraîne toujours sur le passé et valide sur le futur. Attention : le jeu de données empile 8 départements. TimeSeriesSplit de scikit-learn découpe selon l'ordre des lignes, et non selon les dates ; appliqué directement, il mettrait une même semaine des deux côtés d'une coupure, voire découperait par département si les lignes sont triées par département. Les découpages doivent donc se faire sur les semaines, toutes les lignes d'une même semaine restant ensemble.

**Objectif**

Rechercher les meilleurs hyperparamètres de XGBoost avec une validation croisée temporelle à 5 découpages définis sur les semaines, contrôler l'absence de fuite et mesurer le gain sur le jeu de test.

**Tâches**

- Écrire le script Python src/models/optimize_xgboost.py qui définit la grille de recherche sur cinq hyperparamètres.
- Construire les découpages en appliquant TimeSeriesSplit(n_splits=5) à la liste triée des semaines distinctes du jeu d'entraînement, puis en convertissant chaque découpage en indices de lignes (toutes les lignes des semaines concernées, pour les 8 départements), et passer cette liste au paramètre cv de la recherche.
- Lancer une recherche exhaustive GridSearchCV, ou aléatoire RandomizedSearchCV avec 50 tirages si le temps de calcul est trop long, avec ces découpages.
- Enregistrer dans un journal les dates minimales et maximales de l'entraînement et de la validation de chaque découpage.
- Vérifier automatiquement l'absence de fuite temporelle pour chaque découpage et entre le jeu d'entraînement et le jeu de test.
- Extraire les meilleurs paramètres, calculer la MAE sur le jeu de test, sur l'échelle du taux comme au ticket PULMO-037, et la comparer à celle du ticket PULMO-037.
- Sauvegarder le modèle optimisé et ses métadonnées, puis écrire les tests pytest.

**Critères de validation**

- [ ] La commande python src/models/optimize_xgboost.py se termine avec le code de sortie 0 en moins de 60 minutes.
- [ ] La recherche utilise sklearn.model_selection.GridSearchCV, ou RandomizedSearchCV avec n_iter égal à 50 si le temps de calcul est trop long, sur la grille n_estimators 50, 100 et 200, max_depth 4, 6 et 8, learning_rate 0,01, 0,05 et 0,1, subsample 0,7, 0,8 et 1,0, colsample_bytree 0,7, 0,8 et 1,0, soit 243 combinaisons ou 50 tirages aléatoires.
- [ ] Les 5 découpages sont construits par TimeSeriesSplit sur les semaines distinctes et non sur les lignes, jamais par un KFold aléatoire, avec le score neg_mean_absolute_error, et le fichier logs/optimize_cv_folds.log documente les dates minimales et maximales de l'entraînement et de la validation de chaque découpage.
- [ ] Pour chaque découpage, le script vérifie que la plus grande semaine d'entraînement est strictement antérieure à la plus petite semaine de validation, qu'aucune semaine n'apparaît dans les deux ensembles et que les 8 départements sont présents dans la validation, et il lève une assertion si une fuite est détectée, puis il vérifie que le jeu de test est entièrement postérieur à l'entraînement.
- [ ] Le meilleur estimateur est extrait avec best_estimator_, les meilleurs paramètres sont enregistrés dans models/xgboost_best_params.json, et le meilleur score best_score_, qui est la MAE de validation croisée sur l'échelle de la cible, est rapporté.
- [ ] La MAE du modèle optimisé sur le jeu de test, sur l'échelle du taux, est comparée à celle du ticket PULMO-037 et le pourcentage d'amélioration est calculé, le journal indiquant SUCCESS si le gain est supérieur ou égal à 5 % et WARNING sinon, le modèle étant conservé dans les deux cas.
- [ ] Le fichier models/xgboost_optimized_v1.pkl pèse moins de 50 Mo et le fichier models/xgboost_optimized_metadata.json contient les meilleurs paramètres, la MAE de validation croisée, la MAE de test et le pourcentage d'amélioration.
- [ ] Les tests pytest de tests/test_optimize_xgboost.py sont au nombre d'au moins 7 et vérifient que la recherche est exécutée, que les découpages sont faits sur les semaines (aucune semaine des deux côtés), que l'absence de fuite est contrôlée, que le fichier des meilleurs paramètres est créé, que l'amélioration sur le test est calculée, que le pkl est sauvegardé et que les métadonnées existent, avec une couverture supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 60 minutes.
2. Ouvrir le journal des découpages et vérifier pour chacun des 5 découpages que les semaines de validation sont toutes postérieures à celles de l'entraînement.
3. Lire le fichier des meilleurs paramètres et vérifier qu'il contient les 5 hyperparamètres de la grille.
4. Vérifier que le fichier pkl existe et pèse moins de 50 Mo.
5. Lancer pytest et constater qu'au moins 7 tests réussissent.

```bash
python src/models/optimize_xgboost.py
cat logs/optimize_cv_folds.log
ls -lh models/xgboost_optimized_v1.pkl models/xgboost_best_params.json
python -c "import json; p = json.load(open('models/xgboost_best_params.json')); print(p); assert 'n_estimators' in p"
pytest tests/test_optimize_xgboost.py -v
```

**Hors périmètre :** Ce ticket ne couvre pas la sélection de variables ni l'ajout de nouvelles variables, et il ne modifie pas le jeu de test défini dans le ticket de découpage.

**Révisions :**

- Révision du 10/12/2026 : TimeSeriesSplit appliqué aux lignes de 8 départements empilés aurait mélangé les semaines entre entraînement et validation ; les découpages sont désormais construits sur les semaines distinctes. MAE de test exprimée sur l'échelle du taux.

---

### PULMO-039 · Validation finale du modèle XGBoost et analyse des résidus

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-038 (Optimisation des hyperparamètres de XGBoost par recherche sur grille)

**Contexte**

Un bon score global ne suffit pas pour faire confiance à un modèle. Il faut vérifier qu'il ne sur-apprend pas, c'est-à-dire qu'il ne mémorise pas le jeu d'entraînement au détriment de la généralisation, et que ses erreurs, appelées résidus, n'ont pas de structure cachée. Ce ticket évalue le modèle XGBoost optimisé du ticket PULMO-038 sur le jeu de test et produit les graphiques de diagnostic qui servent à décider si le modèle est publiable. Les résultats de performance sont rapportés et interprétés ; ils ne servent pas de conditions de réussite aux tests unitaires, qui vérifient seulement que les calculs sont justes.

**Objectif**

Évaluer définitivement le modèle XGBoost optimisé sur le jeu de test, contrôler le sur-apprentissage et diagnostiquer les résidus par des graphiques et des tests statistiques.

**Tâches**

- Écrire le script Python src/models/evaluate_xgboost.py qui charge le modèle optimisé et les jeux d'entraînement et de test.
- Calculer sur le jeu de test, sur l'échelle du taux après transformation inverse, la racine de l'erreur quadratique moyenne, l'erreur absolue moyenne, le coefficient de détermination et l'erreur absolue moyenne en pourcentage, puis les enregistrer.
- Calculer la racine de l'erreur quadratique moyenne sur le jeu d'entraînement et sur les plis de validation du ticket PULMO-038, et le rapport entre celle du test et celle de la validation croisée. Le rapport test sur entraînement est aussi rapporté, en sachant qu'il est naturellement élevé pour des arbres de décision profonds.
- Tracer le graphique des valeurs observées contre les valeurs prédites, avec la ligne d'identité.
- Tracer l'histogramme des résidus, le graphique quantile contre quantile de normalité, le nuage des résidus contre les prédictions, qui sert à détecter une hétéroscédasticité, c'est-à-dire une variance des erreurs qui change avec le niveau de la prédiction, et l'autocorrélation des résidus par département.
- Rédiger le rapport docs/xgboost_evaluation.md et écrire les tests pytest.

**Critères de validation**

- [ ] La commande python src/models/evaluate_xgboost.py se termine avec le code de sortie 0 en moins de 5 minutes.
- [ ] Les métriques RMSE, MAE, R2 et MAPE sont calculées sur le jeu de test, sur l'échelle du taux, et enregistrées dans models/xgboost_final_metrics.csv, qui compte 2 lignes, l'en-tête et le modèle.
- [ ] La racine de l'erreur quadratique moyenne est calculée sur l'entraînement, en validation croisée et sur le test, et les rapports test sur validation croisée et test sur entraînement sont enregistrés. Le journal indique SUCCESS si le rapport test sur validation croisée est inférieur à 1,2, et WARNING, documenté dans le rapport, dans le cas contraire.
- [ ] Le graphique des valeurs observées contre prédites sur le jeu de test comporte la ligne d'identité y égale x et le coefficient de détermination affiché, et il est enregistré dans docs/figures/xgboost_obs_vs_pred.png.
- [ ] Quatre graphiques de résidus sont enregistrés dans docs/figures/xgboost_residuals_*.png, à savoir l'histogramme, le graphique quantile contre quantile obtenu avec scipy.stats.probplot, le nuage des résidus contre les prédictions et l'autocorrélation des résidus.
- [ ] Le rapport docs/xgboost_evaluation.md présente les métriques finales dans un tableau, interprète la MAE et la RMSE dans l'unité du taux pour 100 000 passages, rapporte la validation du sur-apprentissage, la valeur p du test de normalité de Shapiro et la valeur p du test d'hétéroscédasticité de Breusch-Pagan.
- [ ] Les tests pytest de tests/test_evaluate_xgboost.py sont au nombre d'au moins 5 et vérifient, sur de petites données fixées, le calcul correct des métriques et des rapports de RMSE, la création des graphiques, la création du rapport et l'enregistrement du fichier CSV. Aucun test n'impose de seuil sur la performance du modèle réel.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 5 minutes.
2. Compter les lignes du fichier des métriques finales et constater qu'il y en a 2.
3. Compter les fichiers de graphiques et constater qu'il y en a au moins 5.
4. Ouvrir le rapport et vérifier que les métriques, les rapports de RMSE et les deux valeurs p apparaissent.
5. Lancer pytest et constater qu'au moins 5 tests réussissent.

```bash
python src/models/evaluate_xgboost.py
wc -l models/xgboost_final_metrics.csv
ls docs/figures/xgboost_obs_vs_pred.png docs/figures/xgboost_residuals_*.png | wc -l
grep -E 'Shapiro|Breusch' docs/xgboost_evaluation.md
pytest tests/test_evaluate_xgboost.py -v
```

**Hors périmètre :** Ce ticket ne réentraîne pas le modèle et ne couvre pas l'explication des prédictions par SHAP, traitée dans l'ensemble de tickets suivant.

**Révisions :**

- Révision du 10/12/2026 : le test unitaire qui exigeait un rapport des RMSE inférieur à 2 dépendait du modèle réel et aurait échoué (un XGBoost profond a une erreur d'entraînement très faible) ; le contrôle du sur-apprentissage compare désormais le test à la validation croisée ; ajout de l'autocorrélation des résidus.

---

### PULMO-040 · Export du modèle XGBoost avec ses métadonnées

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-039 (Validation finale du modèle XGBoost et analyse des résidus)

**Contexte**

Le modèle final doit pouvoir être utilisé par l'interface de programmation et par le tableau de bord sans refaire l'entraînement. Il faut donc le sauvegarder dans un fichier pickle, format de sérialisation standard de Python, accompagné d'un fichier de métadonnées qui décrit sa version, ses performances et les variables qu'il attend. Un guide d'utilisation permet ensuite à toute personne de charger le modèle et de convertir ses prédictions en taux.

**Objectif**

Exporter le modèle XGBoost final du ticket PULMO-039 avec ses métadonnées, vérifier qu'il se recharge rapidement et documenter son utilisation.

**Tâches**

- Écrire le script Python src/models/export_model.py qui charge le modèle final validé.
- Sérialiser le modèle avec pickle dans le fichier models/xgboost_v1.pkl.
- Générer le fichier de métadonnées models/xgboost_v1_metadata.json avec la version, la date, le type de modèle, les hyperparamètres, les métriques, la liste des variables, la transformation de la cible et le prétraitement.
- Mesurer le temps de chargement du fichier pickle et vérifier que le modèle rechargé produit une prédiction sur une ligne du jeu de test.
- Rédiger le guide docs/model_usage.md avec un exemple de code complet.
- Écrire les tests pytest correspondants.

**Critères de validation**

- [ ] La commande python src/models/export_model.py se termine avec le code de sortie 0.
- [ ] Le fichier models/xgboost_v1.pkl est produit avec pickle.dump et pèse moins de 50 Mo.
- [ ] Le fichier models/xgboost_v1_metadata.json contient la version v1, la date au format AAAA-MM-JJ, le type de modèle XGBRegressor, les hyperparamètres, les métriques MAE, RMSE et R2 sur l'entraînement et sur le test, la liste d'au moins 50 variables, la cible log(taux + 1) et le prétraitement, par exemple StandardScaler s'il est appliqué.
- [ ] Le script vérifie que pickle.load(open('models/xgboost_v1.pkl', 'rb')) s'exécute en moins de 2 secondes, mesurées avec time.time() une fois la bibliothèque xgboost importée et initialisée (création d'un premier xgboost.Booster), et que le modèle chargé produit une prédiction sur une ligne du jeu de test. Le temps d'import et d'initialisation de xgboost, payé une seule fois au démarrage de l'interface de programmation ou du tableau de bord, est mesuré et rapporté à part.
- [ ] Le guide docs/model_usage.md compte au moins 40 lignes et contient un exemple de code Python qui charge le modèle, prépare les variables de retards et de saisonnalité, prédit, applique la transformation inverse du logarithme pour retrouver le taux, et explique l'interprétation des résultats.
- [ ] Les tests pytest de tests/test_export_model.py sont au nombre d'au moins 5 et vérifient la sauvegarde du pickle, la validité du schéma du fichier JSON, un chargement en moins de 2 secondes, le bon fonctionnement de la prédiction et la création du guide.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur.
2. Vérifier avec du que le fichier pickle pèse moins de 50 Mo.
3. Charger le pickle avec la commande Python fournie, qui importe et initialise xgboost avant de démarrer le chronomètre, et vérifier que le temps de chargement affiché est inférieur à 2 secondes.
4. Ouvrir le fichier JSON et vérifier qu'il contient tous les champs listés et au moins 50 noms de variables.
5. Compter les lignes du guide et constater qu'il y en a au moins 40.
6. Lancer pytest et constater qu'au moins 5 tests réussissent.

```bash
python src/models/export_model.py
du -h models/xgboost_v1.pkl
python -c "import pickle, time; t = time.time(); import xgboost; xgboost.Booster(); print('Import et initialisation de xgboost en', round(time.time() - t, 2), 's'); t0 = time.time(); m = pickle.load(open('models/xgboost_v1.pkl', 'rb')); elapsed = time.time() - t0; print('Charge en', round(elapsed, 2), 's'); assert elapsed < 2"
wc -l docs/model_usage.md
pytest tests/test_export_model.py -v
```

**Hors périmètre :** Ce ticket ne couvre pas la mise à disposition du modèle par l'interface de programmation, ni le suivi de ses versions successives.

**Révisions :**

- Révision du 12/12/2026 (mesure réelle) : dans un nouveau processus, pickle.load déclenche l'import de xgboost, qui importe lui-même scikit-learn (2,1 s sous Windows, dont 1,4 s pour scikit-learn), alors que la lecture du modèle de 169 Ko prend moins de 0,02 s. Ce coût de démarrage de la bibliothèque, payé une seule fois par l'interface de programmation et le tableau de bord, ne dépend pas du modèle ni de son format (le format natif de xgboost l'aurait aussi) : la mesure des 2 secondes porte désormais sur le chargement du modèle, xgboost étant importé avant le chronomètre, et l'import est rapporté à part. Une seconde mesure a montré que la création du premier modèle xgboost d'un processus coûte en plus 2,4 s (initialisation de la bibliothèque), puis 0,004 s pour la lecture du modèle : la commande de vérification crée donc un xgboost.Booster vide avant le chronomètre.

---

## Epic 11-SHAP

### PULMO-041 · Calcul des valeurs SHAP avec TreeExplainer

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-040 (Export du modèle XGBoost avec ses métadonnées)

**Contexte**

Un modèle XGBoost prédit bien mais ne dit pas pourquoi. SHAP, abréviation de SHapley Additive exPlanations, attribue à chaque variable sa contribution à chaque prédiction, en s'appuyant sur la théorie des jeux. L'outil TreeExplainer est la version optimisée pour les modèles à arbres, et son calcul est rapide. Ces explications sont nécessaires pour les visualisations, pour l'interface de programmation d'explication et pour la confiance des utilisateurs.

**Objectif**

Calculer les valeurs SHAP du modèle XGBoost du ticket PULMO-040 sur le jeu de test et sauvegarder l'explicateur, les valeurs et les noms de variables.

**Tâches**

- Écrire le script Python src/models/compute_shap.py qui charge le modèle XGBoost exporté et le jeu de test.
- Créer un explicateur avec shap.TreeExplainer et récupérer sa valeur de base, qui est la prédiction moyenne avant toute contribution.
- Calculer les valeurs SHAP sur le jeu de test, ou sur un échantillon de 500 lignes si le calcul complet dépasse 10 minutes.
- Sauvegarder l'explicateur au format pickle.
- Sauvegarder les valeurs SHAP au format numpy, les noms de variables et la valeur de base au format JSON.
- Écrire les tests pytest correspondants.

**Critères de validation**

- [ ] La commande python src/models/compute_shap.py se termine avec le code de sortie 0 en moins de 15 minutes.
- [ ] L'explicateur est créé avec shap.TreeExplainer(model), version optimisée pour XGBoost, et sa valeur de base explainer.expected_value est calculée.
- [ ] Les valeurs SHAP sont calculées avec explainer.shap_values(X_test), ou sur un échantillon de 500 lignes du jeu de test si le calcul complet dépasse 10 minutes, et leur forme est égale au nombre d'échantillons par le nombre de variables.
- [ ] Le fichier models/shap_explainer_v1.pkl, qui contient l'explicateur sérialisé, pèse moins de 100 Mo.
- [ ] Le fichier models/shap_values_test.npy, enregistré avec numpy.save, pèse moins de 50 Mo.
- [ ] Les fichiers models/shap_feature_names.json, qui liste les variables dans leur ordre, et models/shap_expected_value.json, qui contient la valeur de base, sont créés.
- [ ] Les tests pytest de tests/test_compute_shap.py sont au nombre d'au moins 5 et vérifient la création de l'explicateur, la forme des valeurs SHAP, la sauvegarde du pickle, celle du fichier numpy et celle de la liste des noms de variables.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 15 minutes.
2. Vérifier avec du que le pickle de l'explicateur pèse moins de 100 Mo.
3. Charger le fichier numpy et vérifier que le tableau a deux dimensions et que sa deuxième dimension égale le nombre de noms de variables.
4. Ouvrir le fichier de la valeur de base et vérifier qu'il contient un nombre.
5. Lancer pytest et constater qu'au moins 5 tests réussissent.

```bash
python src/models/compute_shap.py
du -h models/shap_explainer_v1.pkl
python -c "import numpy as np; sv = np.load('models/shap_values_test.npy'); print('Forme des valeurs SHAP', sv.shape); assert sv.ndim == 2"
pytest tests/test_compute_shap.py -v
```

**Hors périmètre :** Ce ticket ne produit aucune visualisation et ne couvre pas l'interface de programmation d'explication, qui sont traitées dans des tickets distincts.

---

### PULMO-042 · Visualisations SHAP, résumé global, cascades individuelles et dépendances

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-041 (Calcul des valeurs SHAP avec TreeExplainer)

**Contexte**

Les valeurs SHAP calculées au ticket précédent sont des tableaux de nombres difficiles à lire. Les visualisations les rendent compréhensibles. Le graphique de résumé montre l'importance globale des variables, les graphiques en cascade, appelés waterfall, décomposent une prédiction individuelle, et les graphiques de dépendance montrent comment une variable, comme un polluant, influence la prédiction et comment elle interagit avec une autre, comme la température.

**Objectif**

Générer au moins 12 graphiques SHAP en haute résolution et rédiger un guide qui explique comment les lire.

**Tâches**

- Écrire le script Python src/models/visualize_shap.py qui charge les valeurs SHAP, le jeu de test et les noms de variables.
- Tracer le graphique de résumé en nuage de points des 20 variables les plus importantes.
- Tracer 5 graphiques en cascade pour des exemples de départements et de semaines variés.
- Tracer 6 graphiques de dépendance pour les polluants PM2.5, NO2 et O3 aux retards 0 et 1, colorés par la température.
- Enregistrer tous les graphiques au format PNG avec une résolution de 300 points par pouce.
- Rédiger le guide docs/shap_interpretation.md et écrire les tests pytest.

**Critères de validation**

- [ ] La commande python src/models/visualize_shap.py se termine avec le code de sortie 0 en moins de 5 minutes.
- [ ] Le graphique de résumé est produit avec shap.summary_plot(shap_values, X_test, plot_type='dot', max_display=20), il affiche les 20 variables les plus importantes, la couleur représente la valeur de la variable avec le rouge pour une valeur élevée et le bleu pour une valeur faible, et il est enregistré dans docs/figures/shap_summary.png avec dpi égal à 300.
- [ ] Cinq graphiques en cascade sont produits avec shap.waterfall_plot appliqué à un objet shap.Explanation construit avec les valeurs SHAP, la valeur de base, les données et les noms de variables, pour les indices 0, 100, 200, 300 et 400 ou pour une sélection de départements et de semaines variés, et enregistrés dans docs/figures/shap_waterfall_{i}.png.
- [ ] Six graphiques de dépendance sont produits avec shap.dependence_plot et interaction_index égal à 'temperature_lag0' pour pm25_lag0, no2_lag0, o3_lag0, pm25_lag1, no2_lag1 et o3_lag1, et enregistrés dans docs/figures/shap_dependence_*.png.
- [ ] Le total est d'au moins 12 fichiers PNG, soit 1 résumé, 5 cascades et 6 dépendances, tous en haute résolution avec dpi égal à 300.
- [ ] Le guide docs/shap_interpretation.md compte au moins 50 lignes et explique ce qu'est une valeur SHAP, c'est-à-dire la contribution locale d'une variable à une prédiction, comment lire le graphique de résumé, comment lire une cascade pour une prédiction individuelle et comment lire les dépendances et les interactions non linéaires entre la température et la pollution.
- [ ] Les tests pytest de tests/test_visualize_shap.py sont au nombre d'au moins 4 et vérifient la création du graphique de résumé, des cascades, des dépendances et du guide.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 5 minutes.
2. Compter les fichiers docs/figures/shap_*.png et constater qu'il y en a au moins 12.
3. Vérifier avec la commande file que le graphique de résumé est bien une image PNG.
4. Ouvrir le graphique de résumé et vérifier que 20 variables sont listées avec une échelle de couleur.
5. Compter les lignes du guide et constater qu'il y en a au moins 50.
6. Lancer pytest et constater qu'au moins 4 tests réussissent.

```bash
python src/models/visualize_shap.py
ls docs/figures/shap_*.png | wc -l
file docs/figures/shap_summary.png
wc -l docs/shap_interpretation.md
pytest tests/test_visualize_shap.py -v
```

**Hors périmètre :** Ce ticket ne calcule pas les valeurs SHAP, qui viennent du ticket précédent, et ne couvre pas leur exposition par l'interface de programmation.

---

## Epic 12-Incert

### PULMO-043 · Régression par quantiles avec XGBoost pour les quantiles 5, 50 et 95

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-038 (Optimisation des hyperparamètres de XGBoost par recherche sur grille)

**Contexte**

Une prévision utile doit indiquer son incertitude. La régression par quantiles apprend à prédire non pas la moyenne mais un quantile, c'est-à-dire un niveau en dessous duquel se situe une part donnée des observations. En entraînant trois modèles pour les quantiles 5 %, 50 % et 95 %, on obtient une valeur centrale et un intervalle de prédiction à 90 %. Le travail consiste à vérifier si cet intervalle contient bien la part attendue des observations du jeu de test.

**Objectif**

Entraîner trois modèles XGBoost de régression par quantiles, produire leurs prédictions sur le jeu de test et mesurer la couverture empirique de l'intervalle entre les quantiles 5 et 95.

**Tâches**

- Écrire le script Python src/models/train_xgboost_quantiles.py qui charge les jeux d'entraînement et de test.
- Entraîner trois modèles XGBRegressor avec l'objectif reg:quantileerror et les valeurs de quantile 0,05, 0,50 et 0,95, en réutilisant les meilleurs hyperparamètres du ticket PULMO-038.
- Calculer les trois séries de prédictions sur le jeu de test.
- Calculer la couverture empirique, c'est-à-dire la proportion d'observations du jeu de test comprises entre les prédictions des quantiles 5 et 95.
- Sauvegarder les trois modèles, le tableau des métriques et le journal de couverture.
- Écrire les tests pytest correspondants.

**Critères de validation**

- [ ] La commande python src/models/train_xgboost_quantiles.py se termine avec le code de sortie 0 en moins de 15 minutes pour les 3 modèles.
- [ ] Trois modèles sont entraînés avec XGBRegressor(objective='reg:quantileerror', quantile_alpha=0.05), puis 0.50, puis 0.95, avec les meilleurs hyperparamètres du ticket PULMO-038 et fit(X_train, y_train) pour chacun.
- [ ] Les prédictions y_pred_q05, y_pred_q50 et y_pred_q95 sont calculées sur le jeu de test.
- [ ] La couverture empirique est calculée par la formule (y_test >= y_pred_q05) et (y_test <= y_pred_q95), puis moyennée, avec un objectif de 88 à 92 % et une tolérance de 85 à 95 %.
- [ ] Les fichiers models/xgboost_q05_v1.pkl, models/xgboost_q50_v1.pkl et models/xgboost_q95_v1.pkl sont sauvegardés et pèsent chacun moins de 50 Mo.
- [ ] Le fichier models/xgboost_quantiles_metrics.csv compte 3 lignes avec les colonnes quantile, MAE_test et coverage_pct, où coverage_pct est la proportion d'observations du jeu de test inférieures ou égales à la prédiction de ce quantile, et le fichier logs/xgboost_quantiles_coverage.log rapporte la couverture de l'intervalle entre les quantiles 5 et 95, avec SUCCESS si elle est comprise entre 88 et 92 % et WARNING sinon.
- [ ] Les tests pytest de tests/test_xgboost_quantiles.py sont au nombre d'au moins 6 et vérifient l'entraînement des 3 modèles, que les moyennes des prédictions sont ordonnées du quantile 5 au quantile 95, le calcul de la couverture, la sauvegarde des 3 pickles, la création du fichier de métriques et l'idempotence.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 15 minutes.
2. Compter les fichiers pkl de quantiles et constater qu'il y en a 3.
3. Afficher le fichier de métriques et vérifier qu'il compte 3 lignes sans valeur manquante.
4. Lire le journal de couverture et vérifier que la valeur rapportée est cohérente avec la formule et que le message SUCCESS ou WARNING correspond à la fourchette de 88 à 92 %.
5. Lancer pytest et constater qu'au moins 6 tests réussissent.

```bash
python src/models/train_xgboost_quantiles.py
ls models/xgboost_q05_v1.pkl models/xgboost_q50_v1.pkl models/xgboost_q95_v1.pkl | wc -l
python -c 'import pandas as pd; m = pd.read_csv("models/xgboost_quantiles_metrics.csv"); print(m); assert m.shape[0] == 3'
cat logs/xgboost_quantiles_coverage.log
pytest tests/test_xgboost_quantiles.py -v
```

**Hors périmètre :** Ce ticket ne couvre pas la prédiction conforme, traitée dans le ticket suivant, ni le réajustement des intervalles après coup.

---

### PULMO-044 · Prédiction conforme avec MAPIE et comparaison à la régression par quantiles

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-043 (Régression par quantiles avec XGBoost pour les quantiles 5, 50 et 95)

**Contexte**

La prédiction conforme est une méthode qui construit des intervalles de prédiction dont la couverture est garantie sous une hypothèse d'échangeabilité des observations, en mesurant les erreurs du modèle sur un jeu de calibration qu'il n'a pas vu. Le package MAPIE l'implémente pour les modèles de régression. Deux points demandent de l'attention. D'une part, une série temporelle n'est pas échangeable : il faut un jeu de calibration placé dans le temps entre l'entraînement et le test, et la couverture obtenue sur le futur n'est qu'approximative, d'où l'intérêt de la mesurer. D'autre part, calibrer sur les résidus du jeu d'entraînement donnerait des intervalles trop étroits, car le modèle a déjà vu ces données. Enfin, la version 1.0 de MAPIE a remplacé la classe MapieRegressor par de nouvelles classes, dont SplitConformalRegressor. La prédiction conforme est une alternative à la régression par quantiles du ticket précédent, et la comparaison des deux méthodes permet de choisir la plus fiable et la plus étroite pour l'application.

**Objectif**

Construire des intervalles de prédiction à 90 % par prédiction conforme avec un jeu de calibration temporel, et comparer leur couverture et leur largeur à ceux de la régression par quantiles.

**Tâches**

- Écrire le script Python src/models/conformal_prediction.py qui charge les jeux de données et les meilleurs hyperparamètres du ticket PULMO-038.
- Réentraîner un XGBoost avec ces hyperparamètres sur les semaines 2021-W05 à 2023-W52, et réserver les semaines 2024-W01 à 2024-W52 comme jeu de calibration, le jeu de test restant celui du ticket PULMO-035.
- Utiliser l'API de la version de MAPIE épinglée dans requirements.txt : avec MAPIE 1.0 ou supérieure, SplitConformalRegressor(estimator=modele, confidence_level=0.9, prefit=True), puis conformalize(X_calib, y_calib) et predict_interval(X_test). Avec une version antérieure, l'équivalent MapieRegressor(cv='prefit') ajusté sur le jeu de calibration. La version utilisée est documentée.
- Calculer les intervalles sur l'échelle de la cible log(taux_asthme + 1), puis les ramener à l'échelle du taux par transformation inverse, ce qui conserve la couverture.
- Calculer la couverture empirique et la largeur moyenne des intervalles sur le jeu de test, globalement et par trimestre pour voir si la couverture se dégrade avec le temps.
- Comparer ces valeurs à celles de la régression par quantiles dans un tableau CSV.
- Sauvegarder le modèle conforme et les prédictions, puis écrire les tests pytest.

**Critères de validation**

- [ ] La commande python src/models/conformal_prediction.py se termine avec le code de sortie 0 en moins de 10 minutes.
- [ ] Le modèle de base est entraîné uniquement sur 2021-W05 à 2023-W52, la calibration utilise uniquement 2024-W01 à 2024-W52, et un test vérifie qu'aucune semaine de calibration ou de test n'a servi à l'entraînement du modèle de base.
- [ ] La prédiction conforme est réalisée avec SplitConformalRegressor de MAPIE 1.0 ou supérieure, ou avec son équivalent cv='prefit' d'une version antérieure, au niveau de confiance de 90 %, et la version de MAPIE est enregistrée dans les métadonnées.
- [ ] La couverture empirique sur le jeu de test est calculée comme la moyenne de (y_test supérieur ou égal à la borne basse) et (y_test inférieur ou égal à la borne haute), avec un objectif de 88 à 92 %, la valeur observée étant rapportée telle quelle, ainsi que la couverture par trimestre.
- [ ] Le fichier models/uncertainty_comparison.csv compte 2 lignes de données, quantile_regression et conformal_prediction, avec les colonnes method, coverage_pct et interval_width_mean, la largeur étant exprimée en taux pour 100 000 passages, et la largeur moyenne des intervalles des deux méthodes est comparée.
- [ ] Le fichier models/mapie_regressor_v1.pkl pèse moins de 100 Mo et le fichier models/mapie_predictions_test.csv contient les colonnes semaine, departement, y_test, y_pred, lower et upper.
- [ ] Les tests pytest de tests/test_conformal_prediction.py sont au nombre d'au moins 5 et vérifient la séparation temporelle entraînement, calibration et test, le calcul de la couverture sur un petit exemple fixé, l'ordre lower inférieur ou égal à y_pred inférieur ou égal à upper, le fichier de comparaison et la sauvegarde du pickle. Aucun test n'impose de seuil sur la couverture obtenue avec les données réelles.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 10 minutes.
2. Vérifier que le pickle et le fichier de comparaison existent et que le pickle pèse moins de 100 Mo.
3. Afficher le tableau de comparaison et vérifier qu'il compte les deux méthodes avec leur couverture et leur largeur moyenne.
4. Ouvrir le fichier des prédictions et vérifier que pour chaque ligne la borne inférieure est inférieure à la borne supérieure.
5. Lancer pytest et constater qu'au moins 5 tests réussissent.

```bash
python src/models/conformal_prediction.py
ls -lh models/mapie_regressor_v1.pkl models/uncertainty_comparison.csv
python -c 'import pandas as pd; c = pd.read_csv("models/uncertainty_comparison.csv"); print(c); assert c.shape[0] == 2'
python -c 'import pandas as pd; p = pd.read_csv("models/mapie_predictions_test.csv"); assert (p.lower <= p.upper).all()'
pytest tests/test_conformal_prediction.py -v
```

**Hors périmètre :** Ce ticket ne couvre pas le recalibrage périodique des intervalles en production, ni les méthodes conformes adaptatives pour séries temporelles, qui pourront être étudiées après le produit minimal viable, ni leur affichage dans le tableau de bord.

**Révisions :**

- Révision du 10/12/2026 : la méthode « plus » avec TimeSeriesSplit, ou cv='prefit' calibré sur les données d'entraînement, ne garantit pas la couverture ; un jeu de calibration temporel (2024) est désormais réservé ; MapieRegressor a été remplacé dans MAPIE 1.0, l'API dépend donc de la version épinglée ; le test sur la couverture réelle est retiré des tests unitaires.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

### PULMO-045 · Évaluation de la qualité des intervalles de prédiction, couverture et largeur

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-044 (Prédiction conforme avec MAPIE et comparaison à la régression par quantiles)

**Contexte**

Deux méthodes d'intervalles de prédiction existent désormais, la régression par quantiles et la prédiction conforme. Un bon intervalle doit à la fois contenir la part annoncée des observations, ce qu'on appelle la couverture, et rester le plus étroit possible. Un intervalle plus large est moins précis mais peut être mieux calibré, c'est-à-dire plus fidèle à sa promesse de couverture. Ce ticket mesure ces deux qualités, y compris département par département, puis tranche en faveur d'une méthode pour le produit minimal viable.

**Objectif**

Évaluer la couverture globale et par département ainsi que la largeur des intervalles des deux méthodes, tracer un graphique de calibration et justifier le choix de la méthode finale.

**Tâches**

- Écrire le script Python src/models/evaluate_uncertainty.py qui charge les prédictions des deux méthodes sur le jeu de test.
- Calculer la couverture globale de chaque méthode sur l'ensemble du jeu de test.
- Calculer la couverture de chaque méthode pour chacun des 8 départements et repérer les départements mal couverts.
- Calculer la largeur moyenne des intervalles et leur largeur relative.
- Découper les prédictions du jeu de test en 10 déciles, calculer la couverture dans chacun et tracer le graphique de calibration.
- Appliquer la règle de choix de la méthode, journaliser la décision, rédiger le rapport docs/uncertainty_evaluation.md et écrire les tests pytest.

**Critères de validation**

- [ ] La commande python src/models/evaluate_uncertainty.py se termine avec le code de sortie 0 en moins de 5 minutes.
- [ ] La couverture globale de la régression par quantiles et de la prédiction conforme est calculée sur le jeu de test entier et enregistrée dans models/uncertainty_coverage.csv.
- [ ] La couverture est calculée séparément pour chacun des 8 départements et pour chaque méthode, les départements en sous-couverture, c'est-à-dire en dessous de 85 %, ou en sur-couverture, c'est-à-dire au dessus de 95 %, sont identifiés, et le tableau est enregistré dans models/uncertainty_coverage_by_dept.csv, qui compte 9 lignes, l'en-tête et les 8 départements.
- [ ] La largeur moyenne des intervalles, égale à la moyenne de la différence entre borne supérieure et borne inférieure, et la largeur relative, égale à la moyenne de cette différence divisée par la valeur observée, sont calculées pour chaque méthode et comparées.
- [ ] Les prédictions du jeu de test sont découpées en 10 déciles, la couverture est calculée par décile, avec une valeur attendue proche de 90 % si l'intervalle est bien calibré, et le graphique est enregistré dans docs/figures/uncertainty_calibration.png avec la ligne de référence à 0,90.
- [ ] La méthode du produit minimal viable est choisie par la règle suivante, si l'écart de couverture est inférieur à 2 points et l'écart de largeur inférieur à 10 % alors la régression par quantiles, plus simple, est retenue, sinon la méthode qui a la meilleure couverture est retenue, et la décision est documentée dans logs/uncertainty_method_choice.log.
- [ ] Le rapport docs/uncertainty_evaluation.md compte au moins 60 lignes, présente les métriques dans des tableaux, interprète la calibration, énonce la recommandation finale entre quantiles et conforme, et décrit les limites, notamment la couverture conditionnelle pour les prédictions futures.
- [ ] Les tests pytest de tests/test_evaluate_uncertainty.py sont au nombre d'au moins 5 et vérifient le calcul de la couverture, le calcul par département, celui de la largeur, la création du graphique de calibration et celle du rapport, avec une couverture de code supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 5 minutes.
2. Compter les lignes du fichier de couverture par département et constater qu'il y en a 9.
3. Ouvrir le graphique de calibration et vérifier que les 10 déciles et la ligne de référence à 0,90 sont visibles.
4. Rechercher dans le journal de décision la mention de la méthode retenue.
5. Compter les lignes du rapport et constater qu'il y en a au moins 60.
6. Lancer pytest et constater qu'au moins 5 tests réussissent.

```bash
python src/models/evaluate_uncertainty.py
wc -l models/uncertainty_coverage_by_dept.csv
ls docs/figures/uncertainty_calibration.png
wc -l docs/uncertainty_evaluation.md
grep -E '(quantile|conformal).*retenu' logs/uncertainty_method_choice.log
pytest tests/test_evaluate_uncertainty.py -v
```

**Hors périmètre :** Ce ticket ne réentraîne aucun modèle et ne couvre pas la validation spatiale par département exclu, traitée dans le ticket suivant.

---

## Epic 13-Valid

### PULMO-046 · Validation croisée spatiale en excluant un département à la fois

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-038 (Optimisation des hyperparamètres de XGBoost par recherche sur grille), PULMO-039 (Validation finale du modèle XGBoost et analyse des résidus)

**Contexte**

La validation temporelle teste le modèle sur le futur des mêmes départements. Elle ne dit rien de sa capacité à fonctionner dans un département qu'il n'a jamais vu. La validation croisée spatiale, appelée leave-one-department-out, ou LODO, comble ce manque, en entraînant le modèle sur sept départements et en le testant sur le huitième, tour à tour pour chacun. Une version purement spatiale serait toutefois trop optimiste : les 8 départements partagent les mêmes semaines, la même incidence régionale des infections respiratoires, les mêmes vacances et une météo voisine, si bien qu'un modèle entraîné sur les autres départements aux mêmes semaines « voit » déjà ces semaines. Le protocole principal combine donc exclusion du département et exclusion de la période de test. L'hypothèse de travail est que l'erreur sera plus élevée que dans la validation temporelle, de l'ordre de 10 à 30 %, mais cette hypothèse doit être mesurée et non supposée.

**Objectif**

Mesurer la capacité du modèle XGBoost optimisé à généraliser à un département non vu et à une période future, avec 8 découpages, et comparer ces résultats à la validation temporelle.

**Tâches**

- Écrire le script Python src/models/validate_spatial.py qui définit les 8 découpages, un par département exclu parmi 75, 77, 78, 91, 92, 93, 94 et 95.
- Pour chaque découpage, entraîner un XGBoost avec les hyperparamètres du ticket PULMO-038 sur les 7 autres départements et sur la période d'entraînement du ticket PULMO-035 uniquement, puis prédire le département exclu sur la période de test. Les variables indicatrices de département sont retirées pour ce protocole, le département exclu n'ayant pas de modalité apprise.
- En complément, mesurer le protocole LODO purement spatial (toutes les semaines), en le signalant comme optimiste.
- Calculer pour chaque découpage l'erreur absolue moyenne, la racine de l'erreur quadratique moyenne et le coefficient de détermination, sur l'échelle du taux.
- Agréger les métriques par moyenne et écart type sur les 8 découpages.
- Comparer la validation spatio-temporelle à la validation temporelle du ticket PULMO-039, restreinte au même département et à la même période de test pour chaque découpage, dans un tableau.
- Rédiger le rapport docs/validation_spatiale.md et écrire les tests pytest.

**Critères de validation**

- [ ] La commande python src/models/validate_spatial.py se termine avec le code de sortie 0 en moins de 30 minutes pour les 8 découpages.
- [ ] Pour chaque département i parmi 75, 77, 78, 91, 92, 93, 94 et 95, le jeu d'entraînement est l'ensemble des lignes dont le département est différent de i et dont la semaine appartient à la période d'entraînement, le jeu de test est l'ensemble des lignes du département i dont la semaine appartient à la période de test, et un test vérifie qu'aucune semaine de test n'est présente dans l'entraînement.
- [ ] Les métriques MAE, RMSE et R2 sont calculées pour chacun des 8 départements exclus et enregistrées dans models/spatial_cv_metrics_by_fold.csv avec les colonnes fold_dept, protocole, MAE, RMSE, R2 et n_samples, qui compte 16 lignes de données, 8 pour le protocole spatio-temporel et 8 pour le protocole purement spatial.
- [ ] Les moyennes et écarts types de MAE, de RMSE et de R2 sur les 8 découpages sont calculés pour chaque protocole et enregistrés dans models/spatial_cv_metrics_summary.csv.
- [ ] Un tableau comparatif avec les colonnes validation_type, MAE, RMSE et R2 oppose la validation temporelle, la validation spatio-temporelle et la validation purement spatiale, et le rapport en interprète l'écart relatif et l'hétérogénéité spatiale, quelle que soit la valeur observée.
- [ ] Le rapport docs/validation_spatiale.md décrit les deux protocoles et explique pourquoi le protocole purement spatial est optimiste, présente les métriques par département et agrégées, la comparaison temporelle, une interprétation des départements difficiles à prédire, c'est-à-dire ceux dont la MAE est élevée, et des recommandations, comme un recalibrage local avant un déploiement dans un nouveau département.
- [ ] Les tests pytest de tests/test_validate_spatial.py sont au nombre d'au moins 5 et vérifient que les 8 découpages sont exécutés, l'absence de semaine de test dans l'entraînement, le calcul des métriques, la création du fichier de synthèse et celle du rapport.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer le script et vérifier qu'il se termine sans erreur en moins de 30 minutes.
2. Compter les lignes du fichier par découpage et constater qu'il y en a 17, en-tête compris.
3. Afficher le fichier par découpage avec Python et vérifier qu'il compte 8 lignes par protocole et qu'aucune métrique n'est manquante.
4. Ouvrir le rapport et vérifier la présence du tableau comparatif des trois validations.
5. Lancer pytest et constater qu'au moins 5 tests réussissent.

```bash
python src/models/validate_spatial.py
wc -l models/spatial_cv_metrics_by_fold.csv
python -c 'import pandas as pd; m = pd.read_csv("models/spatial_cv_metrics_by_fold.csv"); print(m); assert (m.groupby("protocole").size() == 8).all(); assert m[["MAE","RMSE","R2"]].notna().all().all()'
pytest tests/test_validate_spatial.py -v
```

**Hors périmètre :** Ce ticket ne modifie pas les hyperparamètres du modèle et ne couvre pas l'explication des écarts entre départements, traitée dans le ticket suivant.

**Révisions :**

- Révision du 10/12/2026 : le LODO purement spatial est optimiste, car le modèle voit les mêmes semaines dans les départements voisins (variables régionales partagées) ; le protocole principal exclut désormais aussi la période de test, le LODO spatial étant conservé en complément.

---

### PULMO-047 · Analyse de l'hétérogénéité entre départements des résultats SHAP et DLNM

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M5
- **Dépendances :** PULMO-042 (Visualisations SHAP, résumé global, cascades individuelles et dépendances), PULMO-030 (Méta-analyse des résultats DLNM sur les 8 départements)

**Contexte**

Le projet produit deux familles de résultats, l'importance des variables selon SHAP pour le modèle prédictif, et les coefficients du DLNM (modèle à retards distribués non linéaires) pour l'effet des polluants. Ces résultats peuvent varier d'un département à l'autre. Comprendre pourquoi, en lien avec le degré d'urbanisation, est essentiel pour savoir si un modèle unique est adapté à toute l'Île-de-France. L'hypothèse à examiner est que les départements urbains denses et périurbains diffèrent, sans la présupposer.

**Objectif**

Comparer par département l'importance SHAP et les coefficients du DLNM, identifier les départements atypiques et examiner leur lien avec l'urbanisation.

**Tâches**

- Créer le carnet notebooks/06_heterogeneite.ipynb qui charge les valeurs SHAP du ticket PULMO-041 et les coefficients du ticket PULMO-029.
- Segmenter les valeurs SHAP par département et calculer les 10 variables les plus importantes de chacun, puis les comparer au classement global du ticket PULMO-042.
- Calculer pour chaque polluant les écarts standardisés, appelés scores Z, des coefficients exponentiés cumulés des 8 départements, et tracer les diagrammes en forêt correspondants.
- Identifier les départements atypiques à partir d'un score Z agrégé.
- Calculer la corrélation de rang de Spearman entre l'urbanisation et, d'une part, les coefficients du DLNM, d'autre part, l'importance SHAP des polluants.
- Produire au moins 8 graphiques et rédiger les conclusions dans le carnet.

**Critères de validation**

- [ ] Le carnet notebooks/06_heterogeneite.ipynb est créé et s'exécute entièrement en moins de 10 minutes.
- [ ] Les valeurs SHAP du ticket PULMO-041 sont segmentées par département, les 10 variables les plus importantes sont calculées pour chacun des 8 départements et comparées au top 10 global, avec une carte de chaleur du classement des variables par département.
- [ ] Les coefficients exponentiés cumulés des polluants PM2.5, NO2 et O3 du ticket PULMO-029 sont repris pour les 8 départements, un diagramme en forêt est tracé par polluant en se concentrant sur l'hétérogénéité, et le score Z, égal à la différence entre le coefficient et la moyenne divisée par l'écart type, est calculé.
- [ ] Le score Z agrégé, égal à la moyenne des valeurs absolues des scores Z sur les 3 polluants du DLNM combinée à l'écart de classement SHAP, est calculé, et les départements dont il dépasse 2 sont identifiés et caractérisés, par exemple urbain dense ou périurbain.
- [ ] La corrélation de Spearman, avec sa valeur p, est calculée entre la densité de population issue de data/raw/population_idf.csv du ticket PULMO-014, ainsi qu'un classement d'urbanisation approché par l'ordre 75, 92, 93, 94, 91, 78, 95 puis 77, et d'une part les coefficients du DLNM, d'autre part l'importance SHAP des polluants.
- [ ] Au moins 8 graphiques sont enregistrés dans docs/figures/, dont la carte de chaleur du classement SHAP, les diagrammes en forêt du DLNM par polluant, les nuages de points entre urbanisation et coefficients et les boîtes à moustaches comparant les départements urbains et périurbains.
- [ ] La section de conclusions du carnet, d'au moins 30 lignes en cellules Markdown, examine si les départements urbains denses 75, 92 et 93 diffèrent des départements périurbains 77 et 78, discute les implications pour le déploiement, comme un recalibrage local, et commente la cohérence entre les résultats SHAP et ceux du DLNM.

**Comment vérifier**

1. Exécuter le carnet avec nbconvert et vérifier qu'il se termine sans erreur en moins de 10 minutes.
2. Compter les fichiers de graphiques d'hétérogénéité et constater qu'il y en a au moins 8.
3. Vérifier que la table des 8 départements affiche des scores Z sans valeur manquante.
4. Rechercher les mots urbain et périurbain dans le carnet et constater qu'ils apparaissent au moins 5 fois.
5. Lire la section de conclusions et vérifier qu'elle compte au moins 30 lignes.

```bash
jupyter nbconvert --execute --to notebook --inplace notebooks/06_heterogeneite.ipynb
ls docs/figures/*heterogeneite*.png | wc -l
grep -ci 'urbain' notebooks/06_heterogeneite.ipynb
```

**Hors périmètre :** Ce ticket ne réentraîne aucun modèle et ne produit pas de nouvelle estimation du DLNM. Il se limite à l'analyse des résultats déjà calculés.

---

## Epic 14-API

### PULMO-048 · Structure de l'API FastAPI avec routeurs modulaires

- **Estimation :** M
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-002 (Configuration de l'environnement virtuel Python 3.11)

**Contexte**

Les prédictions, les données et les explications du projet doivent être accessibles à l'application web et à d'autres clients par une interface de programmation, appelée API, c'est-à-dire un ensemble d'adresses web qui renvoient du JSON. FastAPI est le cadre Python retenu, qui génère automatiquement la documentation interactive. Ce ticket pose la structure commune, avec un routeur par fonction, le contrôle d'accès entre domaines, la journalisation et un point de santé, afin que les trois endpoints métier des tickets suivants s'y branchent sans réécriture.

**Objectif**

Créer le squelette de l'API FastAPI, avec ses quatre routeurs, ses middlewares, son point de santé et sa documentation OpenAPI, et le tester.

**Tâches**

- Créer le fichier src/api/main.py qui instancie l'application FastAPI avec son titre, sa version et sa description, puis y inclut les quatre routeurs.
- Créer les quatre routeurs predict, data, explain et health dans src/api/routers, sous forme de squelettes que les tickets suivants complèteront.
- Ajouter le middleware CORS, qui contrôle quels sites web peuvent appeler l'API depuis un navigateur, avec une configuration permissive pour le produit minimal viable.
- Configurer une journalisation structurée et un middleware qui enregistre chaque requête.
- Implémenter le point de santé GET /health, qui sert de test de vie du service.
- Renseigner les métadonnées de la documentation OpenAPI et écrire les tests pytest.

**Critères de validation**

- [ ] Le fichier src/api/main.py crée l'application avec from fastapi import FastAPI puis app = FastAPI(title='PulmoAI API', version='1.0.0', description='Prédiction du risque respiratoire en Île-de-France'), et inclut les routeurs avec app.include_router pour predict_router, data_router, explain_router et health_router.
- [ ] Les fichiers src/api/routers/predict.py, data.py, explain.py et health.py existent, sont des squelettes du produit minimal viable complétés dans les tickets PULMO-049, PULMO-050 et PULMO-051, et chacun définit un APIRouter avec un préfixe de la forme /v1/....
- [ ] Le middleware CORS est ajouté avec from fastapi.middleware.cors import CORSMiddleware puis app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*']), configuration permissive pour le produit minimal viable dont le durcissement est prévu après celui-ci.
- [ ] La journalisation est configurée avec logging.basicConfig(level=logging.INFO, format='%(asctime)s %(name)s %(levelname)s %(message)s'), et un middleware enregistre chaque requête.
- [ ] Le point de santé est défini par @app.get('/health') avec une fonction asynchrone health qui renvoie {'status': 'ok', 'version': '1.0.0'}, et il répond toujours avec le code 200 pour servir de sonde de vie, par exemple pour Kubernetes.
- [ ] La documentation OpenAPI est disponible automatiquement sur /docs avec Swagger UI et sur /redoc avec ReDoc, et les métadonnées de l'API, à savoir titre, version, description et contact, sont renseignées.
- [ ] Les tests pytest de tests/test_api_main.py sont au nombre d'au moins 5 et utilisent from fastapi.testclient import TestClient pour vérifier la création de l'application, l'enregistrement des routeurs, la réponse 200 du point de santé, les en-têtes CORS et la réponse 200 de /docs.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Vérifier que les cinq fichiers de l'API existent avec la commande ls.
2. Importer l'application avec Python et vérifier que son titre est PulmoAI API.
3. Lancer pytest et constater qu'au moins 5 tests réussissent.
4. Si le serveur uvicorn est lancé, appeler le point de santé avec curl et vérifier la réponse 200 avec le statut ok, ou le faire avec le client de test.
5. Ouvrir /docs dans un navigateur et vérifier que les quatre routeurs apparaissent.

```bash
ls src/api/main.py src/api/routers/predict.py src/api/routers/data.py src/api/routers/explain.py src/api/routers/health.py
python -c 'from src.api.main import app; print(app.title)'
pytest tests/test_api_main.py -v
curl http://localhost:8000/health
```

**Hors périmètre :** Ce ticket ne contient aucune logique de prédiction, de lecture de données ou d'explication, ni d'authentification. Ces éléments relèvent des tickets suivants.

**Révisions :**

- Révision du 10/12/2026 (2) : ticket reporté après le produit minimal viable ; l'hébergement gratuit ne permet pas de faire tourner une API séparée, l'application appelle directement la couche de services (#78).

---

### PULMO-049 · Endpoint POST /v1/predict avec intervalle de prédiction

- **Estimation :** M
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-019 (Import des fichiers CSV dans DuckDB), PULMO-040 (Export du modèle XGBoost avec ses métadonnées), PULMO-043 (Régression par quantiles avec XGBoost pour les quantiles 5, 50 et 95), PULMO-048 (Structure de l'API FastAPI avec routeurs modulaires)

**Contexte**

Le cœur du produit est la prévision du taux de passages aux urgences pour asthme dans un département et pour une semaine donnés. Le modèle attend plus de 50 variables : retards d'exposition de 0 à 4 semaines, retards autorégressifs du taux, incidence des infections respiratoires, pollen, moyennes mobiles, variables de calendrier. Elles ne peuvent pas être reconstruites à partir des seules valeurs de la semaine envoyées dans la requête. L'endpoint lit donc dans la base DuckDB l'historique du département jusqu'à la semaine demandée, et la requête peut seulement remplacer les expositions de la semaine demandée pour tester un scénario. Il renvoie une valeur centrale accompagnée d'un intervalle de prédiction à 90 %, et charge les modèles une seule fois au démarrage pour répondre vite.

**Objectif**

Implémenter l'endpoint POST /v1/predict qui renvoie le taux prédit et son intervalle de prédiction à 90 % pour un département et une semaine, à partir de l'historique de la base et d'un éventuel scénario d'exposition validé.

**Tâches**

- Créer dans src/api/schemas.py les schémas Pydantic de la requête et de la réponse, avec leurs règles de validation.
- Charger au démarrage de l'application, avec le gestionnaire lifespan de FastAPI (on_event étant déprécié), le modèle principal, les trois modèles de quantiles et la liste ordonnée des variables lue dans les métadonnées du ticket PULMO-040, puis les conserver dans app.state.
- Écrire dans src/api/utils.py la fonction prepare_features(departement, semaine, overrides, con) qui lit dans DuckDB les 4 semaines précédentes et la semaine demandée du département, remplace éventuellement les expositions de la semaine demandée par celles de la requête, puis calcule exactement les mêmes variables que le ticket PULMO-017, dans l'ordre attendu par le modèle.
- Calculer les prédictions, appliquer la transformation inverse du logarithme et construire la réponse.
- Mesurer et journaliser la durée de chaque requête.
- Écrire les tests pytest correspondants.

**Critères de validation**

- [ ] L'endpoint est défini dans src/api/routers/predict.py par @router.post('/predict', response_model=PredictionResponse) avec une fonction asynchrone predict qui reçoit un objet PredictionRequest.
- [ ] Le fichier src/api/schemas.py définit PredictionRequest avec departement entier limité à 75, 77, 78, 91, 92, 93, 94 et 95, semaine au format AAAA-Www, et des champs optionnels de scénario pm25, no2 et o3 positifs ou nuls, temperature, et humidity entre 0 et 100. Il définit aussi PredictionResponse avec departement, semaine, taux_predit, intervalle_prediction_90 contenant lower et upper, scenario (booléen indiquant si des valeurs de la requête ont remplacé les observations) et timestamp_prediction.
- [ ] Les modèles models/xgboost_v1.pkl et les trois modèles de quantiles du ticket PULMO-043 sont chargés au démarrage avec le gestionnaire lifespan dans app.state, en moins de 2 secondes, et ne sont pas rechargés à chaque requête.
- [ ] La fonction prepare_features lit l'historique du département dans DuckDB et renvoie un tableau d'une ligne dont les colonnes sont exactement celles des métadonnées du modèle, dans le même ordre. Un test vérifie que, pour une semaine du jeu de test et sans scénario, elle produit les mêmes valeurs que la ligne correspondante de data/features/features.csv.
- [ ] Si l'historique nécessaire est absent de la base (semaine trop ancienne, trop récente ou inconnue), l'endpoint renvoie le code 404 avec un message clair.
- [ ] La valeur centrale taux_predit vient du modèle principal models/xgboost_v1.pkl, les bornes viennent des modèles de quantiles 5 et 95 % du ticket PULMO-043 (ou de la méthode retenue au ticket PULMO-045), toutes avec la transformation inverse exp(y_pred) moins 1, les valeurs négatives étant ramenées à 0, et lower est inférieur ou égal à taux_predit, lui-même inférieur ou égal à upper, au besoin en ordonnant les trois valeurs.
- [ ] Un middleware de journalisation mesure le temps de réponse, avec un objectif de 95e centile inférieur à 500 millisecondes, vérifié par pytest-benchmark ou par les journaux.
- [ ] Les tests pytest de tests/test_predict_endpoint.py sont au nombre d'au moins 8 et vérifient une réponse 200 pour un corps valide, la conformité de la réponse au schéma, l'égalité des variables préparées avec celles de features.csv, une prédiction comprise entre 0 et 5000 pour 100 000 passages, l'ordre lower, taux_predit, upper, un code 422 pour un corps invalide, un code 404 pour une semaine sans historique et l'idempotence pour un même corps.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer pytest et constater qu'au moins 8 tests réussissent.
2. Envoyer un corps JSON valide avec le client de test, sans scénario, et vérifier le code 200, la présence de taux_predit et scenario égal à false.
3. Envoyer le même corps avec un scénario de pollution et vérifier que scenario vaut true.
4. Vérifier dans la réponse que la borne basse est inférieure à la borne haute.
5. Envoyer un département inconnu, comme 99, et vérifier le code 422, puis une semaine hors base et vérifier le code 404.
6. Consulter les journaux et vérifier que la durée de chaque requête est enregistrée.

```bash
pytest tests/test_predict_endpoint.py -v
python -c "from fastapi.testclient import TestClient; from src.api.main import app; client = TestClient(app); resp = client.post('/v1/predict', json={'departement': 75, 'semaine': '2025-W10'}); print(resp.json()); assert resp.status_code == 200"
python -c "from fastapi.testclient import TestClient; from src.api.main import app; client = TestClient(app); resp = client.post('/v1/predict', json={'departement': 75, 'semaine': '2025-W10', 'pm25': 25.0, 'no2': 40.0, 'o3': 50.0}); assert resp.json()['scenario'] is True"
```

**Hors périmètre :** Ce ticket ne couvre pas la récupération automatique des données de pollution et de météo les plus récentes, ni l'usage de prévisions de qualité de l'air, ni la mise en cache des variables ou l'authentification.

**Révisions :**

- Révision du 10/12/2026 : la requête ne contenait que les valeurs de la semaine, alors que le modèle a besoin de l'historique (retards, taux passés) ; l'endpoint lit désormais l'historique dans DuckDB et la requête ne sert plus qu'à un scénario optionnel. Valeur centrale et bornes précisées et ordonnées ; le champ intervalle_confiance_90 devient intervalle_prediction_90 (il s'agit d'un intervalle de prédiction) ; lifespan au lieu de on_event.
- Révision du 10/12/2026 (2) : ticket reporté après le produit minimal viable ; l'hébergement gratuit ne permet pas de faire tourner une API séparée, l'application appelle directement la couche de services (#78).

---

### PULMO-050 · Endpoint GET /v1/data pour les séries temporelles filtrées

- **Estimation :** M
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-019 (Import des fichiers CSV dans DuckDB), PULMO-048 (Structure de l'API FastAPI avec routeurs modulaires)

**Contexte**

Le tableau de bord et les utilisateurs de l'API ont besoin de consulter l'historique des taux d'asthme et des polluants. Les données sont stockées dans DuckDB, une base analytique intégrée aux fichiers, très rapide en lecture sur des colonnes. Cet endpoint expose ces séries avec des filtres par département, par période et par variable, et une pagination pour borner les réponses. Les noms de variables exposés par l'API sont courts (pm25, ira) alors que les colonnes de la table features portent les noms canoniques du ticket PULMO-016 (pm25_mean, ira_lag0) : une table de correspondance explicite est donc nécessaire. La semaine est stockée en DATE (lundi de la semaine) dans la base, alors que l'API reçoit le format AAAA-Www : la conversion se fait avant la requête SQL.

**Objectif**

Implémenter l'endpoint GET /v1/data qui lit DuckDB en lecture seule et renvoie des séries filtrées et paginées.

**Tâches**

- Créer le schéma Pydantic DataPoint dont les champs de variables dépendent de celles demandées.
- Écrire l'endpoint avec ses paramètres de requête, dont les variables, la limite et le décalage.
- Définir dans src/api/utils.py la correspondance entre noms d'API et colonnes : taux_asthme vers taux_asthme, pm25 vers pm25_mean, no2 vers no2_mean, o3 vers o3_mean, pollen vers pollen_total, temperature vers temperature_mean, humidity vers humidity_mean, ira vers ira_lag0, vacances vers vacances.
- Se connecter à la base DuckDB en lecture seule et construire une requête SQL paramétrée (valeurs passées en paramètres, jamais concaténées dans la chaîne) à partir des filtres validés, les noms de colonnes venant uniquement de la table de correspondance.
- Valider les paramètres, soit le format des semaines, la liste des variables autorisées et les départements permis, et convertir les semaines AAAA-Www en date du lundi correspondant.
- Ajouter la pagination, avec le nombre total d'éléments dans un en-tête et des liens vers les pages précédente et suivante.
- Mesurer et journaliser la durée des requêtes, puis écrire les tests pytest.

**Critères de validation**

- [ ] L'endpoint est défini dans src/api/routers/data.py par @router.get('/data', response_model=List[DataPoint]) avec une fonction asynchrone get_data dont les paramètres sont departement optionnel, start_week et end_week obligatoires, variables de type liste avec Query par défaut taux_asthme, pm25, no2 et o3, limit égal à 1000 par défaut et offset égal à 0 par défaut.
- [ ] Le schéma DataPoint contient semaine au format AAAA-Www, departement et un champ numérique pour chaque variable demandée, nommé avec le nom d'API.
- [ ] La connexion utilise duckdb.connect('data/duckdb/pulmoai.duckdb', read_only=True) et une requête paramétrée de la forme SELECT semaine, departement et les colonnes correspondant aux variables demandées FROM features WHERE semaine BETWEEN ? AND ?, avec en option AND departement = ?, puis ORDER BY departement, semaine LIMIT ? OFFSET ?. Un test vérifie qu'une valeur malveillante dans un paramètre ne modifie pas la requête.
- [ ] Les semaines de début et de fin sont validées par expression régulière au format AAAA-Www et converties en date du lundi, start_week doit être antérieure ou égale à end_week, les variables doivent appartenir à taux_asthme, pm25, no2, o3, pollen, temperature, humidity, ira et vacances, et le département, s'il est fourni, doit appartenir à 75, 77, 78, 91, 92, 93, 94 et 95.
- [ ] La limite est plafonnée à 5000 par validation, l'en-tête X-Total-Count contient le résultat de la requête count(*) avec les mêmes filtres, et un en-tête Link au format de la RFC 8288 indique les pages suivante et précédente avec les relations next et prev.
- [ ] La latence a pour objectif un 95e centile inférieur à 300 millisecondes grâce au stockage en colonnes de DuckDB et à la contrainte d'unicité sur departement et semaine définie au ticket PULMO-018, et le temps de chaque requête est journalisé.
- [ ] Les tests pytest de tests/test_data_endpoint.py sont au nombre d'au moins 8 et vérifient une réponse 200 pour des paramètres valides, le filtre par département, le filtre par semaines, un sous-ensemble de variables avec la bonne correspondance de colonnes, la pagination avec limite et décalage, un code 422 pour des paramètres invalides, la résistance à l'injection SQL et une latence inférieure à 1 seconde.
- [ ] La couverture de code des tests est supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer pytest et constater qu'au moins 8 tests réussissent.
2. Appeler l'endpoint pour Paris sur les semaines 2024-W01 à 2024-W10 avec une limite de 10 et vérifier le code 200 et au plus 10 éléments.
3. Vérifier que l'en-tête X-Total-Count est présent et cohérent avec le nombre de lignes de la base, et que l'en-tête Link contient rel="next".
4. Appeler l'endpoint avec une variable inconnue et vérifier le code 422.
5. Consulter les journaux et vérifier que la durée de chaque requête est enregistrée.

```bash
pytest tests/test_data_endpoint.py -v
python -c "from fastapi.testclient import TestClient; from src.api.main import app; client = TestClient(app); resp = client.get('/v1/data?start_week=2024-W01&end_week=2024-W10&departement=75&limit=10'); print(resp.json(), resp.headers.get('X-Total-Count')); assert resp.status_code == 200; assert len(resp.json()) <= 10"
```

**Hors périmètre :** Ce ticket ne couvre pas la mise en cache avec Redis, prévue après le produit minimal viable, ni l'écriture de données dans la base.

**Révisions :**

- Révision du 10/12/2026 : table de correspondance entre noms d'API et colonnes canoniques (les noms pm25 ou ira n'existent pas dans la table features) ; conversion des semaines AAAA-Www en dates ; requêtes paramétrées contre l'injection SQL ; en-tête Link selon la RFC 8288 (et non HAL) ; l'index cité dans le ticket #19 n'existait pas, c'est la contrainte d'unicité du ticket #18 qui sert.
- Révision du 10/12/2026 (2) : ticket reporté après le produit minimal viable ; l'hébergement gratuit ne permet pas de faire tourner une API séparée, l'application appelle directement la couche de services (#78).

---

### PULMO-051 · Endpoint GET /v1/explain pour les valeurs SHAP d'une prédiction

- **Estimation :** M
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-041 (Calcul des valeurs SHAP avec TreeExplainer), PULMO-048 (Structure de l'API FastAPI avec routeurs modulaires)

**Contexte**

Une prédiction de risque respiratoire n'est acceptée que si l'on peut expliquer ce qui la produit. Cet endpoint renvoie, pour un jeu de conditions donné, la contribution de chaque variable à la prédiction, calculée avec SHAP (SHapley Additive exPlanations). Il réutilise l'explicateur et la préparation des variables du ticket de prédiction, afin que les deux endpoints restent cohérents.

**Objectif**

Implémenter l'endpoint GET /v1/explain qui renvoie les valeurs SHAP d'une instance, la valeur de base, la prédiction et les 10 variables qui contribuent le plus.

**Tâches**

- Créer le schéma Pydantic ExplainResponse.
- Charger l'explicateur SHAP au démarrage de l'application et le conserver en mémoire.
- Factoriser la fonction de préparation des variables dans src/api/utils.py pour la partager avec l'endpoint de prédiction.
- Calculer les valeurs SHAP de l'instance, la valeur de base et la prédiction.
- Construire la liste des 10 principales contributions triées par valeur absolue décroissante.
- Mesurer la durée du calcul, la journaliser et écrire les tests pytest.

**Critères de validation**

- [ ] L'endpoint est défini dans src/api/routers/explain.py par @router.get('/explain', response_model=ExplainResponse) avec une fonction asynchrone explain qui reçoit departement, semaine, pm25, no2, o3, temperature, humidity et les autres variables nécessaires.
- [ ] Le schéma ExplainResponse contient departement, semaine, shap_values sous forme de dictionnaire de nom de variable vers nombre, expected_value, prediction, et top_contributors, liste des 10 contributions classées par valeur absolue de shap_value décroissante, chacune avec feature, shap_value et feature_value.
- [ ] L'explicateur models/shap_explainer_v1.pkl du ticket PULMO-041 est chargé au démarrage avec @app.on_event('startup'), conservé en mémoire et réutilisé pour toutes les requêtes.
- [ ] La fonction prepare_features du ticket PULMO-049 est factorisée dans src/api/utils.py pour être partagée sans duplication, et produit un tableau d'une ligne.
- [ ] Le calcul utilise shap_values égal à explainer.shap_values(X)[0], vecteur à une dimension, expected_value égal à explainer.expected_value et prediction égal à model.predict(X)[0].
- [ ] Les 10 principales contributions sont obtenues en associant feature_names, shap_values et X[0], en triant par valeur absolue de shap_value décroissante et en gardant les 10 premières au format feature, shap_value et feature_value.
- [ ] La latence a pour objectif un 95e centile inférieur à 1 seconde grâce à l'optimisation de TreeExplainer, et la durée du calcul SHAP est journalisée.
- [ ] Les tests pytest de tests/test_explain_endpoint.py sont au nombre d'au moins 6 et vérifient une réponse 200 pour des paramètres valides, un dictionnaire shap_values non vide, une liste top_contributors de longueur 10, une valeur expected_value de type nombre, un code 422 pour des paramètres invalides et une latence inférieure à 2 secondes, avec une couverture de code supérieure ou égale à 80 %.

**Comment vérifier**

1. Lancer pytest et constater qu'au moins 6 tests réussissent.
2. Appeler l'endpoint pour Paris en semaine 2024-W10 avec des valeurs de polluants et de météo et vérifier le code 200 et la présence de shap_values.
3. Vérifier que top_contributors contient 10 éléments triés par valeur absolue décroissante.
4. Vérifier que la somme de la valeur de base et des valeurs SHAP est cohérente avec la prédiction.
5. Appeler l'endpoint avec des paramètres manquants et vérifier le code 422.

```bash
pytest tests/test_explain_endpoint.py -v
python -c "from fastapi.testclient import TestClient; from src.api.main import app; client = TestClient(app); resp = client.get('/v1/explain?departement=75&semaine=2024-W10&pm25=25&no2=40&o3=50&temperature=12&humidity=70'); print(resp.json()); assert resp.status_code == 200; assert 'shap_values' in resp.json()"
```

**Hors périmètre :** Ce ticket ne couvre pas les visualisations SHAP côté interface et ne recalcule pas l'explicateur. Il ne gère pas non plus l'authentification.

**Révisions :**

- Révision du 10/12/2026 (2) : ticket reporté après le produit minimal viable ; l'hébergement gratuit ne permet pas de faire tourner une API séparée, l'application appelle directement la couche de services (#78).

---

### PULMO-078 · Couche de services Python partagée pour la prédiction, les données et l'explication

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M6
- **Dépendances :** PULMO-019 (Import des fichiers CSV dans DuckDB), PULMO-040 (Export du modèle XGBoost avec ses métadonnées), PULMO-041 (Calcul des valeurs SHAP avec TreeExplainer), PULMO-043 (Régression par quantiles avec XGBoost pour les quantiles 5, 50 et 95)

**Contexte**

Le projet doit être mis en ligne gratuitement. L'hébergeur gratuit retenu pour l'application, Streamlit Community Cloud, exécute une seule application Streamlit et ne permet pas de faire tourner à côté une API FastAPI séparée, et les offres gratuites d'hébergement d'API ne sont plus fiables (Hugging Face exige désormais un abonnement payant pour faire tourner un Space sur CPU). Pour le produit minimal viable, l'application Streamlit appelle donc directement des fonctions Python, regroupées dans une couche de services. L'API FastAPI (tickets PULMO-048 à PULMO-051) passe après le produit minimal viable et se contentera d'envelopper ces mêmes fonctions, sans dupliquer la logique.

**Objectif**

Créer le module src/services qui expose trois fonctions, prédire, lire les données et expliquer, utilisables à la fois par l'application Streamlit et, plus tard, par l'API.

**Tâches**

- Créer src/services/models.py avec une fonction load_artifacts() qui charge une seule fois le modèle principal, les trois modèles de quantiles, l'explicateur SHAP et les métadonnées (liste ordonnée des variables), et une connexion DuckDB en lecture seule.
- Créer src/services/features.py avec prepare_features(departement, semaine, overrides, con), qui lit dans DuckDB l'historique du département jusqu'à la semaine demandée, remplace éventuellement les expositions de la semaine par celles du scénario, et calcule exactement les mêmes variables que le ticket PULMO-017, dans l'ordre attendu par le modèle.
- Créer src/services/prediction.py avec predict(departement, semaine, overrides=None) qui renvoie un dictionnaire avec departement, semaine, taux_predit, intervalle_prediction_90 (lower, upper), scenario et timestamp_prediction, selon les règles du ticket PULMO-049 (transformation inverse, valeurs négatives ramenées à 0, bornes ordonnées).
- Créer src/services/data.py avec get_data(departement, start_week, end_week, variables, limit, offset) qui applique la table de correspondance des noms et les requêtes paramétrées du ticket PULMO-050.
- Créer src/services/explain.py avec explain(departement, semaine, overrides=None) qui renvoie les valeurs SHAP, la valeur de base, la prédiction et les 10 principales contributions, comme le ticket PULMO-051.
- Lever des exceptions explicites (DonneesIndisponibles, ParametreInvalide) que l'application et, plus tard, l'API traduisent en messages ou en codes HTTP.
- Mesurer la mémoire utilisée par load_artifacts() et la garder sous 700 Mo, l'hébergement gratuit offrant environ 1 Go par application.
- Écrire les tests dans tests/test_services.py.

**Critères de validation**

- [ ] Les modules src/services/models.py, features.py, prediction.py, data.py et explain.py existent et n'importent ni streamlit ni fastapi.
- [ ] Pour une semaine du jeu de test et sans scénario, prepare_features produit les mêmes valeurs que la ligne correspondante de data/features/features.csv, ce qu'un test vérifie.
- [ ] predict renvoie une prédiction comprise entre 0 et 5000 pour 100 000 passages avec lower inférieur ou égal à taux_predit, lui-même inférieur ou égal à upper, et lève DonneesIndisponibles quand l'historique manque.
- [ ] get_data n'utilise que des requêtes paramétrées et des noms de colonnes tirés de la table de correspondance, et un test vérifie qu'une valeur malveillante ne modifie pas la requête.
- [ ] explain renvoie des valeurs SHAP dont la somme égale la prédiction brute moins la valeur de base, avec une tolérance de 0.01.
- [ ] La mémoire résidente après load_artifacts() est mesurée et inférieure à 700 Mo, et la valeur est consignée dans docs/deploy/budget_memoire.md.
- [ ] Le fichier tests/test_services.py contient au moins 8 tests pour une couverture d'au moins 85 % de src/services.

**Comment vérifier**

1. Lancer pytest sur tests/test_services.py et observer au moins 8 tests réussis.
2. Appeler predict pour Paris sur une semaine du jeu de test et observer un résultat cohérent.
3. Vérifier qu'aucun module de src/services n'importe streamlit ou fastapi.
4. Mesurer la mémoire après chargement des modèles.

```bash
pytest tests/test_services.py -v --cov=src/services
python -c "from src.services.prediction import predict; print(predict(75, '2025-W10'))"
grep -rE "import (streamlit|fastapi)" src/services && echo "ERREUR" || echo "OK"
python -c "import resource; from src.services.models import load_artifacts; load_artifacts(); print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, 'Mo')"
```

**Hors périmètre :** Ce ticket ne crée pas l'API HTTP, reportée après le produit minimal viable (tickets PULMO-048 à PULMO-051), ni les pages de l'application.

**Révisions :**

- Ticket ajouté le 10/12/2026 : passage à un hébergement gratuit sans serveur d'API séparé ; la logique de prédiction, de données et d'explication est regroupée ici et réutilisée par Streamlit puis, plus tard, par l'API.

---

## Epic 15-Front

### PULMO-052 · Structure de l'application Streamlit avec navigation multipages

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M6
- **Dépendances :** PULMO-002 (Configuration de l'environnement virtuel Python 3.11), PULMO-078 (Couche de services Python partagée pour la prédiction, les données et l'explication)

**Contexte**

PulmoAI doit offrir une interface web simple pour consulter les prédictions de risque respiratoire. Streamlit est une bibliothèque Python qui permet de construire une application web interactive avec peu de code, et elle est hébergée gratuitement sur Streamlit Community Cloud (tickets PULMO-064 et PULMO-065). Dans cette configuration gratuite, il n'y a pas d'API séparée : l'application appelle directement la couche de services du ticket PULMO-078, et charge les modèles une seule fois grâce au cache de Streamlit. Ce ticket pose le squelette commun que les quatre pages suivantes (accueil, carte, évolution, explicabilité) viendront remplir.

**Objectif**

Créer le fichier principal de l'application Streamlit avec une navigation latérale, quatre pages modulaires vides, le chargement unique des modèles, un état de session partagé, un style visuel et un logo.

**Tâches**

- Créer le fichier src/frontend/app.py qui configure la page avec st.set_page_config en titre PulmoAI, icône et disposition large, puis qui affiche la page choisie dans la navigation.
- Créer les quatre modules src/frontend/pages/accueil.py, carte.py, evolution.py et explicabilite.py, chacun avec une fonction render_page() qui sert de point d'entrée.
- Créer src/frontend/state.py avec une fonction get_artifacts() décorée par @st.cache_resource qui appelle load_artifacts() de la couche de services, afin que les modèles et la connexion DuckDB soient chargés une seule fois pour tous les visiteurs.
- Construire la navigation latérale avec le logo, un titre et un bouton radio proposant les quatre pages dans l'ordre Accueil, Carte risque, Évolution temporelle et Explicabilité SHAP.
- Initialiser l'état de session Streamlit (session_state) avec le département sélectionné et la semaine sélectionnée.
- Écrire la feuille de style src/frontend/style.css avec les couleurs de la marque et la police Roboto, puis la charger avec st.markdown et l'option unsafe_allow_html.
- Générer un logo provisoire docs/logo_pulmoai.png de 200 par 200 pixels portant le texte PulmoAI, avec la bibliothèque Pillow.
- Écrire les tests dans tests/test_frontend_app.py.

**Critères de validation**

- [ ] Le fichier src/frontend/app.py importe streamlit, appelle st.set_page_config avec page_title='PulmoAI', page_icon='🫁' et layout='wide', affiche la navigation latérale et appelle la page correspondant à la sélection.
- [ ] Les quatre modules src/frontend/pages/accueil.py, carte.py, evolution.py et explicabilite.py existent comme ébauches, chacun expose une fonction render_page(), et ils seront complétés par les tickets PULMO-053, PULMO-054, PULMO-055 et PULMO-056.
- [ ] La fonction get_artifacts() de src/frontend/state.py est décorée par @st.cache_resource, et un test vérifie que deux appels successifs renvoient le même objet sans recharger les modèles.
- [ ] Aucun module de src/frontend n'effectue d'appel HTTP vers une API : toutes les données et prédictions passent par src/services.
- [ ] La navigation latérale affiche le logo docs/logo_pulmoai.png, le titre Navigation et un bouton radio dont les options sont Accueil, Carte risque, Évolution temporelle et Explicabilité SHAP, avec Accueil sélectionné par défaut.
- [ ] L'état de session est initialisé avec selected_departement valant 75 et selected_week valant la première semaine du jeu de test, 2025-W01, et ces valeurs sont partagées entre toutes les pages.
- [ ] La feuille src/frontend/style.css définit le bleu de marque #0066CC, l'orange #FF6B35 et la police Roboto, et elle est injectée dans la page avec st.markdown et unsafe_allow_html=True.
- [ ] Le logo docs/logo_pulmoai.png existe sous forme d'image de 200 par 200 pixels portant le texte PulmoAI et il s'affiche dans la barre latérale.
- [ ] Le fichier tests/test_frontend_app.py contient au moins 5 tests qui vérifient que app.py est importable, que les quatre pages sont importables, que l'état de session est initialisé, que le cache des modèles fonctionne et que le logo existe, avec une couverture d'au moins 70 %.

**Comment vérifier**

1. Lister avec ls les fichiers app.py, state.py, les quatre pages, style.css et le logo, et observer qu'ils existent tous.
2. Lancer l'application avec streamlit run en mode sans navigateur sur le port 8501 et observer qu'elle démarre sans erreur dans la console.
3. Vérifier qu'aucun appel HTTP n'est fait depuis src/frontend.
4. Exécuter pytest sur tests/test_frontend_app.py et observer au moins 5 tests réussis avec une couverture d'au moins 70 %.

```bash
ls src/frontend/app.py src/frontend/state.py src/frontend/pages/accueil.py src/frontend/pages/carte.py src/frontend/pages/evolution.py src/frontend/pages/explicabilite.py src/frontend/style.css docs/logo_pulmoai.png
streamlit run src/frontend/app.py --server.headless true --server.port 8501
grep -rnE "requests\.|aiohttp|httpx" src/frontend && echo "ERREUR : appel HTTP" || echo "OK"
pytest tests/test_frontend_app.py -v
```

**Hors périmètre :** Ce ticket ne remplit pas le contenu des pages, qui est traité par les tickets PULMO-053 à PULMO-056. Il ne couvre pas non plus la mise en ligne de l'application (tickets PULMO-064 et PULMO-065).

**Révisions :**

- Révision du 10/12/2026 : hébergement gratuit sans API séparée ; l'application appelle la couche de services (#78) au lieu d'une adresse d'API, et charge les modèles une seule fois avec st.cache_resource ; semaine par défaut prise dans la période de test.

---

### PULMO-053 · Page d'accueil avec description et avertissements

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M6
- **Dépendances :** PULMO-052 (Structure de l'application Streamlit avec navigation multipages)

**Contexte**

La page d'accueil est le premier écran vu par un utilisateur. Elle doit expliquer ce que fait PulmoAI et surtout rappeler que l'outil est un instrument de recherche et non un outil de diagnostic. Comme les données sont agrégées par département et par semaine, une lecture individuelle serait une erreur d'interprétation connue sous le nom de biais écologique.

**Objectif**

Implémenter la page d'accueil avec la description du projet, des avertissements clairs, quatre indicateurs clés, des boutons de navigation et un pied de page citant les sources.

**Tâches**

- Implémenter la fonction render_page() dans src/frontend/pages/accueil.py avec le titre principal et une description du projet d'au moins 150 mots.
- Rédiger le bloc d'avertissements avec st.warning, en rouge ou orange, qui énumère au moins 3 limites d'usage.
- Afficher quatre indicateurs clés dans quatre colonnes avec st.metric, dont deux calculés à partir des fichiers de métriques des modèles.
- Ajouter trois boutons qui changent la page courante dans l'état de session puis relancent l'application.
- Ajouter un pied de page HTML qui cite les sources de données, les mentions légales et les liens vers les sources.
- Écrire les tests dans tests/test_accueil_page.py.

**Critères de validation**

- [ ] Le fichier src/frontend/pages/accueil.py définit render_page() qui affiche st.title('PulmoAI') puis une description en Markdown d'au moins 150 mots qui présente le contexte de la pollution et de la santé respiratoire en Île-de-France, les sources de données, le modèle d'apprentissage automatique et le modèle causal.
- [ ] Le bloc st.warning intitulé Avertissements contient au moins 3 points choisis parmi les suivants : outil de recherche et non de diagnostic, agrégation par département et par semaine et non individuelle, absence de remplacement d'un avis médical, limite liée à l'usage de taux et non d'effectifs, biais écologique, avec une typographie rouge ou orange lisible.
- [ ] Quatre colonnes créées avec st.columns(4) affichent les indicateurs Départements valant 8 avec la mention Île-de-France, Période valant 2021-2026 avec la mention du nombre de semaines publiées (309 pour 2026-W49), l'erreur absolue moyenne de test lue dans models/xgboost_final_metrics.csv du ticket PULMO-039 avec la mention taux pour 100 000, et la couverture de l'intervalle à 90 % lue dans models/xgboost_quantiles_metrics.csv du ticket PULMO-043.
- [ ] Trois boutons nommés Explorer carte risque, Voir évolution temporelle et Analyser explicabilité SHAP mettent à jour st.session_state.page vers la page correspondante au clic puis relancent l'application.
- [ ] Le pied de page HTML est placé en bas de la page avec une petite police, il cite Santé publique France pour OSCOUR, Atmo France pour la pollution et Copernicus ERA5 pour la météo, il indique que les données sont ouvertes, que le modèle est expérimental et que la licence est MIT, et il contient les liens vers les sources.
- [ ] Le fichier tests/test_accueil_page.py contient au moins 4 tests qui vérifient que render_page() est appelable, que les avertissements sont présents dans le texte, que les métriques sont chargées et que les sources sont citées dans le pied de page, avec une couverture d'au moins 70 %.

**Comment vérifier**

1. Importer render_page depuis le module accueil et l'appeler depuis Python pour observer qu'aucune erreur n'est levée.
2. Compter avec grep les lignes du fichier contenant avertissement, warning ou diagnostic et observer au moins 3 lignes.
3. Ouvrir la page dans le navigateur avec streamlit run et observer le titre, les avertissements, les quatre indicateurs, les trois boutons et le pied de page.
4. Exécuter pytest sur tests/test_accueil_page.py et observer au moins 4 tests réussis.

```bash
python -c "from src.frontend.pages.accueil import render_page; render_page()"
grep -i -E "(avertissement|warning|diagnostic)" src/frontend/pages/accueil.py | wc -l
streamlit run src/frontend/app.py
pytest tests/test_accueil_page.py -v
```

**Hors périmètre :** Ce ticket ne couvre pas les pages de carte, d'évolution et d'explicabilité, ni le calcul des métriques des modèles, qui sont produits par d'autres tickets et seulement lus ici.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

### PULMO-054 · Carte interactive du risque par département d'Île-de-France

- **Estimation :** L
- **Priorité :** MVP
- **Jalon :** M6
- **Dépendances :** PULMO-052 (Structure de l'application Streamlit avec navigation multipages), PULMO-078 (Couche de services Python partagée pour la prédiction, les données et l'explication)

**Contexte**

La carte est la vue la plus parlante pour un public non spécialiste, car elle montre d'un coup d'œil quels départements d'Île-de-France présentent le taux prédit le plus élevé pour la semaine choisie. Une carte choroplèthe colore chaque zone géographique selon une valeur, ici le taux prédit de passages aux urgences pour asthme. Par défaut, chaque département est prédit avec ses propres conditions observées, lues dans la base ; un mode scénario optionnel permet d'appliquer les mêmes valeurs de pollution et de météo à tous les départements pour comparer leur sensibilité. Les prédictions sont obtenues en appelant directement la couche de services du ticket PULMO-078.

**Objectif**

Implémenter la page de carte interactive qui calcule les prédictions des huit départements pour la semaine choisie et colore la carte selon le taux prédit, avec infobulles, légende, mode scénario et export en image.

**Tâches**

- Implémenter render_page() dans src/frontend/pages/carte.py avec le titre Carte risque respiratoire Île-de-France.
- Ajouter dans la barre latérale le choix de la semaine, limité aux semaines présentes dans la base, et le choix du polluant d'intérêt.
- Ajouter une case Mode scénario qui, une fois cochée, affiche les curseurs de PM2.5, NO2, O3, température et humidité, initialisés aux médianes historiques, et applique ces valeurs à tous les départements.
- Écrire la fonction predictions_semaine(semaine, overrides) qui appelle src.services.prediction.predict pour les huit départements et met le résultat en cache avec @st.cache_data.
- Joindre les prédictions au fichier artifacts/idf_departements.geojson, obtenu depuis IGN ADMIN EXPRESS ou OpenStreetMap.
- Construire la carte choroplèthe avec Folium ou Plotly, ses infobulles, sa légende et son bouton d'export PNG.
- Écrire les tests dans tests/test_carte_page.py.

**Critères de validation**

- [ ] Le fichier src/frontend/pages/carte.py définit render_page() qui affiche st.title('Carte risque respiratoire Île-de-France').
- [ ] La barre latérale propose le choix de la semaine parmi celles de la base, avec par défaut la dernière semaine disponible, et st.sidebar.radio('Polluant focus') avec PM2.5, NO2 et O3.
- [ ] Sans mode scénario, chaque département est prédit avec ses propres conditions observées ; avec le mode scénario, les valeurs des curseurs sont transmises à predict pour tous les départements, et un bandeau indique clairement que la carte montre un scénario et non les conditions observées.
- [ ] La fonction predictions_semaine appelle src.services.prediction.predict pour les départements 75, 77, 78, 91, 92, 93, 94 et 95, sans aucun appel HTTP, et ses résultats sont mis en cache avec @st.cache_data.
- [ ] La carte est créée avec folium.Map centrée sur 48.85 et 2.35 avec un zoom de 9 ou avec plotly.express.choropleth_mapbox, elle s'appuie sur artifacts/idf_departements.geojson, et la palette RdYlGn_r va de 0 jusqu'au 95e percentile des taux.
- [ ] Chaque département affiche une infobulle qui indique son nom, le taux prédit en taux pour 100 000 passages avec une décimale et l'intervalle de prédiction à 90 % sous la forme borne basse et borne haute.
- [ ] La légende est intitulée Taux asthme urgences pour 100 000 passages et sa barre de couleur va du vert pour les valeurs faibles au rouge pour les valeurs élevées, et un bouton st.download_button('Télécharger carte PNG') propose le fichier pulmoai_carte_ suivi de la semaine.
- [ ] Le calcul des 8 prédictions prend moins de 3 secondes au premier affichage, pendant qu'un indicateur st.spinner('Calcul des prédictions...') est affiché, et est instantané ensuite grâce au cache.
- [ ] Le fichier tests/test_carte_page.py contient au moins 6 tests qui vérifient que render_page() est appelable, que la couche de services est simulée, que la carte est générée, que les infobulles couvrent les 8 départements, que le mode scénario transmet les valeurs et affiche le bandeau, et que l'export PNG fonctionne, avec une couverture d'au moins 70 %.

**Comment vérifier**

1. Exécuter pytest sur tests/test_carte_page.py et observer au moins 6 tests réussis.
2. Vérifier que le fichier artifacts/idf_departements.geojson existe.
3. Lancer l'application avec streamlit run, ouvrir la page Carte risque, et observer les 8 départements colorés, les infobulles, la légende et le téléchargement du PNG.
4. Cocher le mode scénario, déplacer un curseur et observer le bandeau et la mise à jour de la carte.
5. Chronométrer le premier calcul des prédictions et observer qu'il dure moins de 3 secondes.

```bash
pytest tests/test_carte_page.py -v
ls artifacts/idf_departements.geojson
python -c "from src.frontend.pages.carte import render_page"
streamlit run src/frontend/app.py
```

**Hors périmètre :** Ce ticket ne couvre pas la logique de prédiction, qui relève de la couche de services (ticket PULMO-078), ni l'entraînement des modèles. La page se limite à afficher les prédictions.

**Révisions :**

- Révision du 10/12/2026 : appels à la couche de services (#78) au lieu de requêtes HTTP vers l'API, pour l'hébergement gratuit ; la carte montre par défaut les conditions observées de chaque département, les curseurs identiques pour tous devenant un mode scénario signalé ; « intervalle de confiance » corrigé en « intervalle de prédiction ».

---

### PULMO-055 · Graphiques d'évolution temporelle des taux observés et prédits

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M6
- **Dépendances :** PULMO-052 (Structure de l'application Streamlit avec navigation multipages), PULMO-078 (Couche de services Python partagée pour la prédiction, les données et l'explication)

**Contexte**

Pour juger la qualité d'un modèle et comprendre la dynamique saisonnière de l'asthme, il faut comparer sur la même période le taux observé et le taux prédit. Cette comparaison n'est honnête que sur des semaines que le modèle n'a pas vues à l'entraînement : sur 2021 à 2024, les prédictions sont « dans l'échantillon » et paraissent meilleures qu'elles ne le sont. La page affiche donc par défaut la période de test (2025 et 2026) et signale visuellement les semaines d'entraînement si l'utilisateur les inclut. Elle affiche aussi l'évolution des polluants PM2.5, NO2 et O3 et marque les événements importants comme le confinement régional de mars 2021 (les confinements de 2020 précèdent les données). La bande d'incertitude montre l'intervalle de prédiction à 90 % issu des modèles de quantiles. Les données et les prédictions viennent directement de la couche de services du ticket PULMO-078.

**Objectif**

Implémenter la page d'évolution temporelle avec un graphique principal des taux observés et prédits, des graphiques secondaires de pollution, des annotations d'événements et un export des données en CSV.

**Tâches**

- Implémenter render_page() dans src/frontend/pages/evolution.py avec le titre Évolution temporelle taux asthme et pollution.
- Ajouter les sélecteurs de département et de période dans la barre latérale et convertir les dates en semaines ISO au format AAAA-Www.
- Récupérer les séries historiques avec src.services.data.get_data et les prédictions avec src.services.prediction.predict pour chaque semaine, sans scénario, les deux résultats étant mis en cache avec @st.cache_data.
- Construire avec Plotly le graphique principal avec le taux observé, le taux prédit et la bande de l'intervalle de prédiction à 90 %, et griser les semaines appartenant à la période d'entraînement du modèle.
- Construire les trois graphiques secondaires de pollution avec axe horizontal partagé et annoter les événements par des lignes verticales lorsqu'ils tombent dans la période affichée.
- Ajouter l'export CSV des données affichées.
- Écrire les tests dans tests/test_evolution_page.py.

**Critères de validation**

- [ ] Le fichier src/frontend/pages/evolution.py définit render_page() qui affiche st.title('Évolution temporelle taux asthme et pollution').
- [ ] La barre latérale propose st.sidebar.selectbox('Département') parmi 75, 77, 78, 91, 92, 93, 94 et 95 avec le nom affiché à côté du numéro, ainsi que deux st.sidebar.date_input pour le début et la fin de période, initialisés au début de la période de test (1er janvier 2025) et à la dernière semaine disponible, et convertis en semaines ISO.
- [ ] Les séries sont obtenues avec get_data(departement, start_week, end_week, variables=['taux_asthme', 'pm25', 'no2', 'o3', 'temperature']) de la couche de services, sans aucun appel HTTP, puis converties en DataFrame pandas.
- [ ] Pour chaque semaine de la période, la prédiction est obtenue avec predict(departement, semaine), qui renvoie le taux prédit et l'intervalle_prediction_90, et l'ensemble est mis en cache avec @st.cache_data.
- [ ] Le graphique principal est une figure plotly.graph_objects.Figure avec une courbe Observé en lignes et marqueurs, une courbe Prédit XGBoost, une borne basse au quantile 5 % en bleu clair sans légende et une borne haute au quantile 95 % remplie avec fill='tonexty' et la couleur rgba(0,100,200,0.2) nommée IP 90 %, avec titre et axes renseignés.
- [ ] Les semaines de la période d'entraînement (jusqu'à 2024-W52), si elles sont affichées, sont couvertes par une zone grisée annotée « Période d'entraînement : prédictions dans l'échantillon », ajoutée avec fig.add_vrect.
- [ ] Trois graphiques secondaires en sous-figures sur 3 lignes montrent PM2.5, NO2 et O3 avec un axe horizontal partagé en semaines, et les événements comme le confinement régional de mars 2021 en 2021-W11 sont annotés avec fig.add_vline en pointillés et un texte lorsqu'ils sont dans la période affichée, ainsi que les pics de pollution au dessus d'un seuil.
- [ ] Le bouton st.download_button('Télécharger données CSV') propose le fichier pulmoai_evolution_ suivi du département, du début et de la fin, tandis que le chargement d'une année de données et de prédictions prend moins de 5 secondes avec st.spinner('Chargement données et prédictions...') affiché.
- [ ] Le fichier tests/test_evolution_page.py contient au moins 7 tests qui vérifient que render_page() est appelable, que la couche de services est simulée, que les graphiques sont générés, que la zone d'entraînement est ajoutée quand la période la recouvre, que les annotations sont présentes et que l'export CSV fonctionne, avec une couverture d'au moins 70 %.

**Comment vérifier**

1. Exécuter pytest sur tests/test_evolution_page.py et observer au moins 7 tests réussis.
2. Importer render_page depuis Python et observer qu'aucune erreur n'est levée.
3. Lancer streamlit run, ouvrir la page Évolution temporelle, changer de département et de période, et observer les deux courbes, la bande d'incertitude, la zone d'entraînement grisée quand la période commence avant 2025, et les annotations.
4. Cliquer sur le bouton d'export et observer que le fichier CSV téléchargé contient les semaines et les variables de la période choisie.
5. Chronométrer le chargement d'une année et observer qu'il dure moins de 5 secondes.

```bash
pytest tests/test_evolution_page.py -v
python -c "from src.frontend.pages.evolution import render_page"
streamlit run src/frontend/app.py
```

**Hors périmètre :** Ce ticket ne couvre pas la logique de lecture des données et de prédiction, qui relève de la couche de services (ticket PULMO-078), ni le choix des événements à annoter au delà de ceux déjà cités.

**Révisions :**

- Révision du 10/12/2026 : la période par défaut (2024) faisait partie de l'entraînement, la page s'ouvre désormais sur la période de test et grise la période d'entraînement ; « intervalle de confiance » corrigé en « intervalle de prédiction » ; premier confinement daté en 2020-W12.
- Révision du 10/12/2026 (2) : hébergement gratuit sans API séparée, les données et prédictions viennent de la couche de services (#78) au lieu de /v1/data et /v1/predict.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

### PULMO-056 · Page d'explicabilité avec valeurs SHAP et graphique en cascade

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M6
- **Dépendances :** PULMO-041 (Calcul des valeurs SHAP avec TreeExplainer), PULMO-052 (Structure de l'application Streamlit avec navigation multipages), PULMO-078 (Couche de services Python partagée pour la prédiction, les données et l'explication)

**Contexte**

Un modèle de prédiction n'est utile que si l'on comprend pourquoi il prédit une valeur. SHAP est une méthode qui attribue à chaque variable une contribution, positive ou négative, à la prédiction d'un modèle. Cette page présente ces contributions sous forme de graphique en cascade (waterfall) et de phrases en langage courant, et permet de comparer un département urbain dense avec un département périurbain. Les contributions SHAP décrivent le fonctionnement du modèle et non un effet causal de la pollution, ce que la page doit rappeler. Les explications viennent directement de la couche de services du ticket PULMO-078.

**Objectif**

Implémenter la page d'explicabilité qui calcule les valeurs SHAP d'une prédiction, affiche les dix principales contributions en cascade, les commente en langage vulgarisé et compare deux départements.

**Tâches**

- Implémenter render_page() dans src/frontend/pages/explicabilite.py avec le titre Explicabilité prédictions SHAP values.
- Ajouter les sélecteurs de la barre latérale pour le département et la semaine, et un mode scénario optionnel pour la pollution et la météo.
- Appeler src.services.explain.explain et lire les valeurs SHAP, la valeur de base, la prédiction et les principaux contributeurs, avec mise en cache par @st.cache_data.
- Construire le graphique en cascade des dix principales contributions avec Plotly ou Matplotlib.
- Générer des explications textuelles vulgarisées pour les cinq premiers contributeurs, avec un rappel que SHAP décrit le modèle et non un lien de cause à effet.
- Ajouter la comparaison de deux départements avec deux cascades côte à côte et un commentaire sur les écarts.
- Écrire les tests dans tests/test_explicabilite_page.py.

**Critères de validation**

- [ ] Le fichier src/frontend/pages/explicabilite.py définit render_page() qui affiche st.title('Explicabilité prédictions - SHAP values').
- [ ] La barre latérale propose st.sidebar.selectbox('Département') parmi 75, 77, 78, 91, 92, 93, 94 et 95, le choix de la semaine parmi celles de la base, et une case Mode scénario qui affiche des st.sidebar.number_input pour PM2.5, NO2, O3, la température et l'humidité, initialisés aux valeurs observées de la semaine.
- [ ] L'appel à explain(departement, semaine, overrides) de la couche de services, sans aucun appel HTTP, renvoie shap_values, expected_value, prediction et top_contributors, qui sont lus par la page.
- [ ] Le graphique en cascade, en Plotly ou en Matplotlib si c'est plus simple, montre les 10 contributeurs dont la valeur SHAP absolue est la plus grande, avec la valeur SHAP en axe horizontal, un enchaînement de la valeur de base vers la prédiction, le nom et la valeur de chaque variable, le rouge pour une contribution qui augmente la prédiction et le bleu pour une contribution qui la diminue, et une note précisant que les valeurs sont sur l'échelle log(taux + 1).
- [ ] Une section Markdown intitulée Interprétation vulgarisée génère pour les 5 premiers contributeurs une phrase du type : le niveau de PM2.5 est de tant de microgrammes par mètre cube, au dessus de la médiane, et pousse la prédiction vers le haut de tant, et rappelle que cette contribution décrit le modèle et ne prouve pas un effet de la pollution.
- [ ] Un bouton Comparer avec autre département permet de choisir un second département, d'appeler explain pour la même semaine, d'afficher les deux cascades côte à côte et de commenter les différences de contribution de la pollution, par exemple entre le département 75 urbain dense et le département 77 périurbain.
- [ ] Le calcul d'une explication dure moins de 2 secondes grâce à TreeExplainer, avec st.spinner('Calcul SHAP values...') affiché.
- [ ] Le fichier tests/test_explicabilite_page.py contient au moins 5 tests qui vérifient que render_page() est appelable, que la couche de services est simulée, que la cascade est générée, qu'au moins 3 explications textuelles avec le rappel non causal sont produites et que la comparaison de départements fonctionne, avec une couverture d'au moins 70 %.

**Comment vérifier**

1. Exécuter pytest sur tests/test_explicabilite_page.py et observer au moins 5 tests réussis.
2. Importer render_page depuis Python et observer qu'aucune erreur n'est levée.
3. Lancer streamlit run, ouvrir la page Explicabilité SHAP, et observer la cascade des 10 contributeurs avec ses couleurs, les phrases d'interprétation et le rappel non causal.
4. Cliquer sur Comparer avec autre département et observer deux cascades côte à côte avec un commentaire.
5. Chronométrer le calcul d'une explication et observer qu'il dure moins de 2 secondes.

```bash
pytest tests/test_explicabilite_page.py -v
python -c "from src.frontend.pages.explicabilite import render_page"
streamlit run src/frontend/app.py
```

**Hors périmètre :** Ce ticket ne couvre pas le calcul des valeurs SHAP, qui relève de la couche de services (ticket PULMO-078) et de l'explicateur du ticket PULMO-041. La page se limite à les afficher et à les commenter.

**Révisions :**

- Révision du 10/12/2026 : hébergement gratuit sans API séparée, les explications viennent de la couche de services (#78) au lieu de /v1/explain ; valeurs d'entrée lues dans la base par défaut, saisie manuelle en mode scénario ; rappel que SHAP décrit le modèle et non un effet causal.

---

## Epic 16-Tests

### PULMO-057 · Tests unitaires des scripts d'ingestion avec simulation des interfaces externes

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M7a
- **Dépendances :** PULMO-007 (Téléchargement des taux hebdomadaires d'asthme aux urgences en Île-de-France), PULMO-009 (Téléchargement et agrégation hebdomadaire départementale de la pollution de l'air), PULMO-010 (Téléchargement et agrégation hebdomadaire départementale de la météo ERA5), PULMO-077 (Téléchargement et agrégation hebdomadaire départementale des concentrations de pollen)

**Contexte**

Les scripts d'ingestion téléchargent les données de santé, de pollution, de pollen et de météo auprès de services externes qui peuvent être lents, limités en nombre de requêtes ou en panne. Les tests unitaires ne doivent pas dépendre de ces services, car ils doivent être rapides et reproductibles. On remplace donc les appels réseau par des réponses simulées (mocks) et l'on vérifie que les scripts réagissent correctement aux erreurs. Ce ticket complète les fichiers de tests déjà créés par les tickets d'ingestion, avec les mêmes noms, et vérifie le comportement décrit dans ces tickets (pas d'imputation à l'ingestion, quatre tentatives de reprise, humidité calculée à partir du point de rosée).

**Objectif**

Compléter les tests unitaires des scripts d'ingestion avec des interfaces simulées, couvrant les cas normaux et les cas d'erreur, avec une couverture d'au moins 85 % du dossier src/ingestion.

**Tâches**

- Compléter tests/test_fetch_oscour.py pour le script src/ingestion/fetch_oscour.py du ticket PULMO-007, avec une réponse JSON de l'interface Odissé simulée.
- Compléter tests/test_pollution.py pour src/ingestion/fetch_atmo.py et src/processing/aggregate_pollution.py du ticket PULMO-009, avec une interface de pollution simulée.
- Compléter tests/test_meteo.py pour src/ingestion/fetch_era5.py et src/processing/aggregate_meteo.py du ticket PULMO-010, avec le client cdsapi simulé ou des fichiers NetCDF de test.
- Compléter tests/test_pollen.py pour le ticket PULMO-077.
- Créer les données de test dans tests/fixtures avec des fichiers JSON et NetCDF de petite taille.
- Écrire les tests des cas limites que sont l'expiration de délai, la limite de débit, l'erreur serveur et la réponse vide, en simulant time.sleep pour que les attentes de reprise ne ralentissent pas les tests.
- Mesurer la couverture de src/ingestion et ajouter les tests manquants pour atteindre le seuil.
- Vérifier que ces tests sont exécutés par le travail python-ci du fichier .github/workflows/ci.yml.

**Critères de validation**

- [ ] Le fichier tests/test_fetch_oscour.py contient au moins 8 tests qui simulent requests.get et vérifient qu'une réponse JSON valide produit un fichier CSV, que les colonnes du CSV sont celles attendues avec des semaines au format AAAA-Www, qu'une erreur 429 déclenche une nouvelle tentative, qu'une erreur 500 répétée conduit à 4 tentatives espacées de 4, 8, 16 et 32 secondes puis à une exception enregistrée dans le journal, qu'une expiration de délai déclenche une nouvelle tentative, qu'une réponse vide produit un avertissement, et que le script est idempotent.
- [ ] Le fichier tests/test_pollution.py contient au moins 7 tests qui simulent l'interface de pollution et vérifient l'agrégation correcte des jours en semaines, la valeur NaN quand une semaine compte moins de 4 jours (aucune imputation), la présence des polluants PM2.5, NO2 et O3, la gestion d'une erreur de l'interface, le repli sur la moyenne simple quand la pondération échoue, le schéma du CSV et l'idempotence.
- [ ] Le fichier tests/test_meteo.py contient au moins 7 tests qui simulent cdsapi.Client ou lisent des fichiers NetCDF de test et vérifient l'agrégation correcte des heures en semaines, le calcul de l'humidité relative à partir de t2m et d2m sur des valeurs connues, la pondération par surface qui attribue au moins une maille à Paris, la gestion d'un téléchargement échoué, le schéma du CSV et l'idempotence.
- [ ] Les simulations utilisent pytest-mock ou unittest.mock avec mocker.patch('requests.get') et mocker.patch('cdsapi.Client'), et les réponses de référence sont stockées en JSON et en NetCDF dans tests/fixtures.
- [ ] Les cas limites sont testés : requests.exceptions.Timeout, erreur HTTP 429 suivie d'une attente avec recul exponentiel, erreur HTTP 500 avec 4 tentatives au total comme défini au ticket PULMO-007, et réponses vides sous forme de liste vide ou d'objet vide qui produisent un avertissement dans le journal sans faire échouer le script.
- [ ] La commande pytest avec --cov=src/ingestion --cov-report=term indique une couverture d'au moins 85 % et les branches des nouvelles tentatives et des exceptions sont couvertes.
- [ ] Le travail python-ci du fichier .github/workflows/ci.yml exécute ces tests en moins de 5 minutes, sans accès réseau aux services réels.

**Comment vérifier**

1. Exécuter pytest sur les fichiers de tests avec la couverture de src/ingestion et observer que le total atteint au moins 85 %.
2. Lister les fichiers JSON et NetCDF de tests/fixtures et observer qu'ils existent.
3. Couper le réseau de l'ordinateur et relancer les tests pour observer qu'ils réussissent quand même, ce qui prouve que les appels sont simulés.
4. Consulter la dernière exécution de l'intégration continue et observer que la durée de ces tests est inférieure à 5 minutes.

```bash
pytest tests/test_fetch_oscour.py tests/test_pollution.py tests/test_meteo.py tests/test_pollen.py -v --cov=src/ingestion --cov-report=term
ls tests/fixtures/*.json tests/fixtures/*.nc
```

**Hors périmètre :** Ce ticket ne modifie pas les scripts d'ingestion eux-mêmes et ne teste pas les services réels. Les tests des scripts de traitement sont couverts par le ticket PULMO-058.

**Révisions :**

- Révision du 10/12/2026 : alignement sur les tickets d'ingestion — mêmes noms de fichiers de tests (test_pollution.py, test_meteo.py au lieu de nouveaux fichiers), 4 tentatives au lieu de 3, pas d'imputation par la médiane (NaN conservés), humidité calculée depuis le point de rosée et plus de variable de pression ; ajout du pollen (#77).

---

### PULMO-058 · Tests unitaires des scripts de traitement et de construction des variables

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M7a
- **Dépendances :** PULMO-008 (Nettoyage des données d'asthme aux urgences, cohérence temporelle, valeurs aberrantes et valeurs masquées), PULMO-016 (Fusion des tables par département et par semaine), PULMO-017 (Création des variables dérivées avec retards de 0 à 4 semaines et variables cycliques)

**Contexte**

Les scripts de nettoyage, de fusion des tables et de construction des variables transforment les données brutes en tableau prêt pour la modélisation. Une erreur silencieuse à cette étape, comme un décalage de semaine ou une jointure qui perd des lignes, fausserait tous les résultats suivants. Les tests unitaires protègent ces transformations, notamment sur les cas limites comme le début de série où les retards n'existent pas encore. Ce ticket complète les fichiers de tests déjà créés par les tickets de traitement, avec les mêmes noms, et vérifie le comportement décrit dans ces tickets (9 tables fusionnées, premières semaines supprimées et non imputées).

**Objectif**

Compléter les tests unitaires des scripts de traitement avec des données de test réalistes, couvrant les cas limites, avec une couverture d'au moins 85 % du dossier src/processing.

**Tâches**

- Compléter tests/test_clean_oscour.py pour valider le nettoyage du ticket PULMO-008.
- Compléter tests/test_merge_data.py pour valider les jointures du ticket PULMO-016.
- Compléter tests/test_feature_engineering.py pour valider les retards, les retards autorégressifs et les variables cycliques du ticket PULMO-017.
- Créer les données de test dans tests/fixtures, dont un échantillon brut de 100 lignes et un dossier de 9 tables à fusionner.
- Écrire les tests des cas limites comme les valeurs manquantes, le début de série et les départements incomplets.
- Mesurer la couverture de src/processing et compléter les tests jusqu'au seuil.
- Vérifier que ces tests sont exécutés par le travail python-ci du fichier .github/workflows/ci.yml.

**Critères de validation**

- [ ] Le fichier tests/test_clean_oscour.py contient au moins 7 tests qui vérifient la cohérence temporelle du nettoyage, que les valeurs aberrantes détectées par le score Z sont signalées mais conservées, le traitement des valeurs masquées, l'exclusion des départements dont la couverture est inférieure à 80 %, la génération du rapport de qualité, le schéma du CSV nettoyé et l'idempotence.
- [ ] Le fichier tests/test_merge_data.py contient au moins 8 tests qui vérifient la jointure des 9 tables du ticket PULMO-016, l'unicité de la clé département et semaine, la préservation de toutes les lignes de oscour_clean, la conservation des valeurs manquantes sans imputation, la présence des 12 colonnes canoniques et d'au moins 20 colonnes au total, l'usage de tables de test simulées, l'idempotence et une durée inférieure à 10 secondes.
- [ ] Le fichier tests/test_feature_engineering.py contient au moins 10 tests qui vérifient la création des retards de 0 à 4 semaines, la création des retards autorégressifs taux_asthme_lag1 à taux_asthme_lag4 sans inclure la semaine courante, le calcul des variables cycliques week_of_year_sin et week_of_year_cos, les moyennes mobiles sur 2 et 4 semaines, la suppression des 4 premières semaines de chaque département, le fait que les retards ne traversent pas d'un département à l'autre, l'absence de fuite du futur, un schéma d'au moins 50 colonnes, l'idempotence et une durée inférieure à 5 secondes.
- [ ] Les cas limites sont testés : des valeurs NaN en entrée donnent des retards NaN qui sont conservés et signalés, les 4 premières semaines de chaque département sont supprimées et non imputées, une semaine manquante dans la séquence d'un département est détectée et signalée, et les plages de valeurs sont validées avec sin et cos dans l'intervalle de moins 1 à 1 et des retards de pollution non négatifs.
- [ ] Les données de test comprennent tests/fixtures/oscour_brut_sample.csv de 100 lignes et le dossier tests/fixtures/fusion_tables_sample/ de 9 fichiers CSV, réalistes pour les départements 75 et 77 de la semaine 2024-W01 à la semaine 2024-W20.
- [ ] La commande pytest avec --cov=src/processing --cov-report=term indique une couverture d'au moins 85 % et les branches des valeurs manquantes et des exceptions sont couvertes.
- [ ] Le travail python-ci exécute pytest sur tests/test_clean*.py, tests/test_merge*.py et tests/test_feature*.py en moins de 10 minutes.

**Comment vérifier**

1. Exécuter pytest sur les trois fichiers de tests avec la couverture de src/processing et observer que le total atteint au moins 85 %.
2. Lister le fichier d'échantillon brut et le dossier des 9 tables de test, et observer qu'ils existent.
3. Compter les lignes du fichier d'échantillon et observer 100 lignes de données.
4. Consulter l'exécution de l'intégration continue et observer que ces tests durent moins de 10 minutes.

```bash
pytest tests/test_clean_oscour.py tests/test_merge_data.py tests/test_feature_engineering.py -v --cov=src/processing --cov-report=term
ls tests/fixtures/oscour_brut_sample.csv tests/fixtures/fusion_tables_sample/
ls tests/fixtures/fusion_tables_sample/*.csv | wc -l
```

**Hors périmètre :** Ce ticket ne modifie pas les scripts de traitement et ne teste pas l'ingestion, couverte par le ticket PULMO-057, ni les modèles, couverts par le ticket PULMO-059.

**Révisions :**

- Révision du 10/12/2026 : alignement sur les tickets #16 et #17 — fichier test_merge_data.py, 9 tables (pollen ajouté), au moins 20 colonnes après fusion et 50 après construction des variables, premières semaines supprimées et non imputées ; retrait du test « corrélation décroissante avec le retard », qui dépendait des données et non du code ; ajout des tests sur les retards autorégressifs.

---

### PULMO-059 · Tests unitaires des modèles d'apprentissage automatique et de SHAP

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M7a
- **Dépendances :** PULMO-040 (Export du modèle XGBoost avec ses métadonnées), PULMO-043 (Régression par quantiles avec XGBoost pour les quantiles 5, 50 et 95)

**Contexte**

Les modèles entraînés sont le cœur des prédictions servies par l'interface. Un modèle qui se charge mal, qui renvoie des quantiles dans le désordre ou dont les explications SHAP sont incohérentes produirait des résultats trompeurs. SHAP attribue à chaque variable une contribution à la prédiction, et ces contributions doivent s'additionner exactement à l'écart entre la prédiction et la valeur de base de l'explicateur. Ces propriétés mathématiques se testent bien avec de petits modèles légers. En revanche, la qualité statistique des modèles réels (couverture des intervalles, précision) est mesurée et rapportée par les tickets d'évaluation ; elle ne doit pas être une condition de réussite des tests unitaires, qui échoueraient au hasard selon les données.

**Objectif**

Écrire les tests unitaires du modèle XGBoost, des modèles de quantiles et de l'explicateur SHAP, avec des modèles de test légers, des cas limites et une couverture d'au moins 80 % du dossier src/models.

**Tâches**

- Écrire tests/test_xgboost_model.py pour valider l'entraînement et la prédiction du ticket PULMO-040.
- Écrire tests/test_quantile_models.py pour valider les trois modèles de quantiles du ticket PULMO-043 et le calcul de couverture.
- Écrire tests/test_shap_explainer.py pour valider la cohérence des valeurs SHAP.
- Créer les fichiers de test légers dans tests/fixtures, soit un petit modèle, un jeu de test de 100 lignes et les prédictions attendues.
- Écrire les tests des cas limites sur les prédictions négatives ou extrêmes, les valeurs SHAP invalides et les variables manquantes.
- Mesurer la couverture de src/models en excluant les scripts R du modèle DLNM et compléter les tests.
- Vérifier que ces tests sont exécutés par le travail python-ci du fichier .github/workflows/ci.yml.

**Critères de validation**

- [ ] Le fichier tests/test_xgboost_model.py contient au moins 8 tests qui vérifient que le chargement du modèle de test dure moins de 2 secondes, que la forme des prédictions est correcte, que les prédictions transformées restent entre 0 et 5000 pour 100 000, que le JSON de métadonnées respecte son schéma, que la transformation inverse de log(taux + 1) est correcte, que la prédiction est déterministe pour une même entrée, que des variables manquantes ou dans le désordre lèvent une exception claire et que des variables hors plage sont écrêtées ou signalées par un avertissement.
- [ ] Le fichier tests/test_quantile_models.py contient au moins 7 tests qui vérifient que les trois modèles de quantiles Q05, Q50 et Q95 se chargent, que la fonction de post-traitement ordonne les trois prédictions pour garantir Q05 inférieur ou égal à Q50, lui-même inférieur ou égal à Q95, même quand les modèles bruts se croisent, que la fonction de calcul de couverture donne le résultat exact sur un petit exemple construit à la main, que le CSV de métadonnées est valide, que des variables extrêmes donnent des prédictions finies et que le calcul est idempotent.
- [ ] Le fichier tests/test_shap_explainer.py contient au moins 6 tests qui vérifient que l'explicateur se charge, que la forme des valeurs SHAP est correcte, que leur somme égale la prédiction brute (sur l'échelle de la cible) moins la valeur de base avec une tolérance de 0.01, que les contributeurs principaux sont triés par valeur SHAP absolue décroissante, qu'une variable jamais utilisée par les arbres du modèle de test a une valeur SHAP nulle, et que des valeurs NaN dans les sorties lèvent une exception.
- [ ] Les données de test comprennent tests/fixtures/xgboost_tiny.pkl, un modèle de 10 arbres et 5 variables de moins de 1 Mo, tests/fixtures/X_test_sample.csv de 100 lignes de variables réalistes et tests/fixtures/y_pred_expected.csv avec les sorties attendues.
- [ ] Les cas limites sont testés : une prédiction négative après transformation inverse est ramenée à 0, une prédiction supérieure à 10000 produit un avertissement dans le journal, des valeurs SHAP égales à NaN lèvent une exception, et des variables d'entrée NaN sont transmises à XGBoost, qui les gère nativement, ou lèvent une exception selon une décision documentée.
- [ ] Aucun test unitaire n'impose de seuil sur la couverture ou la précision obtenues avec les modèles réels.
- [ ] La commande pytest avec --cov=src/models --cov-report=term indique une couverture d'au moins 80 %, les scripts R du modèle DLNM étant exclus car ils sont testés séparément avec testthat.
- [ ] Le travail python-ci exécute pytest sur tests/test_xgboost*.py, tests/test_quantile*.py et tests/test_shap*.py en moins de 5 minutes.

**Comment vérifier**

1. Exécuter pytest sur les trois fichiers de tests avec la couverture de src/models et observer que le total atteint au moins 80 %.
2. Lister les trois fichiers de tests légers dans tests/fixtures et observer qu'ils existent et que le modèle pèse moins de 1 Mo.
3. Vérifier dans les résultats que le test de somme des valeurs SHAP réussit avec la tolérance de 0.01.
4. Consulter l'exécution de l'intégration continue et observer que ces tests durent moins de 5 minutes.

```bash
pytest tests/test_xgboost_model.py tests/test_quantile_models.py tests/test_shap_explainer.py -v --cov=src/models --cov-report=term
ls -lh tests/fixtures/xgboost_tiny.pkl tests/fixtures/X_test_sample.csv tests/fixtures/y_pred_expected.csv
```

**Hors périmètre :** Ce ticket ne réentraîne pas les modèles de production et ne teste pas le modèle DLNM en R. Les tests de l'interface sont traités par le ticket PULMO-060.

**Révisions :**

- Révision du 10/12/2026 : retrait des tests qui dépendaient de la qualité du modèle réel (couverture de 88 à 92 % sur 100 lignes, quantiles jamais croisés) au profit de tests du code (calcul de couverture sur un exemple connu, post-traitement qui ordonne les quantiles) ; retrait de l'affirmation fausse selon laquelle des variables à leur médiane donnent des valeurs SHAP proches de 0 ; précision sur l'échelle de l'additivité SHAP.

---

### PULMO-060 · Tests d'intégration des points d'accès de l'interface FastAPI

- **Estimation :** M
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-049 (Endpoint POST /v1/predict avec intervalle de prédiction), PULMO-050 (Endpoint GET /v1/data pour les séries temporelles filtrées), PULMO-051 (Endpoint GET /v1/explain pour les valeurs SHAP d'une prédiction)

**Contexte**

L'interface de programmation FastAPI expose les prédictions, les données et les explications à l'application web. Elle doit renvoyer les bons codes HTTP et refuser proprement les requêtes invalides. FastAPI fournit un client de test (TestClient) qui appelle l'application sans serveur réseau, et les modèles lourds sont remplacés par des objets simulés pour que les tests restent rapides.

**Objectif**

Écrire les tests des trois points d'accès /v1/predict, /v1/data et /v1/explain avec le client de test FastAPI, des modèles simulés, la validation des schémas Pydantic et les cas d'erreur, avec une couverture d'au moins 85 % de src/api.

**Tâches**

- Écrire tests/test_api_predict.py pour le point d'accès /v1/predict du ticket PULMO-049.
- Écrire tests/test_api_data.py pour le point d'accès /v1/data du ticket PULMO-050.
- Écrire tests/test_api_explain.py pour le point d'accès /v1/explain du ticket PULMO-051.
- Créer une fixture pytest mock_models qui remplace les modèles chargés par des objets simulés.
- Écrire les tests des cas d'erreur 503, 422 et 500.
- Mesurer la couverture de src/api et la durée des tests, puis compléter jusqu'aux seuils.
- Ajouter l'exécution de ces tests au travail python-ci du fichier .github/workflows/ci.yml.

**Critères de validation**

- [ ] Le fichier tests/test_api_predict.py contient au moins 9 tests qui vérifient qu'un POST sur /v1/predict avec une charge valide renvoie 200, que la réponse respecte le schéma PredictionResponse, que la prédiction est cohérente, que la borne basse de l'intervalle est inférieure à la borne haute, que le code 422 est renvoyé pour le département invalide 76, pour un format de semaine invalide et pour une pollution négative, qu'une erreur simulée du modèle donne un code 500, et que la latence est inférieure à 1 seconde.
- [ ] Le fichier tests/test_api_data.py contient au moins 8 tests qui vérifient qu'un GET sur /v1/data avec des paramètres valides renvoie 200, que la réponse respecte le schéma List[DataPoint], que les filtres de département et de semaines sont appliqués, que la pagination par limit et offset fonctionne, que le code 422 est renvoyé quand start_week est postérieur à end_week ou quand les variables sont invalides, et qu'une erreur DuckDB simulée donne un code 500.
- [ ] Le fichier tests/test_api_explain.py contient au moins 7 tests qui vérifient qu'un GET sur /v1/explain avec des paramètres valides renvoie 200, que la réponse respecte le schéma ExplainResponse, que shap_values est un dictionnaire non vide, que top_contributors contient 10 éléments, que le code 422 est renvoyé pour un département invalide, qu'une erreur simulée de l'explicateur donne un code 500 et que la latence est inférieure à 2 secondes.
- [ ] Les tests utilisent from fastapi.testclient import TestClient avec client = TestClient(app), des requêtes synchrones sans async, et une application dont les modèles sont simulés sans charger les 50 Mo réels.
- [ ] La fixture mock_models remplace app.state.xgboost_model par MagicMock(predict=lambda X: np.array([500.0])) avec mocker.patch, fait de même pour les modèles de quantiles et l'explicateur, et la suite complète dure moins de 10 secondes.
- [ ] Les cas limites sont testés : le code 503 Service Unavailable quand les modèles ne sont pas chargés suite à un échec au démarrage, le code 422 Unprocessable Entity avec un message d'erreur clair pour les charges invalides, et le code 500 Internal Server Error avec journalisation sans arrêt du serveur pour les exceptions des modèles.
- [ ] La commande pytest avec --cov=src/api --cov-report=term indique une couverture d'au moins 85 % et les branches du modèle absent et des exceptions sont couvertes, et le travail python-ci exécute pytest sur tests/test_api_*.py en moins de 10 minutes.

**Comment vérifier**

1. Exécuter pytest sur les trois fichiers de tests avec la couverture de src/api et observer que le total atteint au moins 85 %.
2. Exécuter pytest avec l'option durations pour observer que la durée totale de la suite est inférieure à 10 secondes.
3. Lire les noms des tests réussis et observer la présence des cas 422, 500 et 503.
4. Consulter l'exécution de l'intégration continue et observer que ces tests durent moins de 10 minutes.

```bash
pytest tests/test_api_predict.py tests/test_api_data.py tests/test_api_explain.py -v --cov=src/api --cov-report=term
pytest tests/test_api_*.py --durations=10
```

**Hors périmètre :** Ce ticket ne modifie pas le code de l'interface et ne la teste pas avec les vrais modèles ni la vraie base de données. Les tests des modèles sont traités par le ticket PULMO-059.

**Révisions :**

- Révision du 10/12/2026 (2) : ticket reporté après le produit minimal viable ; l'hébergement gratuit ne permet pas de faire tourner une API séparée, l'application appelle directement la couche de services (#78).

---

## Epic 17-Doc

### PULMO-061 · Documentation technique de l'architecture, de la base de données et de l'interface

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M7b
- **Dépendances :** PULMO-019 (Import des fichiers CSV dans DuckDB), PULMO-065 (Mise en ligne gratuite de l'application sur Streamlit Community Cloud), PULMO-078 (Couche de services Python partagée pour la prédiction, les données et l'explication)

**Contexte**

Un projet de recherche reste utile seulement si une autre personne peut le comprendre et le reprendre. La documentation technique décrit comment les données circulent depuis l'ingestion jusqu'à l'application web, quelles tables contient la base DuckDB, comment utiliser la couche de services Python et comment installer l'environnement de développement. Dans le produit minimal viable, le projet est hébergé gratuitement : l'application Streamlit tourne sur Streamlit Community Cloud et appelle directement la couche de services (ticket PULMO-078), sans API HTTP ni serveur. L'API FastAPI est prévue après le produit minimal viable (tickets PULMO-048 à PULMO-051) et doit être présentée comme telle.

**Objectif**

Rédiger le document docs/architecture_technique.md avec l'architecture, le schéma de la base, la couche de services, la pile technique, des diagrammes et les instructions pour les développeurs.

**Tâches**

- Créer le fichier docs/architecture_technique.md avec les sections Vue ensemble architecture, Schéma DuckDB, Couche de services, Hébergement gratuit, Stack technique, Diagrammes, Instructions développeurs, Évolutions prévues et Références.
- Documenter les 8 tables de la base DuckDB du ticket PULMO-018 avec leurs colonnes principales, leurs clés, leurs contraintes et leur volumétrie.
- Documenter les fonctions predict, get_data et explain de la couche de services avec leurs paramètres, leurs valeurs de retour, leurs exceptions et des exemples d'appel en Python.
- Décrire l'hébergement gratuit : Streamlit Community Cloud et ses limites, la branche deploy mise à jour par GitHub Actions, les artefacts versionnés dans artifacts/ et la surveillance par UptimeRobot.
- Rédiger le tableau de la pile technique avec le composant, la technologie, la version et le rôle.
- Produire au moins 2 diagrammes au format Mermaid, PlantUML ou image PNG.
- Rédiger les instructions de mise en place et de lancement pour les développeurs.
- Présenter dans Évolutions prévues l'API FastAPI après le produit minimal viable, qui enveloppera la couche de services, et ce qu'il faudrait pour l'héberger.

**Critères de validation**

- [ ] Le fichier docs/architecture_technique.md existe et contient les sections Vue ensemble architecture, Schéma DuckDB, Couche de services, Hébergement gratuit, Stack technique, Diagrammes, Instructions développeurs, Évolutions prévues et Références.
- [ ] La section sur DuckDB contient un tableau des 8 tables oscour, pollution, meteo, sentinelles, vacances, feries, covid et features du ticket PULMO-018, avec les colonnes principales, la contrainte d'unicité sur département et semaine et la volumétrie d'environ 2900 lignes pour la table features.
- [ ] La section Couche de services documente predict, get_data et explain avec leurs paramètres, leurs valeurs de retour et les exceptions DonneesIndisponibles et ParametreInvalide, avec au moins 3 exemples d'appel en Python.
- [ ] La section Hébergement gratuit décrit Streamlit Community Cloud (limites de mémoire, mise en veille, une seule application privée, absence de domaine personnalisé), la branche deploy, le dossier artifacts/ et la surveillance, sans aucun service payant.
- [ ] La section sur la pile technique contient un tableau avec les colonnes Composant, Technologie, Version et Rôle et les lignes Ingestion en Python 3.11 avec requests et pandas, Traitement en Python avec pandas, Base de données DuckDB, Apprentissage avec XGBoost, MAPIE et scikit-learn, Causal avec R 4.3 ou supérieur, dlnm, metafor et mixmeta, Couche de services en Python, Frontend avec Streamlit, Intégration continue avec GitHub Actions, pytest et ruff, Hébergement avec Streamlit Community Cloud, et Surveillance avec UptimeRobot.
- [ ] Au moins 2 diagrammes sont fournis au format Mermaid, PlantUML ou PNG, dont un diagramme de séquence d'une prédiction de l'utilisateur vers la page Streamlit, la couche de services, le modèle puis l'affichage, et un diagramme des composants montrant le flux des données de l'ingestion vers la base, les modèles, les artefacts et l'application.
- [ ] Les instructions pour les développeurs donnent les commandes de mise en place git clone, python3.11 -m venv, pip install -r requirements.txt, Rscript -e 'renv::restore()' et python scripts/build_artifacts.py, ainsi que les commandes de lancement pytest et streamlit run src/frontend/app.py.

**Comment vérifier**

1. Vérifier la présence des 9 sections avec grep.
2. Compter avec grep les lignes mentionnant DuckDB, Streamlit, XGBoost, dlnm ou services et observer au moins 10 lignes.
3. Vérifier qu'aucun service payant (VPS, Nginx, nom de domaine acheté) n'est présenté comme faisant partie du produit minimal viable.
4. Compter avec grep les mentions de mermaid, plantuml ou png et observer au moins 2 diagrammes.
5. Suivre les instructions pour les développeurs sur une machine propre et observer que les commandes de lancement fonctionnent.

```bash
grep -E "^## " docs/architecture_technique.md
grep -E "(DuckDB|Streamlit|XGBoost|dlnm|services)" docs/architecture_technique.md | wc -l
grep -i -E "(hetzner|nginx|certbot|vps)" docs/architecture_technique.md || echo "aucun service payant"
grep -i -E "(mermaid|plantuml|png)" docs/architecture_technique.md | wc -l
```

**Hors périmètre :** Ce ticket ne couvre pas le guide destiné aux utilisateurs de l'application, traité par le ticket PULMO-062, ni la documentation scientifique du projet.

**Révisions :**

- Révision du 10/12/2026 : documentation alignée sur l'hébergement gratuit — couche de services au lieu des points d'accès de l'API, Streamlit Community Cloud au lieu de Docker, Nginx et Hetzner, noms de tables du ticket #18 ; l'API devient une évolution prévue.

---

### PULMO-062 · Guide utilisateur du tableau de bord

- **Estimation :** M
- **Priorité :** MVP
- **Jalon :** M7b
- **Dépendances :** PULMO-056 (Page d'explicabilité avec valeurs SHAP et graphique en cascade)

**Contexte**

Les utilisateurs visés sont des chercheurs, des étudiants et des professionnels de santé publique qui ne connaissent pas forcément les modèles statistiques. Le guide leur explique comment naviguer dans l'application Streamlit, comment lire une prédiction et surtout comment ne pas la mal interpréter. Les avertissements y occupent une place importante, car les données sont agrégées et ne permettent aucune conclusion individuelle.

**Objectif**

Rédiger le guide docs/guide_utilisateur.md d'au moins 80 lignes avec la navigation, des scénarios d'usage, des avertissements détaillés, un glossaire et une foire aux questions, illustrés par au moins 5 captures d'écran.

**Tâches**

- Créer le fichier docs/guide_utilisateur.md avec les sections Introduction, Navigation interface, Cas usage, Avertissements, Glossaire, FAQ et Contact support.
- Décrire les 4 pages de l'application et produire au moins 5 captures d'écran annotées dans docs/figures.
- Rédiger au moins 4 scénarios d'usage détaillés pas à pas.
- Rédiger une section d'avertissements d'au moins 30 lignes.
- Rédiger un glossaire d'au moins 15 termes.
- Rédiger une foire aux questions d'au moins 10 questions avec leurs réponses.

**Critères de validation**

- [ ] Le fichier docs/guide_utilisateur.md existe, compte au moins 80 lignes et contient les sections Introduction, Navigation interface, Cas usage, Avertissements, Glossaire, FAQ et Contact support.
- [ ] La section de navigation décrit les 4 pages : Accueil avec la vue d'ensemble et les indicateurs, Carte risque avec la carte par département et le choix de la semaine, Évolution temporelle avec les courbes observées et prédites par département, et Explicabilité SHAP avec le graphique en cascade des contributeurs, et elle est illustrée par au moins 5 captures d'écran dans docs/figures/ui_*.png.
- [ ] La section des cas d'usage détaille au moins 4 scénarios : consulter le risque de Paris pour la semaine 2024-W10 en passant par la carte, le département 75 et la lecture du taux et de l'intervalle, comparer les départements 75 et 77 dans la page d'évolution et interpréter les écarts, analyser la tendance 2024 sur la période complète et repérer les pics, et comprendre une prédiction avec les valeurs SHAP de la pollution et de la météo.
- [ ] La section des avertissements compte au moins 30 lignes et indique que l'outil est un outil de recherche non clinique, que les prédictions sont agrégées par département et par semaine et non individuelles, qu'elles ne remplacent pas un avis médical, que les données sont des taux et non des effectifs, qu'il existe un biais écologique et des incertitudes statistiques, et que les utilisateurs visés sont les chercheurs, les étudiants et les professionnels de santé publique.
- [ ] Le glossaire définit au moins 15 termes, dont le taux pour 100 000 passages, l'intervalle de confiance à 90 %, les valeurs SHAP, les polluants PM2.5, NO2 et O3, le département, la semaine ISO, XGBoost, DLNM, OSCOUR, Atmo et ERA5.
- [ ] La foire aux questions contient au moins 10 questions avec leurs réponses, qui précisent la période couverte de 2021 à 2026, les 8 départements d'Île-de-France, l'usage du modèle XGBoost, la précision mesurée par l'erreur absolue moyenne, les sources Santé publique France, Atmo et ERA5, la possibilité de télécharger les données en CSV, le caractère historique et non temps réel, le sens de l'intervalle à 90 %, les limites liées aux taux agrégés et au biais écologique, et l'adresse de contact pulmoai@example.com.

**Comment vérifier**

1. Compter les lignes du guide avec wc et observer au moins 80 lignes.
2. Compter les fichiers docs/figures/ui_*.png et observer au moins 5 captures.
3. Compter les points d'interrogation du guide et observer au moins 10 questions.
4. Compter les mentions d'avertissement, de limitation et de non remplacement d'un avis médical et observer au moins 5 occurrences.
5. Faire lire le guide à une personne qui ne connaît pas le projet et vérifier qu'elle réussit chacun des 4 scénarios.

```bash
wc -l docs/guide_utilisateur.md
ls docs/figures/ui_*.png | wc -l
grep -c "?" docs/guide_utilisateur.md
grep -c -i -E "(avertissement|limitation|ne remplace pas)" docs/guide_utilisateur.md
```

**Hors périmètre :** Ce ticket ne couvre pas la documentation technique, traitée par le ticket PULMO-061, ni le développement de l'application elle-même.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

### PULMO-063 · Documentation méthodologique des modèles DLNM et d'apprentissage automatique

- **Estimation :** L
- **Priorité :** MVP
- **Jalon :** M7b
- **Dépendances :** PULMO-034 (Rapport scientifique complet sur le DLNM), PULMO-042 (Visualisations SHAP, résumé global, cascades individuelles et dépendances)

**Contexte**

La valeur scientifique de PulmoAI repose sur la transparence de la méthode. Le document méthodologique rassemble en un seul endroit les sources de données, le traitement appliqué, le modèle à retards distribués non linéaires (DLNM) qui estime l'effet retardé de la pollution, et les modèles d'apprentissage automatique qui prédisent le taux. Il doit décrire la méthode réellement mise en œuvre dans les tickets précédents, et non une variante. Il présente aussi honnêtement les limites, notamment l'usage de taux et non d'effectifs ainsi que le biais écologique.

**Objectif**

Rédiger le document docs/methodologie.md qui synthétise les méthodes, les résultats et les limites, avec au moins 20 références bibliographiques.

**Tâches**

- Créer le fichier docs/methodologie.md avec les sections Objectifs, Données, Préprocessing, Méthodes DLNM, Méthodes ML, Résultats synthèse, Validation, Limitations et Références.
- Décrire les sources de données avec leur volumétrie, leur période, leur granularité et leurs limites.
- Rédiger la méthode DLNM avec les équations en LaTeX, les choix de lissage retenus au ticket PULMO-026 et enregistrés dans config/config.yaml, les variables de confusion, le niveau de référence et la méta-analyse.
- Rédiger la méthode d'apprentissage automatique avec la définition de la tâche de prévision, les références de comparaison, l'optimisation, la validation et l'explicabilité.
- Rédiger le tableau de synthèse des résultats à partir des fichiers de métriques et des sorties des modèles.
- Rédiger la section des limites.
- Rassembler au moins 20 références au format APA ou Vancouver.

**Critères de validation**

- [ ] Le fichier docs/methodologie.md existe et contient les sections Objectifs, Données, Préprocessing, Méthodes DLNM, Méthodes ML, Résultats synthèse, Validation, Limitations et Références.
- [ ] La section Données décrit les sources, soit OSCOUR avec le taux hebdomadaire d'asthme aux urgences pour 8 départements d'Île-de-France de 2021 à 2026 et environ 2470 lignes (2440 après la construction des retards), la source de pollution retenue au ticket PULMO-009 avec PM2.5, NO2 et O3 quotidiens agrégés par semaine, le pollen du ticket PULMO-077, ERA5 avec la température et l'humidité relative calculée à partir du point de rosée, horaires et agrégées par semaine, Sentinelles pour les infections respiratoires aiguës, et elle indique la volumétrie, la période, la granularité et les limites des données ouvertes, dont l'usage de taux et non d'effectifs.
- [ ] La section Méthodes DLNM contient les équations en LaTeX de la formulation de la cross-basis avec les paramètres réellement retenus au ticket PULMO-026 (par défaut ns(polluant, df=3) pour l'exposition et un polynôme de degré 2 pour le retard, sur 0 à 4 semaines), le modèle gaussien sur log(taux + 1), la spline du temps avec le nombre de degrés de liberté par an retenu, le contrôle des variables de confusion que sont la température, l'humidité, la tendance et la saisonnalité, les infections respiratoires aiguës, le pollen, les vacances et les jours fériés, le traitement de la période Covid en analyse de sensibilité, le niveau de référence, les 24 modèles issus de 8 départements et 3 polluants, les modèles à exposition linéaire utilisés pour les multiplicateurs pour 10 µg/m³, et la méta-analyse avec metafor::rma (REML, correction de Knapp et Hartung), le test de Cochran Q, la statistique I au carré et la méta-analyse multivariée des courbes.
- [ ] La section Méthodes ML décrit la tâche de prévision à une semaine et sa cible log(taux + 1), la séparation temporelle entre 2021 à 2024 pour l'entraînement et 2025 à 2026 pour le test (environ 67 % et 33 %), les références de comparaison que sont la prévision naïve et le modèle linéaire généralisé, la régression XGBoost avec les retards autorégressifs, l'optimisation par recherche sur grille avec des découpages temporels sur les semaines, la validation spatio-temporelle en laissant un département de côté (LODO), la régression par quantiles Q5, Q50 et Q95, la prédiction conforme avec un jeu de calibration temporel, l'explicateur SHAP TreeExplainer, et les métriques MAE, RMSE, R carré et MAPE.
- [ ] La section Résultats synthèse présente le tableau des multiplicateurs poolés pour PM2.5, NO2 et O3 pour 10 µg/m³ avec leur intervalle de confiance à 95 %, les performances XGBoost avec la MAE de test, la RMSE et le R carré lus dans models/xgboost_final_metrics.csv ainsi que l'amélioration en pourcentage par rapport aux références, la couverture de l'intervalle à 90 % lue dans models/xgboost_quantiles_metrics.csv et models/uncertainty_comparison.csv, les 5 variables SHAP les plus importantes et la MAE de la validation spatiale comparée à celle de la validation temporelle.
- [ ] La section Limitations traite l'usage de taux pour 100 000 passages dont le dénominateur est l'activité des urgences toutes causes, la maille hebdomadaire qui fait perdre la variabilité quotidienne et rend ambigu l'ordre entre exposition et passage au sein d'une même semaine, le biais écologique du niveau départemental, l'usage d'une incidence régionale des infections respiratoires répliquée sur les départements, l'absence de données individuelles sur les comorbidités, l'âge et le tabac, le caractère atypique de la période Covid de 2021 (2020 n'étant pas couverte par les données), l'incertitude de la généralisation hors Île-de-France et le caractère statistique et non causal du modèle d'apprentissage automatique et de ses valeurs SHAP.
- [ ] La section Références cite au moins 20 sources au format APA ou Vancouver, dont les articles de Gasparrini sur dlnm et sur la méta-analyse multivariée, les rapports de Santé publique France sur la pollution et la santé, Atkinson pour les méta-analyses, les lignes directrices de l'Organisation mondiale de la santé et de l'Agence européenne pour l'environnement, Chen 2016 pour XGBoost, Lundberg 2017 pour SHAP, la documentation de MAPIE sur la prédiction conforme et les documentations de pandas et scikit-learn.
- [ ] Les paramètres décrits dans le document (degrés de liberté, degré du polynôme de retard, découpage temporel) sont identiques à ceux de config/config.yaml, ce que vérifie une relecture croisée.

**Comment vérifier**

1. Vérifier la présence des 9 sections avec grep.
2. Compter les équations en LaTeX et observer au moins 5 équations.
3. Comparer les paramètres du DLNM et le découpage temporel décrits dans le document avec ceux de config/config.yaml et observer qu'ils sont identiques.
4. Compter les mentions de Gasparrini, SPF, PSAS, XGBoost et SHAP et observer au moins 10 références.
5. Comparer les valeurs du tableau de résultats avec celles des fichiers de métriques et observer qu'elles sont identiques.

```bash
grep -E "^## " docs/methodologie.md
grep -c -E "(\\$|\\[)" docs/methodologie.md
grep -E "argvar_df|arglag_degree|time_df_per_year" config/config.yaml
grep -E "(Gasparrini|SPF|PSAS|XGBoost|SHAP)" docs/methodologie.md | wc -l
```

**Hors périmètre :** Ce ticket ne réalise pas de nouvelle analyse et ne réentraîne aucun modèle. Il synthétise les résultats déjà produits par les tickets PULMO-034 et PULMO-042.

**Révisions :**

- Révision du 10/12/2026 : le document décrivait une autre méthode que les tickets (polynôme de degré 2 contre 4, découpage 80/20, « jour de la semaine » sans objet en données hebdomadaires, variable de pression jamais téléchargée) ; il reprend désormais la méthode corrigée et vérifie la cohérence avec config.yaml ; ajout du pollen, de la tâche de prévision et de limites supplémentaires.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

## Epic 18-Deploy

### PULMO-064 · Préparation du dépôt pour l'hébergement gratuit sur Streamlit Community Cloud

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M7c
- **Dépendances :** PULMO-052 (Structure de l'application Streamlit avec navigation multipages), PULMO-078 (Couche de services Python partagée pour la prédiction, les données et l'explication)

**Contexte**

Le projet n'a pas de budget pour un serveur. L'application sera donc hébergée gratuitement sur Streamlit Community Cloud, qui déploie une application Streamlit directement depuis un dépôt GitHub. Ce service gratuit impose des limites dont le projet doit tenir compte : environ 1 Go de mémoire par application (la valeur affichée a varié, jusqu'à 2,7 Go selon les comptes), mise en veille après une période sans visite, une seule application privée (les applications publiques sont illimitées), pas de nom de domaine personnalisé et des serveurs situés aux États-Unis. L'application lit tout depuis le dépôt : il n'y a ni API séparée, ni base de données externe. Les modèles et la base DuckDB, petits, doivent donc être présents dans le dépôt, alors que le fichier .gitignore du ticket PULMO-001 les exclut.

**Objectif**

Rendre le dépôt déployable tel quel sur Streamlit Community Cloud : dépendances, version de Python, artefacts de modèles et de données versionnés, configuration et budget de mémoire.

**Tâches**

- Créer un fichier requirements-app.txt limité aux dépendances de l'application (streamlit, pandas, duckdb, xgboost, shap, plotly, folium, streamlit-folium, pyyaml), sans les outils d'ingestion, de test ni de développement, pour réduire le temps d'installation et la mémoire, et le déclarer comme fichier de dépendances de l'application.
- Créer le dossier artifacts/ et une exception dans .gitignore pour versionner uniquement les fichiers nécessaires à l'application : modèle principal, trois modèles de quantiles, explicateur SHAP, métadonnées, base DuckDB et contours des départements.
- Écrire scripts/build_artifacts.py qui copie ces fichiers depuis models/ et data/ vers artifacts/, vérifie la taille de chacun et échoue si un fichier dépasse 50 Mo (GitHub refuse les fichiers de plus de 100 Mo).
- Faire lire à la couche de services (ticket PULMO-078) les fichiers depuis artifacts/ par défaut, le chemin étant configurable.
- Créer le fichier .streamlit/config.toml à la racine du dépôt (Streamlit Community Cloud ne lit que celui-là) avec le thème de l'application et headless = true.
- Vérifier que l'application démarre en local avec uniquement requirements-app.txt dans un environnement neuf, et mesurer sa mémoire.
- Rédiger docs/deploy/hebergement_gratuit.md qui décrit le choix de Streamlit Community Cloud, ses limites et les alternatives envisagées.

**Critères de validation**

- [ ] Le fichier requirements-app.txt contient au plus 15 dépendances épinglées et l'installation dans un environnement Python 3.11 neuf se termine sans erreur.
- [ ] Le dossier artifacts/ est versionné et contient les modèles, l'explicateur, les métadonnées, la base pulmoai.duckdb et le geojson des départements, chaque fichier pesant moins de 50 Mo et l'ensemble moins de 200 Mo, ce que vérifie scripts/build_artifacts.py.
- [ ] Le fichier .gitignore continue d'exclure les données brutes, les environnements virtuels et les secrets, et seul artifacts/ fait exception.
- [ ] Le fichier .streamlit/config.toml existe à la racine du dépôt.
- [ ] La commande streamlit run src/frontend/app.py démarre dans un environnement installé uniquement avec requirements-app.txt, et la mémoire résidente de l'application après l'ouverture des quatre pages est inférieure à 800 Mo, valeur consignée dans docs/deploy/budget_memoire.md.
- [ ] Le document docs/deploy/hebergement_gratuit.md présente Streamlit Community Cloud, ses limites (mémoire, mise en veille, une seule application privée, absence de domaine personnalisé, hébergement aux États-Unis), les raisons d'écarter un serveur payant et les autres options gratuites étudiées.

**Comment vérifier**

1. Créer un environnement neuf, installer requirements-app.txt et lancer l'application.
2. Exécuter scripts/build_artifacts.py et observer la liste des fichiers avec leur taille.
3. Vérifier avec git ls-files que artifacts/ est versionné et que data/raw ne l'est pas.
4. Mesurer la mémoire de l'application après avoir ouvert les quatre pages.

```bash
python3.11 -m venv /tmp/venv-app && /tmp/venv-app/bin/pip install -r requirements-app.txt
python scripts/build_artifacts.py
git ls-files artifacts/ && git ls-files data/raw | wc -l
/tmp/venv-app/bin/streamlit run src/frontend/app.py --server.headless true
```

**Hors périmètre :** Ce ticket ne réalise pas la mise en ligne elle-même, traitée par le ticket PULMO-065, ni la mise à jour automatique des données.

**Révisions :**

- Révision du 10/12/2026 (2) : le projet n'a pas de budget ; le serveur privé virtuel payant est abandonné au profit de Streamlit Community Cloud, gratuit. Le ticket prépare désormais le dépôt (dépendances allégées, artefacts versionnés, budget mémoire) au lieu de configurer un serveur.

---

### PULMO-065 · Mise en ligne gratuite de l'application sur Streamlit Community Cloud

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M7c
- **Dépendances :** PULMO-053 (Page d'accueil avec description et avertissements), PULMO-054 (Carte interactive du risque par département d'Île-de-France), PULMO-055 (Graphiques d'évolution temporelle des taux observés et prédits), PULMO-056 (Page d'explicabilité avec valeurs SHAP et graphique en cascade), PULMO-064 (Préparation du dépôt pour l'hébergement gratuit sur Streamlit Community Cloud)

**Contexte**

Une fois le dépôt préparé (ticket PULMO-064), l'application peut être mise en ligne gratuitement sur Streamlit Community Cloud en la connectant au dépôt GitHub. Le service fournit une adresse en .streamlit.app avec HTTPS, sans nom de domaine à acheter ni certificat à gérer. Le dépôt étant privé, l'application compte comme l'unique application privée autorisée par l'offre gratuite ; si le dépôt devient public, l'application peut être publique. Une application sans visite est mise en veille et redémarre en quelques dizaines de secondes à la visite suivante, ce qui est acceptable pour un outil de recherche.

**Objectif**

Mettre en ligne PulmoAI sur Streamlit Community Cloud, vérifier son fonctionnement de bout en bout et documenter la procédure.

**Tâches**

- Créer un compte Streamlit Community Cloud en se connectant avec le compte GitHub et autoriser l'accès au dépôt.
- Créer l'application depuis le dépôt, branche main, fichier principal src/frontend/app.py, avec Python 3.11 choisi dans les paramètres avancés et requirements-app.txt comme fichier de dépendances.
- Choisir une adresse lisible, par exemple pulmoai.streamlit.app, si elle est disponible.
- Renseigner dans les secrets de l'application, s'il y en a, les seules valeurs nécessaires à l'exécution, jamais dans le dépôt.
- Régler la visibilité : application privée partagée avec une liste d'adresses de courriel tant que le dépôt est privé, ou publique si le dépôt devient public.
- Vérifier les quatre pages et les journaux de l'application.
- Rédiger docs/deploy/mise_en_ligne.md.

**Critères de validation**

- [ ] L'application est accessible en HTTPS à une adresse en .streamlit.app, notée dans le README et dans docs/deploy/mise_en_ligne.md.
- [ ] Les quatre pages Accueil, Carte risque, Évolution temporelle et Explicabilité SHAP s'affichent sans erreur en ligne, et une prédiction pour Paris sur une semaine du jeu de test est identique à celle obtenue en local.
- [ ] Le chargement d'une page, application déjà réveillée, prend moins de 5 secondes, et le temps de réveil après mise en veille est mesuré et documenté.
- [ ] Aucun secret ni jeton n'est présent dans le dépôt, et les éventuels secrets sont saisis dans les paramètres de l'application.
- [ ] Les journaux de l'application, consultables depuis le menu Manage app, ne montrent ni erreur ni dépassement de mémoire après l'ouverture des quatre pages.
- [ ] Le fichier docs/deploy/mise_en_ligne.md décrit la création de l'application, les paramètres choisis, la gestion de la visibilité et des invités, le redémarrage manuel, la lecture des journaux et le dépannage des erreurs d'installation et de dépassement de mémoire.

**Comment vérifier**

1. Ouvrir l'adresse de l'application dans un navigateur et parcourir les quatre pages.
2. Comparer une prédiction en ligne et en local pour le même département et la même semaine.
3. Ouvrir Manage app puis les journaux et vérifier l'absence d'erreur.
4. Revenir après plusieurs heures sans visite et mesurer le temps de réveil.

```bash
curl -sI https://pulmoai.streamlit.app | head -1
python -c "from src.services.prediction import predict; print(predict(75, '2025-W10'))"
git grep -nE "(api[_-]?key|token|password)\s*=" || echo "aucun secret dans le dépôt"
```

**Hors périmètre :** Ce ticket ne couvre ni un nom de domaine personnalisé, impossible sur l'offre gratuite, ni la mise à jour automatique des données, ni une API publique, reportée après le produit minimal viable.

**Révisions :**

- Révision du 10/12/2026 (2) : le déploiement sur serveur payant (Uvicorn, Nginx, Certbot, nom de domaine) est remplacé par une mise en ligne gratuite sur Streamlit Community Cloud, avec une adresse en .streamlit.app et HTTPS inclus.

---

### PULMO-066 · Déploiement continu gratuit : branche deploy mise à jour par GitHub Actions après réussite des tests

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M7c
- **Dépendances :** PULMO-004 (Mise en place de l'intégration continue GitHub Actions pour Python et R), PULMO-065 (Mise en ligne gratuite de l'application sur Streamlit Community Cloud)

**Contexte**

Streamlit Community Cloud redéploie automatiquement l'application à chaque envoi sur la branche qu'elle suit. Si elle suivait main, une modification cassée serait mise en ligne avant même la fin des tests. Sur un dépôt privé avec l'offre GitHub gratuite, les règles de protection de branche, qui empêcheraient de fusionner sans tests verts, ne sont pas disponibles. La solution gratuite consiste à faire suivre à l'application une branche deploy, que seul un workflow GitHub Actions met à jour, et seulement quand l'intégration continue a réussi sur main. Les minutes de GitHub Actions sont gratuites et illimitées pour un dépôt public ; pour un dépôt privé, l'offre gratuite en inclut 2000 par mois, ce qui impose de garder les workflows courts.

**Objectif**

Créer le workflow .github/workflows/deploy.yml qui, après la réussite de l'intégration continue sur main, teste le démarrage de l'application puis avance la branche deploy, suivie par Streamlit Community Cloud.

**Tâches**

- Créer la branche deploy à partir de main, et régler l'application Streamlit Community Cloud du ticket PULMO-065 pour qu'elle suive deploy au lieu de main.
- Créer .github/workflows/deploy.yml déclenché par un envoi sur main, avec un travail test qui appelle ci.yml grâce à son déclencheur workflow_call (ticket PULMO-004).
- Ajouter un travail smoke, dépendant de test, qui installe requirements-app.txt et exécute un test de fumée de l'application avec streamlit.testing.v1.AppTest : chaque page se charge sans exception à partir des fichiers de artifacts/.
- Ajouter un travail promote, dépendant de smoke, avec la permission contents: write, qui pousse le commit testé sur la branche deploy en avance rapide (git push origin HEAD:deploy), sans forcer.
- Mettre en cache les dépendances Python et R (actions/setup-python avec cache pip, cache de renv) pour réduire les minutes consommées, et mesurer la durée moyenne d'une exécution.
- Rédiger docs/deploy/deploiement_continu.md avec la procédure de dépannage et de retour arrière.

**Critères de validation**

- [ ] L'application Streamlit Community Cloud suit la branche deploy, ce que montrent ses paramètres et la documentation.
- [ ] Le fichier .github/workflows/deploy.yml est déclenché par un envoi sur main et enchaîne les travaux test (uses: ./.github/workflows/ci.yml), smoke et promote, chacun dépendant du précédent avec needs.
- [ ] Le test de fumée tests/test_app_smoke.py utilise AppTest pour charger les quatre pages et vérifie qu'aucune exception n'est levée, sans accès réseau.
- [ ] Le travail promote n'utilise que le jeton GITHUB_TOKEN fourni par GitHub, avec permissions: contents: write, et pousse sans option --force ; un échec de test ou du test de fumée laisse la branche deploy inchangée, ce que montre une exécution volontairement en échec.
- [ ] La durée moyenne d'une exécution complète est mesurée et documentée, avec un objectif de moins de 15 minutes, et le document estime la consommation mensuelle de minutes par rapport aux 2000 minutes gratuites d'un dépôt privé.
- [ ] Le fichier docs/deploy/deploiement_continu.md décrit le principe des deux branches, les étapes du workflow, le dépannage d'un échec de tests ou du test de fumée, et le retour arrière, qui consiste à pousser un commit antérieur sur deploy avec git push origin <commit>:deploy --force-with-lease, seule exception documentée à la règle de non-forçage.
- [ ] Un envoi de test sur main déclenche le workflow, les trois travaux réussissent, la branche deploy avance et l'application en ligne affiche la nouvelle version.

**Comment vérifier**

1. Ouvrir deploy.yml et vérifier l'enchaînement test, smoke et promote.
2. Consulter la dernière exécution avec gh run list et observer qu'elle a réussi.
3. Vérifier que la branche deploy pointe sur le dernier commit de main qui a passé les tests.
4. Pousser sur une branche de test un commit qui casse un test, ouvrir une demande de fusion et vérifier qu'il n'atteint pas deploy.

```bash
grep -E "(on:|push|uses: ./.github/workflows/ci.yml|needs:|contents: write|HEAD:deploy)" .github/workflows/deploy.yml
gh run list --workflow=deploy.yml --limit 5
git fetch origin && git log -1 --oneline origin/deploy && git log -1 --oneline origin/main
pytest tests/test_app_smoke.py -v
```

**Hors périmètre :** Ce ticket ne couvre ni plusieurs environnements, ni des notifications par Slack ou par courriel, ni la mise à jour automatique des données, qui pourra faire l'objet d'un workflow programmé après le produit minimal viable.

**Révisions :**

- Révision du 10/12/2026 (2) : plus de serveur, donc plus de SSH, de sudoers ni de Release de modèles ; Streamlit Community Cloud redéploie lui-même, et une branche deploy mise à jour uniquement après des tests verts remplace la protection de branche, indisponible sur un dépôt privé gratuit.

---

## Epic 19-Monitor

### PULMO-067 · Surveillance gratuite de la disponibilité et suivi des journaux de l'application

- **Estimation :** S
- **Priorité :** MVP
- **Jalon :** M7c
- **Dépendances :** PULMO-065 (Mise en ligne gratuite de l'application sur Streamlit Community Cloud)

**Contexte**

Sur Streamlit Community Cloud, il n'y a pas de serveur à administrer : les journaux de l'application se consultent dans le menu Manage app, et leur rétention est gérée par le service. Il reste à savoir si l'application est en ligne. Un service de surveillance gratuit, comme UptimeRobot, peut interroger l'adresse de l'application et envoyer un courriel en cas d'indisponibilité. Deux limites sont à connaître : une application privée renvoie vers une page de connexion, ce qui ne permet de vérifier que la disponibilité du service et non celle de l'application elle-même ; et une application mise en veille faute de visites n'est pas en panne. Le test de fumée du ticket PULMO-066 vérifie déjà que chaque version déployée démarre.

**Objectif**

Mettre en place une surveillance gratuite de la disponibilité avec alerte par courriel, définir comment lire les journaux de l'application et documenter l'ensemble.

**Tâches**

- Créer un compte gratuit UptimeRobot (ou un équivalent gratuit) et un moniteur HTTPS sur l'adresse de l'application, interrogé toutes les 5 minutes.
- Si l'application est publique, ajouter une vérification de contenu sur un texte présent dans la page ; si elle est privée, se limiter au code de réponse et le documenter.
- Configurer les alertes par courriel vers l'adresse de l'administrateur après 2 échecs consécutifs.
- Tester l'alerte en redémarrant ou en mettant en pause l'application depuis Manage app.
- Faire écrire à l'application des messages de journal structurés (niveau, page, durée de calcul, erreurs) avec le module logging, visibles dans les journaux de Streamlit Community Cloud, sans aucune donnée personnelle.
- Rédiger docs/deploy/surveillance.md.

**Critères de validation**

- [ ] Un moniteur HTTPS gratuit interroge l'adresse de l'application toutes les 5 minutes, et son type de vérification (code de réponse ou contenu) est adapté à la visibilité de l'application et documenté.
- [ ] Les alertes sont envoyées par courriel à l'adresse de l'administrateur après 2 échecs consécutifs, et un test d'alerte a été réalisé et noté dans la documentation avec sa date.
- [ ] L'application écrit des messages de journal structurés avec la page, la durée des calculs et les erreurs, visibles dans Manage app, et ces messages ne contiennent aucune donnée personnelle.
- [ ] Seules des offres gratuites sont utilisées pour la surveillance et les alertes, ce que confirme la documentation, sans carte bancaire enregistrée.
- [ ] Le fichier docs/deploy/surveillance.md décrit le moniteur, les alertes, la différence entre mise en veille et panne, la lecture des journaux dans Manage app, le redémarrage de l'application et le dépannage d'alertes non reçues.

**Comment vérifier**

1. Ouvrir le tableau de bord d'UptimeRobot et observer le moniteur actif.
2. Mettre l'application en pause, attendre l'alerte par courriel, puis la relancer.
3. Ouvrir une page de l'application et observer le message de journal correspondant dans Manage app.

```bash
curl -sI https://pulmoai.streamlit.app | head -1
grep -rn "logging.getLogger" src/frontend | head
```

**Hors périmètre :** Ce ticket ne couvre pas les métriques détaillées ni les tableaux de bord avec Grafana (ticket PULMO-068, après le produit minimal viable).

**Révisions :**

- Révision du 10/12/2026 (2) : plus de serveur, donc plus de journald ni de logrotate ; la surveillance repose sur un moniteur gratuit et sur les journaux fournis par Streamlit Community Cloud.
- Révision du 10/12/2026 (3) : ajout d'un critère sur la gratuité des outils de surveillance.

---

### PULMO-068 · Suivi gratuit de l'usage et de la disponibilité de l'application

- **Estimation :** S
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-067 (Surveillance gratuite de la disponibilité et suivi des journaux de l'application)

**Contexte**

Après le produit minimal viable, il devient utile de savoir combien de personnes utilisent l'application, quelles pages elles consultent et si le service reste disponible. Le projet n'ayant pas de budget, Prometheus et Grafana, qui demandent un serveur, ne sont pas retenus. Streamlit Community Cloud fournit pour chaque application des statistiques de consultation dans ses paramètres, UptimeRobot (ticket PULMO-067) mesure la disponibilité, et l'application écrit déjà des journaux structurés. Ce ticket assemble ces sources gratuites en un rapport mensuel produit automatiquement par GitHub Actions. Ce ticket est reporté après le produit minimal viable.

**Objectif**

Produire chaque mois, sans service payant, un rapport d'usage et de disponibilité de l'application, et définir des seuils d'alerte simples.

**Tâches**

- Relever dans les paramètres de l'application sur Streamlit Community Cloud les statistiques de consultation disponibles (nombre de visiteurs et de consultations), et documenter ce qu'elles mesurent.
- Créer une clé d'accès en lecture seule à l'API d'UptimeRobot et l'enregistrer dans les secrets du dépôt GitHub (UPTIMEROBOT_API_KEY), jamais dans le dépôt.
- Écrire scripts/monthly_report.py qui interroge l'API d'UptimeRobot pour obtenir le taux de disponibilité et les incidents du mois, et produit docs/monitoring/rapport_AAAA_MM.md.
- Créer le workflow .github/workflows/monthly_report.yml, programmé une fois par mois, qui exécute le script et ouvre une demande de fusion avec le rapport, en restant très en dessous du quota gratuit de minutes.
- Définir dans docs/monitoring/seuils.md des seuils simples : disponibilité inférieure à 99 % sur le mois, plus de 3 incidents, et redémarrages pour dépassement de mémoire visibles dans les journaux.
- Documenter dans docs/monitoring/README.md la marche à suivre si l'API FastAPI est un jour hébergée (instrumentation avec prometheus-fastapi-instrumentator et offre gratuite d'un service de métriques hébergé), sans la mettre en œuvre.

**Critères de validation**

- [ ] Le script scripts/monthly_report.py interroge l'API d'UptimeRobot avec la clé lue dans une variable d'environnement et produit un rapport Markdown avec le taux de disponibilité du mois, la liste des incidents et leur durée.
- [ ] Le workflow .github/workflows/monthly_report.yml est programmé avec un déclencheur schedule mensuel et workflow_dispatch, dure moins de 2 minutes et ouvre une demande de fusion contenant le rapport.
- [ ] Aucun secret n'est présent dans le dépôt, la clé d'UptimeRobot étant fournie par les secrets GitHub.
- [ ] Le fichier docs/monitoring/seuils.md définit les seuils et l'action à mener pour chacun.
- [ ] Le fichier docs/monitoring/README.md décrit les sources utilisées (statistiques de Streamlit Community Cloud, UptimeRobot, journaux de l'application), leurs limites, et la piste de métriques détaillées si l'API est hébergée plus tard.
- [ ] Les tests tests/test_monthly_report.py simulent l'API d'UptimeRobot et vérifient la production du rapport.

**Comment vérifier**

1. Lancer le workflow manuellement avec workflow_dispatch et vérifier qu'une demande de fusion avec le rapport est ouverte.
2. Ouvrir le rapport et vérifier le taux de disponibilité et la liste des incidents.
3. Vérifier qu'aucune clé n'apparaît dans le dépôt.
4. Lancer les tests du script.

```bash
gh workflow run monthly_report.yml
gh run list --workflow=monthly_report.yml --limit 1
git grep -n "UPTIMEROBOT_API_KEY=" || echo "aucune clé dans le dépôt"
pytest tests/test_monthly_report.py -v
```

**Hors périmètre :** Ce ticket ne couvre ni Prometheus, ni Grafana, ni aucun serveur ou service payant, ni le suivi individuel des utilisateurs.

**Révisions :**

- Révision du 10/12/2026 : Prometheus et Grafana demandaient un serveur payant ; le suivi repose désormais sur des sources gratuites (statistiques de Streamlit Community Cloud, API d'UptimeRobot, journaux) assemblées par un workflow GitHub Actions mensuel.

---

## Epic 20-Multi

### PULMO-069 · Ingestion des données de la région Auvergne-Rhône-Alpes

- **Estimation :** L
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-019 (Import des fichiers CSV dans DuckDB)

**Contexte**

Le produit minimal viable couvre uniquement l'Île-de-France. Étendre le projet à une deuxième région permet de vérifier que la méthode se généralise, ce qui est l'une des limites identifiées du projet. La région Auvergne-Rhône-Alpes compte 13 entités départementales (12 départements et la Métropole de Lyon), avec de grandes agglomérations comme Lyon et Grenoble et des territoires ruraux, ce qui offre un contraste intéressant avec l'Île-de-France. Ce ticket est reporté après le produit minimal viable.

**Objectif**

Adapter les scripts d'ingestion, de fusion et de construction des variables pour la région Auvergne-Rhône-Alpes, produire les tables de données correspondantes, contrôler leur qualité et documenter la démarche.

**Tâches**

- Ajouter un paramètre --region aux scripts d'ingestion pour filtrer les départements, la zone couverte par la source de pollution retenue au ticket PULMO-009, la grille météorologique ERA5 et la grille de pollen du ticket PULMO-077.
- Ingérer les données de santé, de pollution, de pollen, de météo, d'infections respiratoires aiguës, de vacances et de population de la région.
- Écrire src/processing/fusion_ara.py pour joindre les 9 tables sur la clé département et semaine, avec les noms de colonnes canoniques du ticket PULMO-016, puis importer le résultat dans DuckDB.
- Construire les variables avec les retards, les retards autorégressifs, les variables cycliques et les moyennes mobiles, comme au ticket PULMO-017.
- Réaliser le contrôle de qualité dans le notebook notebooks/ara_01_qualite.ipynb et le rapport docs/rapports/qualite_ara.md.
- Rédiger la documentation data/README_ara.md.

**Critères de validation**

- [ ] Les scripts src/ingestion/fetch_oscour.py, fetch_atmo.py, fetch_era5.py et fetch_pollen.py acceptent --region ARA, avec les départements 01, 03, 07, 15, 26, 38, 42, 43, 63, 69, 73 et 74 et la Métropole de Lyon sous le code utilisé par Odissé (à vérifier, par exemple 69M), et une grille météorologique étendue de 44 à 47 degrés de latitude nord et de 2 à 7,5 degrés de longitude est.
- [ ] Les fichiers data/raw/oscour_ara.csv d'environ 4000 lignes, soit 13 entités par environ 309 semaines (2021-W01 à la dernière semaine publiée), pollution_ara.csv, pollen_ara.csv et meteo_ara.csv sont produits, ainsi que l'incidence régionale des infections respiratoires aiguës d'Auvergne-Rhône-Alpes du réseau Sentinelles (et non un substitut d'une autre région), le calendrier des vacances (toute la région est en zone A, la variable ne varie donc que dans le temps) et la population des départements de l'INSEE.
- [ ] Le script src/processing/fusion_ara.py joint les 9 tables sur la clé département et semaine, produit features_ara.csv d'environ 4700 lignes et d'au moins 50 colonnes avec les noms canoniques, et importe les données dans data/duckdb/pulmoai_ara.duckdb ou dans une table features_ara de la base principale pulmoai.duckdb.
- [ ] Les variables sont construites avec les retards de 0 à 4 semaines pour la pollution et la météo, les retards autorégressifs du taux, les variables cycliques et les moyennes mobiles, comme pour l'Île-de-France.
- [ ] Le notebook notebooks/ara_01_qualite.ipynb réalise l'analyse exploratoire et rapporte la part de valeurs manquantes, la part de valeurs aberrantes et la couverture des départements, avec pour objectifs moins de 5 %, moins de 1 % et au moins 90 %, et le rapport docs/rapports/qualite_ara.md est rédigé.
- [ ] Le fichier data/README_ara.md décrit les départements, les sources de données, les particularités comme les densités urbaines de Lyon et Grenoble face aux départements ruraux comme le Cantal, la volumétrie et les instructions d'ingestion avec python src/ingestion/fetch_oscour.py --region ARA.

**Comment vérifier**

1. Compter les lignes de data/raw/oscour_ara.csv et de data/features/features_ara.csv et observer entre 4500 et 5000 lignes.
2. Interroger DuckDB pour compter les départements distincts de la table features_ara et observer 13.
3. Vérifier que features_ara.csv contient les colonnes canoniques du ticket PULMO-016.
4. Exécuter le notebook de qualité avec nbconvert et observer qu'il se termine sans erreur.

```bash
wc -l data/raw/oscour_ara.csv
wc -l data/features/features_ara.csv
duckdb data/duckdb/pulmoai.duckdb "SELECT COUNT(DISTINCT departement) FROM features_ara"
python -c 'import pandas as pd; df=pd.read_csv("data/features/features_ara.csv"); assert {"taux_asthme","pm25_mean","ferie","taux_asthme_lag1"}<=set(df.columns)'
jupyter nbconvert --execute --to notebook notebooks/ara_01_qualite.ipynb
```

**Hors périmètre :** Ce ticket ne couvre pas la modélisation DLNM ni l'entraînement de modèles sur la nouvelle région, qui sont traités par d'autres tickets après le produit minimal viable.

**Révisions :**

- Révision du 10/12/2026 : noms de scripts alignés sur ceux du produit minimal viable (fetch_atmo.py, fetch_era5.py au lieu de fetch_pollution.py, fetch_meteo.py) ; ajout du pollen et des retards autorégressifs ; incidence Sentinelles propre à la région au lieu d'un substitut francilien ; toute la région est en zone A ; 9 tables et noms canoniques.
- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

### PULMO-070 · Entraînement de modèles multi-régions Île-de-France et Auvergne-Rhône-Alpes

- **Estimation :** L
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-069 (Ingestion des données de la région Auvergne-Rhône-Alpes)

**Contexte**

Une fois les données d'Auvergne-Rhône-Alpes disponibles, on peut se demander si un modèle unique entraîné sur deux régions prédit aussi bien qu'un modèle propre à chaque région. L'hypothèse de départ est qu'un modèle commun peut légèrement dégrader la précision en Île-de-France, ou au contraire l'améliorer par transfert d'information, et cette hypothèse doit être testée sans présupposer le résultat. La validation en laissant un département de côté (LODO) mesure la capacité du modèle à prédire un département qu'il n'a jamais vu. Ce ticket est reporté après le produit minimal viable.

**Objectif**

Entraîner un modèle XGBoost sur les 21 départements des deux régions, le valider par la méthode LODO, le comparer aux modèles mono-régions, analyser l'importance de la variable région avec SHAP et documenter la stratégie retenue.

**Tâches**

- Fusionner les jeux de données des deux régions et ajouter les variables region et densite_urbaine.
- Entraîner le modèle XGBoost multi-régions avec optimisation GridSearch et TimeSeriesSplit.
- Réaliser la validation LODO sur 21 plis départementaux et calculer l'erreur absolue moyenne par département.
- Comparer les performances du modèle multi-régions avec celles du modèle d'Île-de-France seule du ticket PULMO-038.
- Calculer les valeurs SHAP et analyser l'importance de la variable région.
- Décider et documenter la stratégie, modèle unique ou modèles séparés, puis rédiger docs/multi_regions_model.md.

**Critères de validation**

- [ ] Le fichier data/features/features_multi.csv contient environ 6400 lignes, soit 2440 pour l'Île-de-France et environ 3970 pour Auvergne-Rhône-Alpes (13 entités sur environ 305 semaines), avec les colonnes region valant IDF ou ARA et densite_urbaine valant urbain_dense, periurbain ou rural, calculées à partir de la densité de population par kilomètre carré.
- [ ] Le script src/models/train_xgboost_multi.py entraîne le modèle sur features_multi.csv avec des hyperparamètres optimisés par GridSearch et TimeSeriesSplit, inclut les variables region et densite_urbaine et sauvegarde models/xgboost_multi_v1.pkl.
- [ ] Le script src/models/validate_spatial_multi.py réalise la validation LODO sur 21 départements, soit 8 d'Île-de-France et 13 d'Auvergne-Rhône-Alpes, et produit l'erreur absolue moyenne par département dans models/spatial_cv_multi_metrics_by_fold.csv ainsi que l'erreur moyenne agrégée par région.
- [ ] Le rapport compare l'erreur absolue moyenne de l'Île-de-France avec le modèle multi-régions à celle du modèle d'Île-de-France seule, et l'écart relatif est rapporté tel que mesuré, qu'il s'agisse d'une dégradation ou d'une amélioration.
- [ ] Les valeurs SHAP sont calculées, le rang d'importance de la variable region est rapporté, et un graphique de dépendance de region contre les valeurs SHAP est produit afin d'examiner si les schémas diffèrent entre Île-de-France et Auvergne-Rhône-Alpes.
- [ ] Quand l'écart d'erreur absolue moyenne entre les deux régions dépasse 30 %, deux modèles séparés ou une calibration par région sont entraînés, et la décision prise est documentée dans logs/multi_region_strategy.log.
- [ ] Le fichier docs/multi_regions_model.md compte au moins 70 lignes et décrit la fusion des jeux de données, les variables de région et de densité, l'entraînement, les résultats LODO en tableau, la comparaison des modèles mono-région et multi-régions, l'importance SHAP de la région, la recommandation entre modèle unique et modèles séparés, et les limites de la généralisation aux autres régions françaises.

**Comment vérifier**

1. Compter les lignes de features_multi.csv et observer entre 7600 et 8000 lignes.
2. Charger le fichier avec pandas, afficher le nombre de lignes par région et vérifier que la colonne region existe.
3. Vérifier que models/xgboost_multi_v1.pkl existe.
4. Compter les lignes du fichier de métriques par pli et observer 22 lignes, soit l'en-tête et 21 plis.
5. Compter les lignes de docs/multi_regions_model.md et observer au moins 70 lignes.

```bash
wc -l data/features/features_multi.csv
python -c "import pandas as pd; df = pd.read_csv('data/features/features_multi.csv'); print(df.region.value_counts()); assert 'region' in df.columns"
ls models/xgboost_multi_v1.pkl
wc -l models/spatial_cv_multi_metrics_by_fold.csv
wc -l docs/multi_regions_model.md
```

**Hors périmètre :** Ce ticket ne couvre pas l'ingestion des données de la seconde région, traitée par le ticket PULMO-069, ni le déploiement du modèle multi-régions dans l'interface.

**Révisions :**

- Révision du 12/12/2026 (revue des données réelles, PULMO-020) : Odissé ne publie qu'à partir de 2021-W01 (PULMO-006), la période d'étude va donc de 2021-W01 à la dernière semaine publiée et les nombres de lignes sont recalculés (8 départements × 309 semaines = 2472 lignes pour 2026-W49, 2440 après les retards).

---

## Epic 21-Publi

### PULMO-071 · Rédaction d'un article scientifique pour une revue à comité de lecture

- **Estimation :** L
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-066 (Déploiement continu gratuit : branche deploy mise à jour par GitHub Actions après réussite des tests)

**Contexte**

La publication dans une revue à comité de lecture est la forme de validation la plus solide d'un travail scientifique, car des experts indépendants en relisent la méthode et les conclusions. PulmoAI combine une analyse statistique des effets retardés de la pollution et un modèle prédictif, et peut intéresser les revues d'épidémiologie environnementale et de médecine respiratoire. Le manuscrit suit le plan IMRaD, c'est à dire Introduction, Méthodes, Résultats et Discussion. Ce ticket est reporté après le produit minimal viable.

**Objectif**

Rédiger un manuscrit complet d'au moins 6000 mots au format LaTeX d'une revue visée, avec figures, tableaux et références, puis préparer et suivre la soumission.

**Tâches**

- Choisir la revue cible parmi Environmental Health Perspectives, European Respiratory Journal ou équivalent et récupérer son modèle LaTeX.
- Rédiger l'introduction et les méthodes du manuscrit.
- Rédiger les résultats à partir des sorties des modèles DLNM et d'apprentissage automatique.
- Rédiger la discussion avec la comparaison à la littérature, les limites et les perspectives.
- Produire les figures et les tableaux de qualité publication.
- Rassembler les références et préparer la lettre d'accompagnement et les documents complémentaires.
- Soumettre le manuscrit sur la plateforme OJS de la revue et documenter le suivi.

**Critères de validation**

- [ ] Le manuscrit papers/pulmoai_manuscript.tex utilise le modèle de la revue Environmental Health Perspectives ou de l'European Respiratory Journal, compte au moins 6000 mots mesurés avec pdftotext puis wc -w, suit la structure IMRaD complète et contient les affiliations des auteurs, les remerciements, la déclaration de financement et la déclaration de disponibilité des données qui renvoie au dépôt GitHub et aux données ouvertes de Santé publique France et d'Atmo.
- [ ] L'introduction présente le contexte épidémiologique de la pollution et de l'asthme en France et en Europe, les lacunes de la littérature sur la maille géographique fine en Île-de-France, l'approche hybride qui associe un modèle causal DLNM et un modèle prédictif d'apprentissage automatique, et l'usage de données ouvertes en taux et non en effectifs, puis elle énonce les objectifs de quantifier les associations avec le DLNM, de développer un modèle prédictif XGBoost et de valider sa généralisation entre départements.
- [ ] La section Méthodes décrit en détail les données OSCOUR, Atmo et ERA5, le DLNM avec les équations LaTeX de la base croisée, le contrôle des variables de confusion et la méta-analyse metafor, l'apprentissage automatique avec XGBoost, les références de comparaison, l'optimisation, la validation temporelle et spatiale LODO et SHAP, les métriques utilisées, et l'aspect éthique des données anonymisées et agrégées.
- [ ] La section Résultats rapporte les coefficients DLNM poolés pour PM2.5, NO2 et O3 sous forme de risques relatifs approchés avec leur intervalle de confiance à 95 % en tableaux et en graphiques en forêt, l'hétérogénéité entre départements avec la statistique I au carré et le test de Cochran Q, les performances de XGBoost avec la MAE, le R carré et l'amélioration par rapport aux références, la validation LODO avec la MAE par département, les variables SHAP principales et la couverture de l'intervalle à 90 %.
- [ ] La section Discussion compare les résultats à la littérature de Santé publique France sur les programmes PSAS et EQIS-PA en précisant la cohérence des ordres de grandeur et les différences méthodologiques entre modèle gaussien et modèle de Poisson, interprète l'hétérogénéité entre départements urbains et périurbains, discute la complémentarité du modèle prédictif et du modèle causal, expose les limites que sont les taux non effectifs, la maille hebdomadaire, le biais écologique et la généralisation à l'Île-de-France, et traite les implications pour la santé publique et les perspectives d'extension régionale et de données quotidiennes.
- [ ] Le manuscrit contient au moins 8 figures de qualité publication, au format vectoriel PDF en haute résolution et avec des légendes d'au moins 5 lignes, qui couvrent les courbes exposition-réponse du DLNM, les graphiques en forêt de la méta-analyse, la comparaison des valeurs observées et prédites, le résumé SHAP, la carte choroplèthe d'Île-de-France, l'évolution temporelle et les analyses de sensibilité, ainsi qu'au moins 6 tableaux sur les statistiques descriptives, les coefficients DLNM par département et poolés, les performances de XGBoost en entraînement et en test, la validation LODO, la comparaison des risques relatifs avec la littérature et les 20 variables SHAP les plus importantes.
- [ ] La bibliographie cite au moins 40 sources au format numéroté ou APA selon la revue, dont Gasparrini pour dlnm, Santé publique France pour PSAS et EQIS-PA, les méta-analyses sur la pollution et l'asthme d'Atkinson et d'Orellano, les lignes directrices de l'Organisation mondiale de la santé et de l'Agence européenne pour l'environnement, Chen pour XGBoost, Lundberg pour SHAP, la documentation de MAPIE sur la prédiction conforme, ainsi que les documentations de pandas, scikit-learn et des paquets R.
- [ ] Le dossier de soumission contient la lettre d'accompagnement papers/cover_letter.pdf, le manuscrit au format PDF, les documents complémentaires avec les figures et tableaux supplémentaires, la disponibilité du code sur GitHub et la déclaration de disponibilité des données, la soumission est faite sur la plateforme OJS de la revue, et l'identifiant de soumission est consigné dans papers/submission_tracking.md.

**Comment vérifier**

1. Convertir le PDF en texte avec pdftotext, compter les mots avec wc -w et observer au moins 6000 mots.
2. Lire le nombre de pages avec pdfinfo et observer au moins 20 pages.
3. Lister les images du PDF avec pdfimages et observer au moins 8 figures.
4. Compter les entrées de la bibliographie et observer au moins 40 références.
5. Vérifier que papers/cover_letter.pdf et papers/submission_tracking.md existent.

```bash
pdftotext papers/pulmoai_manuscript.pdf - | wc -w
pdfinfo papers/pulmoai_manuscript.pdf | grep Pages
pdfimages -list papers/pulmoai_manuscript.pdf | wc -l
ls papers/cover_letter.pdf papers/submission_tracking.md
```

**Hors périmètre :** Ce ticket ne couvre pas la réponse détaillée aux relecteurs après la soumission, qui sera traitée selon les retours de la revue, ni les communications de vulgarisation, traitées par le ticket PULMO-072.

---

### PULMO-072 · Communication dans des congrès et sur les réseaux sociaux

- **Estimation :** M
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-065 (Mise en ligne gratuite de l'application sur Streamlit Community Cloud)

**Contexte**

Un projet scientifique ouvert gagne à être présenté à la communauté de la santé publique et de l'épidémiologie environnementale, et expliqué au grand public. Les congrès permettent de recueillir des retours d'experts, tandis que les réseaux sociaux et un article de blog touchent un public plus large. Le projet n'ayant pas de budget, il faut privilégier ce qui est gratuit : la soumission d'un résumé est souvent gratuite, mais l'inscription au congrès, le déplacement et l'impression d'un poster sont payants, d'où la recherche de tarifs réduits, de bourses ou de formats en ligne. Ce ticket est reporté après le produit minimal viable.

**Objectif**

Soumettre des résumés à au moins deux congrès en identifiant les solutions de financement, préparer posters et présentations en cas d'acceptation, publier du contenu de vulgarisation sur les réseaux sociaux et un blog gratuit, et documenter l'ensemble.

**Tâches**

- Pour chaque congrès visé, parmi le congrès de la Société française de santé publique, le congrès de l'European Respiratory Society et celui de l'International Society for Environmental Epidemiology, relever le coût de soumission, le coût d'inscription, les tarifs étudiants ou jeunes chercheurs, les bourses de voyage et l'existence d'une participation en ligne.
- Soumettre au moins 2 résumés, en priorité là où la soumission est gratuite et où une bourse ou une participation en ligne est possible.
- Préparer et exporter un poster scientifique en PDF en cas d'acceptation, en vérifiant si un poster numérique est accepté pour éviter les frais d'impression.
- Préparer une présentation orale chronométrée en cas d'acceptation.
- Rédiger un fil de discussion pour X ou Bluesky d'au moins 10 messages.
- Rédiger un article LinkedIn d'au moins 500 mots.
- Rédiger un article de blog technique d'au moins 1500 mots sur une plateforme gratuite (Medium, dev.to ou le site du ticket PULMO-073).
- Rédiger la documentation docs/communications/README_communications.md.

**Critères de validation**

- [ ] Le fichier docs/communications/congres_couts.md indique pour chaque congrès visé les coûts de soumission et d'inscription, les tarifs réduits, les bourses et l'existence d'une participation en ligne, ainsi que la décision prise.
- [ ] Au moins 2 résumés de congrès sont soumis, chacun de 300 mots au plus avec les parties Background, Methods, Results et Conclusions, dans le respect des dates limites, et le suivi dans docs/communications/congres_submissions.md indique le congrès, la date de soumission, le statut accepté ou refusé, le type poster ou oral et le financement obtenu.
- [ ] Si un résumé est accepté en poster, le poster au format A0 de 84 par 119 centimètres est créé avec un outil gratuit (LibreOffice Impress, beamerposter ou équivalent), il contient l'introduction, les méthodes avec un schéma du flux, les résultats avec figures et tableaux, les conclusions et un code QR vers le dépôt GitHub ou l'application, et il est exporté en PDF d'au moins 300 points par pouce dans docs/communications/.
- [ ] Si un résumé est accepté en présentation orale de 10 à 15 minutes, les diapositives comptent au plus 15 diapositives réparties en 2 d'introduction, 3 de méthodes, 6 de résultats, 3 de discussion et conclusion et les remerciements, la répétition chronométrée dure moins de 15 minutes et le fichier PDF est enregistré dans docs/communications/.
- [ ] Le fil compte au moins 10 messages qui présentent le lancement de PulmoAI, les données OSCOUR, de pollution, de pollen et ERA5, les associations DLNM pour PM2.5 et NO2 telles que mesurées, les performances de XGBoost, l'explicabilité SHAP, l'application publique à son adresse en .streamlit.app et le dépôt GitHub s'il est public, avec des captures d'écran de l'application ou des figures.
- [ ] L'article LinkedIn de format long compte au moins 500 mots, il est vulgarisé et traite du contexte de la pollution et de la santé respiratoire, des objectifs du projet, des résultats clés tels que mesurés, de l'application interactive, de l'ouverture du code et des données et d'un appel à collaboration, avec des images de l'application et les liens vers elle.
- [ ] L'article de blog publié gratuitement compte au moins 1500 mots, il constitue un tutoriel technique sur la construction d'un pipeline d'apprentissage automatique de santé et d'environnement avec les étapes d'ingestion, de traitement, de modèles, de couche de services et d'application, les outils Python, R et Streamlit, l'hébergement gratuit, les difficultés des données ouvertes en taux et non en effectifs, les résultats de PulmoAI et des extraits de code.
- [ ] Le fichier docs/communications/README_communications.md liste les congrès soumis et acceptés, les liens vers les posters et présentations en PDF, les adresses des publications, les statistiques d'engagement, les retours de la communauté et les prochaines étapes avec les soumissions de revues du ticket PULMO-071.

**Comment vérifier**

1. Vérifier que le fichier des coûts, le fichier de suivi des soumissions et, le cas échéant, un poster existent dans docs/communications.
2. Vérifier que les publications renvoient vers l'adresse en .streamlit.app de l'application et non vers un domaine payant.
3. Ouvrir le fil publié, ou la capture d'écran qui en fait foi, et observer au moins 10 messages avec leurs images.

```bash
ls docs/communications/congres_couts.md docs/communications/congres_submissions.md
grep -rn "streamlit.app" docs/communications/ | head
grep -rn "pulmoai.fr" docs/communications/ || echo "aucun domaine payant"
```

**Hors périmètre :** Ce ticket ne couvre pas la rédaction de l'article scientifique, traitée par le ticket PULMO-071, ni la publicité payante ou la gestion de communauté sur la durée.

**Révisions :**

- Révision du 10/12/2026 : liens vers l'application gratuite en .streamlit.app au lieu d'app.pulmoai.fr ; ajout du recensement des coûts des congrès et des solutions de financement, la soumission étant souvent gratuite mais pas l'inscription ; outils et plateformes gratuits ; dépendance au déploiement gratuit (#65).

---

### PULMO-073 · Création du site web de présentation sur GitHub Pages

- **Estimation :** M
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-065 (Mise en ligne gratuite de l'application sur Streamlit Community Cloud)

**Contexte**

Un site vitrine donne au projet une adresse stable et lisible que l'on peut citer dans un article ou un message, et il oriente les visiteurs vers l'application, la documentation et le code. GitHub Pages publie gratuitement un site statique, mais avec l'offre GitHub gratuite il ne le fait que depuis un dépôt public. Le dépôt principal de PulmoAI étant privé, le site sera publié depuis un petit dépôt public dédié, qui ne contient que les pages du site. Aucun nom de domaine n'est acheté : le site garde son adresse gratuite en github.io. Ce ticket est reporté après le produit minimal viable.

**Objectif**

Créer et publier gratuitement un site web statique adaptatif de présentation de PulmoAI sur GitHub Pages, depuis un dépôt public dédié, avec un référencement de base, une mesure d'audience gratuite respectueuse de la vie privée et une documentation de maintenance.

**Tâches**

- Créer dans l'organisation un dépôt public dédié, par exemple God-s-children/pulmoai-site, contenant index.html, style.css et un dossier assets avec les images et le logo, sans aucune donnée ni code du projet principal.
- Publier le site avec GitHub Pages depuis la branche main de ce dépôt, ou par un workflow GitHub Actions de publication.
- Écrire la page d'accueil index.html en HTML5 adaptatif avec Bootstrap 5 ou Tailwind CSS chargé depuis un CDN gratuit et les sept sections prévues.
- Appliquer le design avec la palette, la typographie, les animations et l'adaptation aux écrans mobile, tablette et ordinateur.
- Ajouter les balises meta de référencement et les balises de partage Open Graph.
- Intégrer, si souhaité, une mesure d'audience gratuite et sans cookie, par exemple GoatCounter (gratuit pour un usage non commercial) ou Cloudflare Web Analytics, ce qui évite un bandeau de consentement, ou ne mesurer aucune audience.
- Rédiger la documentation README.md du dépôt du site.

**Critères de validation**

- [ ] Le dépôt public du site existe, ne contient que les fichiers du site, GitHub Pages est activé et l'adresse https://god-s-children.github.io/<nom-du-depot>/ répond.
- [ ] La page index.html est en HTML5 adaptatif et contient la section Hero avec le titre PulmoAI, la phrase Prédiction risque respiratoire pollution Île-de-France et un bouton Accéder à l'application qui pointe vers l'adresse en .streamlit.app du ticket PULMO-065, la section Projet avec le contexte et les objectifs, la section Résultats avec les chiffres clés de MAE, de R carré et de départements, la section Application avec une capture de démonstration, la section Documentation avec les liens vers la documentation publiée, la section Équipe avec les auteurs et leurs affiliations et la section Contact avec un courriel et, si le dépôt principal devient public, ses issues.
- [ ] Le design utilise la palette bleu #0066CC, orange #FF6B35 et gris #F5F5F5, la police Roboto ou Open Sans, des animations CSS de défilement fluide et de survol, et il s'adapte aux écrans de mobile, de tablette et d'ordinateur.
- [ ] Les balises de référencement comprennent une meta description, og:title, og:description, og:image avec le logo ou une capture, et og:url.
- [ ] La mesure d'audience, si elle est mise en place, est gratuite, sans cookie et sans bandeau de consentement nécessaire, et son choix est documenté ; aucun outil payant n'est utilisé.
- [ ] Aucun nom de domaine n'est acheté, et le site est servi à son adresse gratuite en github.io.
- [ ] Le fichier README.md du dépôt du site décrit la structure du site, les technologies, la publication sur GitHub Pages, la mesure d'audience retenue et la maintenance, c'est à dire la mise à jour des résultats et l'ajout d'articles de blog.

**Comment vérifier**

1. Interroger l'adresse du site avec curl et observer une réponse 200 avec du HTML.
2. Chercher Bootstrap ou Tailwind et la balise og:title dans index.html et observer qu'ils y figurent.
3. Vérifier que le bouton de l'application pointe vers l'adresse en .streamlit.app.
4. Lancer Lighthouse sur le site avec les catégories de référencement et de performance et observer des scores d'au moins 80.

```bash
curl -sI https://god-s-children.github.io/pulmoai-site/ | head -1
grep -E "(bootstrap|tailwind)" -i index.html
grep "og:title" index.html
grep -o "https://[a-z0-9-]*\.streamlit\.app" index.html
npx lighthouse https://god-s-children.github.io/pulmoai-site/ --only-categories=seo,performance
```

**Hors périmètre :** Ce ticket ne couvre pas la rédaction des articles de blog, l'achat d'un nom de domaine, ni le développement de l'application, hébergée séparément sur Streamlit Community Cloud.

**Révisions :**

- Révision du 10/12/2026 : GitHub Pages n'est gratuit que pour un dépôt public, le site est donc publié depuis un dépôt public dédié, le dépôt principal restant privé ; plus d'achat du domaine pulmoai.org ; lien vers l'application en .streamlit.app ; mesure d'audience gratuite et sans cookie (Plausible étant payant en version hébergée).

---

## Epic 22-PostMVP

### PULMO-074 · Demande d'accès aux données quotidiennes de Santé publique France

- **Estimation :** M
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-006 (Vérification des taux et des effectifs de passages aux urgences et décision méthodologique)

**Contexte**

Les données ouvertes utilisées par le produit minimal viable sont hebdomadaires. Des données quotidiennes permettraient de capter des pics de pollution de quelques jours et de mieux estimer les retards d'effet de zéro à trois jours. Santé publique France ne les met pas en accès libre et les diffuse dans le cadre d'une convention de recherche, ce qui suppose un dossier de demande et un délai de réponse de 2 à 6 mois. Ces données conventionnées devront être stockées et traitées dans un environnement sécurisé, distinct de l'hébergement public gratuit de l'application. Ce ticket est reporté après le produit minimal viable.

**Objectif**

Constituer et déposer auprès de Santé publique France une demande d'accès aux données quotidiennes OSCOUR, avec une justification scientifique, puis suivre la réponse et documenter la procédure.

**Tâches**

- Contacter l'équipe SurSaUD de Santé publique France avec une présentation du projet.
- Remplir le formulaire de demande de données conventionnées avec toutes les informations demandées.
- Rédiger l'annexe de justification scientifique d'au moins 3 pages.
- Identifier l'environnement de stockage sécurisé où seront traitées les données (par exemple l'infrastructure de l'université ou du laboratoire), sans coût pour le projet.
- Faire signer le dossier par le responsable du laboratoire ou de l'université.
- Signer la convention de données en cas d'accord et obtenir les identifiants ou les fichiers d'extraction.
- Rédiger et tenir à jour la documentation docs/data_access/spf_demande_quotidiennes.md.

**Critères de validation**

- [ ] Un courriel est envoyé à l'équipe SurSaUD à l'adresse sursaud@santepubliquefrance.fr ou à l'adresse officielle équivalente après vérification, avec l'objet Demande accès données OSCOUR quotidiennes projet recherche PulmoAI, une présentation du projet comprenant l'adresse de l'application en .streamlit.app (ticket PULMO-065), l'article publié du ticket PULMO-071 s'il est disponible et les objectifs de la version 2 à maille quotidienne, et il demande le formulaire d'accès aux données conventionnées.
- [ ] Le formulaire de demande est rempli avec le nom du chercheur principal, l'organisme d'affiliation parmi université, INSERM ou CNRS, le titre et le résumé du projet, les objectifs scientifiques, la méthodologie, la valorisation prévue par publication, une durée de convention de 1 à 3 ans et les engagements de confidentialité et de sécurité des données, avec les signatures du responsable du laboratoire ou de l'université.
- [ ] L'annexe de justification scientifique compte au moins 3 pages et motive le besoin d'une maille quotidienne plutôt qu'hebdomadaire par des pics de pollution de moins de 7 jours, des retards entre exposition et symptômes de 0 à 3 jours, des alertes sanitaires à J+1 et la comparaison avec les études quotidiennes de la littérature comme celles de Samoli et de Katsouyanni, ainsi que par l'apport de prédictions à court terme pour l'application.
- [ ] L'environnement de stockage sécurisé est identifié et décrit, et la documentation précise que les données conventionnées ne seront jamais versionnées dans le dépôt ni déployées sur Streamlit Community Cloud ; seuls des résultats agrégés autorisés par la convention pourront y être publiés.
- [ ] En cas d'accord de Santé publique France, la convention est signée avec des clauses de confidentialité, d'usage limité à la recherche, d'accord préalable pour les publications, de stockage sécurisé, de durée d'accès et de renouvellement, et les identifiants ou les fichiers d'extraction sont obtenus.
- [ ] Le fichier docs/data_access/spf_demande_quotidiennes.md décrit les étapes de la demande avec le contact, le formulaire, la justification et la convention, le calendrier avec la date d'envoi du courriel, la réponse attendue au bout de 2 mois et la date de signature de la convention, le statut en attente, accepté ou refusé, et les prochaines étapes qui sont l'ingestion quotidienne dans l'environnement sécurisé si la demande est acceptée ou le maintien de la maille hebdomadaire si elle est refusée.

**Comment vérifier**

1. Vérifier que le fichier de procédure existe dans docs/data_access.
2. Chercher l'adresse de contact de Santé publique France dans le fichier et observer qu'elle y figure.
3. Vérifier que le fichier décrit l'environnement de stockage sécurisé.
4. Compter les mentions de statut et de calendrier et observer au moins 3 lignes.

```bash
ls docs/data_access/spf_demande_quotidiennes.md
grep -E "(sursaud@|santepubliquefrance)" docs/data_access/spf_demande_quotidiennes.md
grep -i -E "(sécurisé|securise)" docs/data_access/spf_demande_quotidiennes.md
grep -i -E "(statut|calendrier)" docs/data_access/spf_demande_quotidiennes.md | wc -l
```

**Hors périmètre :** Ce ticket ne couvre pas l'ingestion des données quotidiennes une fois obtenues, qui fera l'objet d'un ticket de la version 2, ni la demande de données en effectifs absolus du ticket PULMO-075.

**Révisions :**

- Révision du 10/12/2026 : lien vers l'application gratuite en .streamlit.app au lieu d'app.pulmoai.fr ; ajout d'un environnement de stockage sécurisé sans coût pour les données conventionnées, qui ne doivent pas aller sur l'hébergement public gratuit.

---

### PULMO-075 · Demande d'accès aux effectifs absolus de passages aux urgences de Santé publique France

- **Estimation :** M
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-006 (Vérification des taux et des effectifs de passages aux urgences et décision méthodologique)

**Contexte**

Le produit minimal viable utilise des taux pour 100 000 passages et un modèle gaussien sur le logarithme du taux, faute de disposer des effectifs. Un modèle de Poisson, adapté aux comptages, repose sur l'hypothèse que la variance est égale à l'espérance, et il permet d'intégrer le nombre total de passages comme terme de décalage (offset). Disposer des effectifs d'asthme et du dénominateur des passages toutes causes permettrait de comparer les deux approches. Ce ticket est reporté après le produit minimal viable.

**Objectif**

Demander à Santé publique France l'accès aux effectifs absolus de passages pour asthme et aux passages totaux, avec une justification scientifique de l'usage de modèles de Poisson, puis documenter la procédure.

**Tâches**

- Contacter l'équipe SurSaUD de Santé publique France pour demander les effectifs absolus et le dénominateur.
- Rédiger la justification scientifique d'au moins 3 pages sur les modèles de Poisson et quasi-Poisson.
- Préciser les données demandées, leur période et leur granularité.
- Suivre la même procédure de convention que le ticket PULMO-074.
- Rédiger la documentation docs/data_access/spf_demande_effectifs.md.

**Critères de validation**

- [ ] Un courriel est envoyé à l'équipe SurSaUD avec l'objet Demande accès effectifs absolus OSCOUR asthme + dénominateur, il présente la version minimale de PulmoAI à base de taux et ses limites, dont la variance non conforme à un modèle de Poisson avec un modèle gaussien sur le logarithme du taux, et il expose les objectifs de la version 2, soit un modèle de Poisson sur les effectifs avec le dénominateur en décalage et la comparaison avec le modèle gaussien dans l'analyse de sensibilité du ticket PULMO-032.
- [ ] Le document de justification scientifique compte au moins 3 pages et s'appuie sur la littérature des modèles DLNM de Poisson, avec Gasparrini 2011 sur les modèles à retards distribués pour des comptages et Bhaskaran 2013 sur la régression de Poisson de séries temporelles, sur l'apport du terme offset(log(denominator)) qui corrige la variance, et sur le test de sensibilité entre modèle gaussien et modèle de Poisson dont les coefficients et les erreurs standard seront comparés sans résultat présupposé.
- [ ] Les données demandées sont les effectifs de passages aux urgences pour asthme, en comptages absolus et non en taux pour 100 000, par département et par semaine, ainsi que le dénominateur des passages aux urgences toutes causes, pour la période de 2020 à 2026 avec la granularité hebdomadaire par département du produit minimal viable, puis quotidienne dans la version ultérieure du ticket PULMO-074.
- [ ] La convention de recherche suit la même procédure que le ticket PULMO-074, avec signature, engagements de confidentialité et de sécurité, usage limité à la recherche et à la publication, et une durée de 1 à 3 ans.
- [ ] Le fichier docs/data_access/spf_demande_effectifs.md compte au moins 50 lignes et explique la motivation du modèle de Poisson face au modèle gaussien avec les équations de variance, soit E[Y] = μ pour Poisson et σ au carré pour le modèle gaussien, les étapes de la demande, le calendrier, le statut et les prochaines étapes qui sont le réajustement du DLNM de Poisson avec offset, la comparaison des résultats gaussien et Poisson et un rapport de sensibilité si la demande est acceptée.

**Comment vérifier**

1. Vérifier que le fichier de procédure existe dans docs/data_access.
2. Compter les mentions de Poisson, d'effectifs et d'offset dans le fichier et observer au moins 5 lignes.
3. Compter les lignes du fichier et observer au moins 50 lignes.
4. Chercher les noms Gasparrini et Bhaskaran dans le fichier et observer au moins une référence de littérature.

```bash
ls docs/data_access/spf_demande_effectifs.md
grep -i -E "(poisson|effectifs|offset)" docs/data_access/spf_demande_effectifs.md | wc -l
wc -l docs/data_access/spf_demande_effectifs.md
grep -E "(Gasparrini|Bhaskaran)" docs/data_access/spf_demande_effectifs.md
```

**Hors périmètre :** Ce ticket ne réalise pas le nouvel ajustement du DLNM de Poisson, qui sera traité après l'obtention des données, et ne couvre pas la demande de données quotidiennes du ticket PULMO-074.

---

### PULMO-076 · Refonte de l'interface en GraphQL avec abonnements en temps réel

- **Estimation :** L
- **Priorité :** POST
- **Jalon :** POST
- **Dépendances :** PULMO-066 (Déploiement continu gratuit : branche deploy mise à jour par GitHub Actions après réussite des tests)

**Contexte**

L'interface actuelle est de type REST, c'est à dire avec un point d'accès par ressource, et l'application doit interroger régulièrement le serveur pour voir de nouvelles données. GraphQL est un langage de requête où le client précise exactement les champs voulus à partir d'un point d'accès unique, et ses abonnements (subscriptions) poussent les mises à jour vers le client par WebSocket. Il reste à évaluer si ce gain justifie la complexité pour PulmoAI, d'où une comparaison documentée. Ce ticket est reporté après le produit minimal viable.

**Objectif**

Ajouter une interface GraphQL avec Strawberry en parallèle de l'interface REST, avec des requêtes, une mutation et un abonnement en temps réel, puis documenter la comparaison et la migration progressive.

**Tâches**

- Définir le schéma GraphQL dans src/api/graphql/schema.py avec les types, les requêtes et la mutation.
- Installer Strawberry et monter le routeur GraphQL sur /graphql dans l'application FastAPI.
- Écrire les résolveurs qui réutilisent la logique des tickets PULMO-049, PULMO-050 et PULMO-051.
- Implémenter l'abonnement predictionUpdates avec un mécanisme de publication et d'abonnement en mémoire ou avec Redis.
- Rédiger la comparaison docs/api/rest_vs_graphql.md.
- Maintenir les points d'accès REST en parallèle et planifier la migration.
- Rédiger la documentation docs/api/graphql_migration.md.

**Critères de validation**

- [ ] Le fichier src/api/graphql/schema.py définit le type Prediction avec les champs departement de type Int!, semaine de type String! au format AAAA-Www, taux_predit de type Float!, intervalle_prediction_90 de type IntervallePrediction! et scenario de type Boolean!, les types DataPoint et Explanation, les requêtes getPrediction(departement: Int!, semaine: String!) renvoyant Prediction, listData(filters: DataFilters) renvoyant [DataPoint!]! et getExplanation renvoyant Explanation, et la mutation triggerIngestion renvoyant Boolean, protégée par une authentification.
- [ ] Après pip install strawberry-graphql[fastapi], l'application ajoute la route /graphql avec GraphQLRouter(schema), et les résolveurs query_get_prediction appellent le modèle XGBoost avec la même fonction prepare_features que le ticket PULMO-049, query_list_data appelle DuckDB avec la même table de correspondance et les mêmes requêtes paramétrées que le ticket PULMO-050 et query_get_explanation appelle SHAP comme le ticket PULMO-051.
- [ ] L'abonnement predictionUpdates(departement: Int!) renvoie un Prediction! selon un schéma de publication et d'abonnement en mémoire ou avec Redis, et quand l'ingestion hebdomadaire de nouvelles données se termine, un événement est publié et les clients WebSocket reçoivent les nouvelles prédictions automatiquement, au lieu d'interroger le serveur régulièrement.
- [ ] Le document docs/api/rest_vs_graphql.md présente les avantages de GraphQL que sont les requêtes flexibles où le client choisit les champs, un point d'accès unique, les abonnements en temps réel par WebSocket et l'introspection du schéma, ses inconvénients que sont la complexité de mise en place, une mise en cache moins standard et un risque de sur-ingénierie pour des données hebdomadaires, et la décision documentée de garder REST et de passer à GraphQL seulement en cas de besoin fort de temps réel.
- [ ] Les points d'accès REST des tickets PULMO-049 à PULMO-051 sont conservés pour la compatibilité ascendante, le point d'accès /graphql est ajouté en parallèle, le frontend peut choisir entre REST avec interrogation régulière et abonnements GraphQL en temps réel, et la dépréciation de REST n'est annoncée dans la version 3 que si GraphQL est adopté.
- [ ] Le fichier docs/api/graphql_migration.md décrit la motivation de la migration, l'architecture avec Strawberry, FastAPI, la publication Redis et WebSocket, le schéma GraphQL complet avec ses types, requêtes, mutations et abonnements, des exemples de requête getPrediction et d'abonnement predictionUpdates, la configuration du client avec Apollo Client pour React ou WebSocket pour Streamlit, et la feuille de route avec REST en version 1, GraphQL en parallèle en version 2 et dépréciation de REST en version 3.

**Comment vérifier**

1. Vérifier que le fichier src/api/graphql/schema.py existe.
2. Vérifier que strawberry est installé avec pip list.
3. Envoyer une requête d'introspection du schéma au point d'accès /graphql et observer la liste des types dans la réponse, dont IntervallePrediction.
4. Vérifier que la mutation triggerIngestion refuse une requête non authentifiée.
5. Vérifier la présence des sections sur les abonnements et les WebSocket dans docs/api/graphql_migration.md.

```bash
ls src/api/graphql/schema.py
pip list | grep strawberry
curl -X POST http://localhost:8000/graphql -H 'Content-Type: application/json' -d '{"query": "{__schema {types {name}}}"}'
grep -i -E "(subscription|websocket)" docs/api/graphql_migration.md | wc -l
```

**Hors périmètre :** Ce ticket ne remplace pas l'interface REST existante et ne couvre pas le développement d'un nouveau frontend. La suppression de REST n'est pas prévue dans ce ticket.

**Révisions :**

- Révision du 10/12/2026 : champ intervalle_confiance_90 renommé intervalle_prediction_90, comme dans l'endpoint REST révisé (#49) ; ajout du champ scenario ; réutilisation explicite de prepare_features et des requêtes paramétrées ; la mutation qui déclenche l'ingestion doit être authentifiée.

---
