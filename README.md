# PulmoAI · Plateforme d'analyse prédictive des risques respiratoires

[![CI](https://img.shields.io/github/actions/workflow/status/God-s-children/-PulmoAI-Pr-diction-des-risques-respiratoires/ci.yml?branch=main&label=CI)](https://github.com/God-s-children/-PulmoAI-Pr-diction-des-risques-respiratoires/actions/workflows/ci.yml)

## Description

**PulmoAI** est une plateforme d'analyse prédictive des risques respiratoires à l'échelle territoriale. Elle croise des données environnementales (pollution, pollen, météo) et des données sanitaires agrégées (passages aux urgences pour asthme) pour étudier les variations du risque dans le temps et dans l'espace. Elle s'adresse aux organismes de santé publique, aux chercheurs et aux collectivités, avec des cartes de risque et des estimations accompagnées de leur incertitude.

**Ce que fait PulmoAI :**
- Analyse les **associations** entre exposition environnementale et indicateurs sanitaires agrégés
- Produit des **estimations de risque territorial** (par département) avec **quantification de l'incertitude**
- Fournit des **cartes de risque** et des **indicateurs de surveillance** pour l'aide à la décision
- Exploite des modèles d'apprentissage automatique **explicables** (SHAP) et des méthodes statistiques éprouvées (DLNM)

**Ce que PulmoAI ne fait pas :**
- **Pas un outil de diagnostic individuel** : données agrégées uniquement
- **Pas un dispositif médical** : ne remplace pas l'avis d'un professionnel de santé
- **Pas une preuve de causalité** : une association n'est pas un lien de cause à effet

---

## Statut du projet

**Phase de cadrage terminée, backlog révisé le 10 décembre 2026.** Le développement n'a pas commencé.

La documentation comprend :

1. **Étude des sources de données** (`docs/01_etude_donnees.md`) : qualification des sources ouvertes (Odissé/OSCOUR, Atmo France, ERA5, Sentinelles, INSEE, pollens) et vérification de la maille hebdomadaire.
2. **Cadrage du projet** (`docs/02_cadrage.md`) : problème, utilisateurs, périmètre du MVP (Île-de-France, asthme, PM2,5/NO2/O3, maille semaine), risques, éthique et RGPD.
3. **Méthodologie scientifique** (`docs/03_methodologie.md`) : DLNM sur données hebdomadaires, XGBoost avec retards autorégressifs, incertitude, SHAP, validations temporelle et spatiale.
4. **Architecture technique** (`docs/04_architecture.md`) : pile technique, base DuckDB, couche de services, application Streamlit et hébergement entièrement gratuit.
5. **Backlog** (`docs/05_backlog.md`, `docs/backlog.csv`, `docs/tickets/*.yaml`) : **78 tickets** répartis en **22 epics**, dont **64 pour le MVP** et **14 après le MVP**. Les fichiers YAML sont la référence et sont synchronisés avec les issues GitHub.
6. **Rapport de synthèse** (`RAPPORT_FINAL.md`) : décisions, charge estimée, faisabilité et révision du 10 décembre 2026.

---

## Installation de l'environnement Python

Le projet utilise **Python 3.11** (3.12 accepté) dans un environnement virtuel `venv` à la racine du dépôt. Les versions exactes des dépendances sont figées dans `requirements.txt`.

**Windows (PowerShell)**

```powershell
# Si Anaconda est actif (invite « (base) »), le désactiver d'abord
conda deactivate
.\scripts\setup_env.ps1          # crée venv avec Python 3.11 et installe requirements.txt
.\venv\Scripts\Activate.ps1     # active l'environnement
python --version                 # doit afficher 3.11.x ou plus
pytest tests/test_environment.py
```

Si PowerShell refuse d'exécuter les scripts, autoriser les scripts locaux une fois pour toutes :
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

**Linux, macOS ou Git Bash**

```bash
bash scripts/setup_env.sh
source venv/bin/activate
python --version
pytest tests/test_environment.py
```

**Installation manuelle** (équivalente aux scripts)

```bash
python3.11 -m venv venv
source venv/bin/activate              # Windows : .\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
python -c "import pandas, requests, yaml; print('OK')"
```

Pour ajouter une dépendance : l'installer dans `venv`, puis mettre à jour `requirements.txt` avec `pip freeze > requirements.txt` et vérifier qu'il ne contient que des lignes `nom==version`.

---

## Installation de l'environnement R

Les modèles DLNM utilisent **R 4.3 ou supérieur**. Les versions des packages (dlnm, mgcv, metafor, mixmeta, testthat, lintr, covr et leurs dépendances) sont figées dans `renv.lock` grâce à **renv**.

1. Installer R 4.3 ou supérieur depuis https://cran.r-project.org/ (sous Windows, Rtools n'est pas nécessaire : renv installe des binaires).
2. Vérifier la version : `R --version` (sous Windows, si `Rscript` n'est pas reconnu, ajouter `C:\Program Files\R\R-4.x.x\bin` au PATH).
3. Depuis la racine du projet :

```bash
Rscript scripts/setup_r_env.R
```

Au premier lancement, le script initialise renv, installe les packages et crée `renv.lock`. Ensuite, sur tout autre poste, la même commande restaure exactement les mêmes versions (équivalent de `Rscript -e "renv::restore()"`).

Vérifier l'installation :

```bash
Rscript -e "library(dlnm); print(is.function(crossbasis))"
Rscript -e "testthat::test_file('tests/test_environment_r.R')"
```

Pour ajouter un package R : `renv::install("nom")`, puis `renv::snapshot()` et versionner `renv.lock`. Les dossiers `renv/library`, `renv/staging` et `renv/local` restent locaux (exclus par `.gitignore`) ; seuls `renv.lock`, `.Rprofile` et `renv/activate.R` sont versionnés.

---

## Configuration du projet

Tous les paramètres partagés (départements, période d'étude en semaines ISO, adresses des API, chemins, réglages DLNM et XGBoost, découpage entraînement/test) sont centralisés dans `config/config.yaml`. Le fichier `config.example.yaml` en est le modèle documenté.

Dans le code Python, la configuration se charge ainsi :

```python
from src.config.load_config import load_config

config = load_config()          # lit et valide config/config.yaml
config["departements"]          # ['75', '77', '78', '91', '92', '93', '94', '95']
config["dlnm"]["lags_max"]      # 4
```

Le fichier est validé avec Pydantic à chaque chargement : un champ manquant, un type invalide, une faute de frappe dans un nom de champ, une semaine ISO inexistante ou un `arglag_degree` supérieur à `lags_max` lèvent `ConfigError` avec le nom du champ en cause.

Vérifications :

```bash
yamllint config/config.yaml
pytest tests/test_config.py -v --cov=src/config
```

Les clés d'accès aux API ne vont jamais dans ce fichier : elles restent dans les variables d'environnement, `~/.cdsapirc` ou les secrets Streamlit.

## Téléchargement des données

Chaque source a son script dans `src/ingestion/`. Les paramètres (départements, période, adresses) sont lus dans `config/config.yaml`, et chaque script écrit un journal au format JSON Lines dans `logs/`.

| Source | Commande | Sortie |
|---|---|---|
| Odissé, taux de passages aux urgences pour asthme, « Tous âges » | `python src/ingestion/fetch_oscour.py --config config/config.yaml` | `data/raw/oscour/oscour_brut.csv` |
| Nettoyage des taux Odissé et rapport de qualité | `python src/processing/clean_oscour.py --config config/config.yaml` | `data/clean/oscour_clean.csv`, [`docs/rapports/qualite_oscour.md`](docs/rapports/qualite_oscour.md) |
| CAMS, concentrations journalières de PM2.5, NO2 et O3 par maille (compte requis, voir plus bas) | `python src/ingestion/fetch_atmo.py --config config/config.yaml` | `data/raw/pollution/cams_idf_journalier.csv` |
| Agrégation de la pollution par département et semaine ISO | `python src/processing/aggregate_pollution.py --config config/config.yaml` | `data/clean/pollution_semaine.csv` |
| ERA5, température et point de rosée horaires à 2 m, par séries temporelles point par point (même compte ECMWF, licences ERA5 à accepter) | `python src/ingestion/fetch_era5.py --config config/config.yaml` | `data/raw/era5/t2m_<année>.nc`, `d2m_<année>.nc` |
| Humidité relative (Magnus) et agrégation météo par département et semaine ISO | `python src/processing/aggregate_meteo.py --config config/config.yaml` | `data/clean/meteo_semaine.csv` |
| Réseau Sentinelles, incidence hebdomadaire des infections respiratoires aiguës (Île-de-France, répliquée sur les 8 départements) | `python src/ingestion/fetch_sentinelles.py --config config/config.yaml` | `data/clean/sentinelles_semaine.csv` |
| Calendrier scolaire officiel (ministère de l'Éducation nationale), vacances de la zone C par semaine | `python src/ingestion/fetch_vacances.py --config config/config.yaml` | `data/clean/vacances_semaine.csv` |
| Jours fériés nationaux (package `holidays`, sans téléchargement) et variable hebdomadaire | `python src/ingestion/generate_feries.py --config config/config.yaml` | `data/raw/jours_feries.csv`, `data/clean/feries_semaine.csv` |
| Population des départements au 1er janvier (INSEE, API Melodi, estimations de population), répliquée par semaine | `python src/ingestion/fetch_population.py --config config/config.yaml` | `data/raw/population_dept_annee.csv`, `data/clean/population_semaine.csv` |
| Indicateur de la période Covid (années ISO 2020 et 2021), sans téléchargement | `python src/processing/create_covid_indicator.py --config config/config.yaml` | `data/clean/covid_semaine.csv` |
| CAMS, concentrations journalières de pollen de 6 espèces par maille (prévisions à J0, archive glissante de 3 ans, même compte que la pollution) | `python src/ingestion/fetch_pollen.py --config config/config.yaml` | `data/raw/pollen/cams_idf_journalier.csv` |
| Agrégation du pollen par département et semaine ISO, part manquante et usage dans les modèles | `python src/processing/aggregate_pollen.py --config config/config.yaml` | `data/clean/pollen_semaine.csv` |
| Fusion des 9 tables par département et semaine (jointure à gauche depuis `oscour_clean`, noms de colonnes canoniques, sans imputation) et rapport de couverture | `python src/processing/merge_data.py --config config/config.yaml` | `data/merged/data_merged.csv`, `logs/merge_report.log` |
| Variables dérivées : retards de 0 à 4 semaines par département, retards autorégressifs du taux d'asthme, variables cycliques et moyennes mobiles arrière ([description des colonnes](docs/features.md)) | `python src/processing/feature_engineering.py --config config/config.yaml` | `data/features/features.csv` |
| Création de la base DuckDB vide : 8 tables, clés et contraintes ([schéma](docs/schema_bdd.md)) | `python src/db/create_schema.py --config config/config.yaml` (ou `duckdb data/pulmoai.duckdb < src/db/schema.sql`) | `data/pulmoai.duckdb` |
| Import des 7 tables nettoyées et de `features` dans DuckDB, avec contrôle du nombre de lignes (base reconstruite entièrement à chaque import) | `python src/db/import_data.py --config config/config.yaml` | `data/pulmoai.duckdb`, `logs/import_data.log` |
| Analyse exploratoire de la qualité des données (notebook, figures `docs/figures/eda_*.png`, rapport PDF ; le PDF demande une installation LaTeX, par exemple MiKTeX sous Windows) | `jupyter nbconvert --execute --to notebook --inplace notebooks/01_qualite.ipynb` puis `jupyter nbconvert --to pdf --no-input notebooks/01_qualite.ipynb --output-dir docs/rapports --output rapport_qualite_eda` | [`docs/rapports/rapport_qualite_eda.pdf`](docs/rapports/rapport_qualite_eda.pdf) |
| Saisonnalité et tendances : décomposition STL, pics saisonniers, période du Covid, tendance linéaire, ACF et PACF (figures `docs/figures/saisonnalite_*.png`) | `jupyter nbconvert --execute --to notebook --inplace notebooks/02_saisonnalite.ipynb` | `notebooks/02_saisonnalite.ipynb` |
| Corrélations croisées entre exposition et asthme, retards de −4 à +4 semaines, séries brutes et résidus STL, recommandation du retard maximal du DLNM (figures `docs/figures/ccf_*.png`) | `jupyter nbconvert --execute --to notebook --inplace notebooks/03_ccf.ipynb` | [`docs/rapports/ccf_resultats.csv`](docs/rapports/ccf_resultats.csv) |
| Colinéarité entre polluants : corrélations de Pearson et VIF, décision modèle multipolluant ou modèles séparés ([décision](docs/decisions/collinearite_polluants.md), figures `docs/figures/vif_*.png`) | `jupyter nbconvert --execute --to notebook --inplace notebooks/04_vif.ipynb` | `notebooks/04_vif.ipynb` |
| Comparaison des 8 départements : boîtes à moustaches, test de Kruskal et Wallis, score Z agrégé, cartes choroplèthes (geopandas) et corrélations spatiales (figures `docs/figures/interdept_*.png`) | `jupyter nbconvert --execute --to notebook --inplace notebooks/05_interdept.ipynb` | `notebooks/05_interdept.ipynb` |
| Export des séries du DLNM, un fichier par département, séquence de semaines sans trou, contrôle des valeurs manquantes | `python src/models/prepare_dlnm_data.py --config config/config.yaml` | `data/dlnm/dept_<code>.csv`, `data/dlnm/README_dlnm_data.md` |
| Cross-basis du DLNM (R) : fonction `build_crossbasis`, comparaison de 54 modèles par AIC sur Paris, paramétrage retenu écrit dans `config/config.yaml` ([documentation](docs/dlnm_crossbasis_params.md)) | `Rscript src/models/dlnm_crossbasis.R` | `models/crossbasis_aic.csv`, `models/crossbasis_75_*.rds`, `docs/figures/crossbasis_*.png` |
| Ajustement des 24 modèles DLNM (8 départements × 3 polluants), diagnostics des résidus et sensibilité autorégressive ([diagnostics](docs/dlnm_fit_diagnostics.md)) | `Rscript src/models/dlnm_fit.R` | `models/dlnm_dept<code>_<polluant>.rds`, `models/dlnm_fit_stats.csv` |
| Prédictions DLNM par rapport au 5e centile régional ([référence](docs/dlnm_reference.md)) : effet cumulé, surface 3D et effet par retard pour les 24 modèles | `Rscript src/models/dlnm_predict.R` | `models/dlnm_predictions_dept<code>_<polluant>.csv`, `docs/figures/dlnm_{overall,3d,lags}_*.png` |

Les scripts reprennent automatiquement après une erreur réseau, une erreur 429 ou 5xx (attentes de 4, 8, 16 puis 32 secondes) et sont idempotents : relancés sur les mêmes données sources, ils produisent un fichier identique octet pour octet. Une révision des données par la source est signalée dans le journal. Les fichiers de `data/` ne sont pas versionnés.

### Accès aux données Copernicus : CAMS (pollution, pollen) et ERA5 (météo)

Les concentrations de PM2.5, NO2 et O3 viennent de CAMS (Copernicus), gratuit mais avec un compte. Choix et limites : [docs/decisions/source_pollution.md](docs/decisions/source_pollution.md). Le pollen vient du jeu des prévisions CAMS, seul à le publier, sur les 3 dernières années seulement : [docs/decisions/source_pollen.md](docs/decisions/source_pollen.md).

1. Créer un compte ECMWF depuis https://ads.atmosphere.copernicus.eu (bouton de connexion).
2. Sur la page de chacun des jeux `CAMS European air quality reanalyses` et `CAMS European air quality forecasts`, onglet de téléchargement, accepter la licence en bas de page.
3. Copier la clé d'API affichée sur la page de profil, puis créer le fichier `.cdsapirc` dans le dossier personnel (`C:\Users\<nom>\.cdsapirc` sous Windows, `~/.cdsapirc` sous Linux) avec ces deux lignes :

```text
url: https://ads.atmosphere.copernicus.eu/api
key: <votre clé>
```

Ce fichier contient un secret : il reste hors du dépôt et ne doit jamais être copié dans le projet.

Pour ERA5 (météo), la même clé sert sur le Climate Data Store : acceptez la licence en bas des pages https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries?tab=download (mode par défaut, environ 35 minutes pour 4 ans) et https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=download (mode `--mode grille`, une requête par année, file d'attente qui a dépassé 5 heures par année le 11/12/2026). `fetch_era5.py` lit la clé dans `.cdsapirc` (ou dans la variable d'environnement `CDSAPI_KEY`) et prend l'adresse du CDS dans `config/config.yaml`.

## Prochaines étapes

**Développement du MVP** (jalons M0 à M7c) : 1000 heures, soit **50 semaines à 20 h par semaine**, ou **65 semaines avec 30 % de marge** (environ 15 mois à temps partiel).

| Jalon | Contenu | Charge |
|-------|---------|--------|
| M0 | Dépôt, environnements Python et R, intégration continue, configuration | 48 h |
| M1 et M1-M2 | Ingestion : asthme, pollution, pollen, météo, infections respiratoires, vacances, fériés, population, Covid | 168 h |
| M2 | Nettoyage, fusion, variables dérivées, base DuckDB | 72 h |
| M3 | Analyse exploratoire | 72 h |
| M4 | Modèles DLNM, méta-analyse, sensibilité, rapport | 200 h |
| M5 | Découpage, références, XGBoost, SHAP, incertitude, validation spatiale | 192 h |
| M6 | Couche de services et application Streamlit | 104 h |
| M7a | Tests unitaires | 48 h |
| M7b | Documentation | 64 h |
| M7c | Mise en ligne gratuite, déploiement continu, surveillance | 32 h |

---

## MVP

**Région pilote :** Île-de-France (8 départements : 75, 77, 78, 91, 92, 93, 94, 95)
**Période :** semaines ISO 2021-W01 (début de la série Odissé) à la dernière semaine publiée de 2026, soit 309 semaines au 10/12/2026
**Maille :** département × semaine ISO (lundi au dimanche, format AAAA-Www)

**Granularité des données sanitaires :** les passages aux urgences pour asthme (OSCOUR) sont publiés en open data par Odissé uniquement en **taux hebdomadaires pour 100 000 passages**. Les données quotidiennes et les effectifs existent dans SurSaUD® mais ne sont accessibles que par convention avec Santé publique France (tickets PULMO-074 et PULMO-075, après le MVP).

**Indicateur sanitaire :** taux de passages aux urgences pour asthme, tous âges (Odissé)
**Polluants :** PM2,5, NO2, O3 (source à confirmer au ticket PULMO-009 : Atmo Data, Airparif ou réanalyse CAMS)
**Pollen :** concentrations Copernicus CAMS ou équivalent (ticket PULMO-077)
**Météo :** température et humidité relative calculée à partir du point de rosée (ERA5)
**Facteurs de confusion :** infections respiratoires aiguës (Sentinelles), vacances scolaires, jours fériés, indicateur de période Covid (2020-2021)

**Secret statistique :** Odissé masque les effectifs inférieurs à 11 ; leur traitement est défini au ticket PULMO-008.

**Fonctionnalités du MVP :**
1. **Consultation des données :** séries hebdomadaires par département
2. **Modèles DLNM :** multiplicateurs de taux par polluant, effets retardés de 0 à 4 semaines, courbes exposition-réponse, méta-analyse des 8 départements, comparaison avec la littérature (PSAS, EQIS-PA)
3. **Modèle prédictif :** XGBoost, prévision à une semaine, avec intervalles de prédiction à 90 %
4. **Explicabilité :** valeurs SHAP (importance globale, cascades, dépendances)
5. **Validation spatiale :** exclusion d'un département à la fois, combinée à l'exclusion de la période de test
6. **Application web Streamlit :** carte des 8 départements, évolution observé contre prédit, page d'explicabilité

---

## Sources de données

| Donnée | Source | Accès | Licence | Granularité |
|--------|--------|-------|---------|-------------|
| **Santé (asthme)** | Santé publique France (Odissé/OSCOUR) | API publique | Licence Ouverte | Semaine × département |
| **Pollution** | Atmo Data, Airparif ou CAMS (décision au ticket PULMO-009) | API (inscription gratuite) | ODbL ou Copernicus | Jour → semaine |
| **Pollen** | Copernicus CAMS (ADS) ou équivalent | API (inscription gratuite) | Copernicus | Jour → semaine |
| **Météo** | ERA5 (Copernicus CDS) | API (inscription gratuite) | Copernicus | Heure → semaine |
| **Infections respiratoires** | Réseau Sentinelles | API publique | Licence Ouverte | Semaine (régional) |
| **Population** | INSEE (Melodi ou population légale) | API ou CSV | Licence Ouverte 2.0 | Année |
| **Vacances** | data.gouv.fr | CSV | Licence Ouverte | Jour |
| **Jours fériés** | Package Python `holidays` | Code | Libre | Jour |

---

## Méthodologie

### Modèles statistiques (R)
- **DLNM** (package `dlnm`), un modèle par département et par polluant, soit 24 modèles :
  - modèle gaussien sur log(taux + 1), les données ouvertes étant des taux pour 100 000 passages et non des effectifs (décision et analyse préliminaire : [docs/decisions/oscour_taux_vs_effectifs.md](docs/decisions/oscour_taux_vs_effectifs.md))
  - cross-basis par défaut : spline naturelle à 3 degrés de liberté pour l'exposition, polynôme de degré 2 pour le retard, retards de 0 à 4 semaines, choix final par AIC
  - contrôle : cross-basis de température, humidité, spline du temps (3 degrés de liberté par an par défaut), infections respiratoires, pollen, vacances, jours fériés
  - multiplicateurs pour 10 µg/m³ issus de modèles à exposition linéaire, méta-analyse REML avec correction de Knapp et Hartung, méta-analyse multivariée des courbes
  - analyses de sensibilité : période Covid, souplesse des splines, retards, pollen, autres familles de lois

### Modèles prédictifs (Python)
- **XGBoost** sur log(taux + 1), prévision à une semaine, avec les retards du taux des semaines précédentes et les retards d'exposition
- Références de comparaison : prévision naïve et modèle linéaire généralisé ; XGBoost n'est retenu que s'il réduit l'erreur absolue moyenne d'au moins 10 %
- **Incertitude :** régression par quantiles (5, 50 et 95 %) et prédiction conforme avec un jeu de calibration temporel (2024)
- **SHAP** (TreeExplainer) : explicabilité locale et globale, qui décrit le modèle et non un effet causal

### Validation
- **Temporelle :** entraînement 2021 à 2024, test 2025 à 2026 (environ 67 % et 33 %), validation croisée sur les semaines
- **Spatiale :** exclusion d'un département à la fois, sur la période de test
- **Hétérogénéité :** comparaison des résultats SHAP et DLNM entre départements

---

## Pile technique

**Données et modèles :**
- Python 3.11 (pandas, requests, xarray, scikit-learn, XGBoost, SHAP, MAPIE)
- R 4.3 et plus (dlnm, mgcv, metafor, mixmeta, testthat)
- DuckDB (base analytique embarquée)

**Application :**
- Couche de services Python (`src/services`) partagée entre l'application et une future API
- Streamlit, Plotly, Folium

**Hébergement et outillage, tous gratuits :**
- Streamlit Community Cloud : [pulmoai.streamlit.app](https://pulmoai.streamlit.app) (HTTPS, application privée)
- GitHub Actions (tests, test de démarrage, déploiement continu par une branche `deploy`)
- UptimeRobot, offre gratuite (surveillance de disponibilité)
- GitHub Pages depuis un dépôt public dédié (site de présentation, après le MVP)

**Coût :** **0 € pour le MVP.** Seuls des frais facultatifs peuvent apparaître après le MVP (inscription à un congrès, par exemple). Les limites des offres gratuites (environ 1 Go de mémoire, mise en veille sans visite, une seule application privée, minutes GitHub Actions limitées sur un dépôt privé) sont décrites dans `docs/04_architecture.md`.

---

## Licence

Licence MIT (à confirmer lors de la publication)

---

## Contact

**Développeur :** projet de Master 2 IA
**Période envisagée :** à partir de décembre 2026, environ 15 mois à temps partiel avec marge

---

## Références scientifiques

- Gasparrini A., Armstrong B., Kenward M. G. (2010). Distributed lag non-linear models. *Statistics in Medicine*, 29(21), 2224-2234.
- Gasparrini A., Armstrong B., Kenward M. G. (2012). Multivariate meta-analysis for non-linear and other multi-parameter associations. *Statistics in Medicine*, 31(29), 3821-3839.
- Santé publique France. Programme de surveillance air et santé (PSAS). https://www.santepubliquefrance.fr/
- Santé publique France. Évaluation quantitative des impacts sanitaires de la pollution atmosphérique (EQIS-PA). https://www.santepubliquefrance.fr/

---

**Dernière mise à jour :** 10 décembre 2026
**Version :** 1.1.0 · 78 tickets, hébergement gratuit, méthodologie révisée
