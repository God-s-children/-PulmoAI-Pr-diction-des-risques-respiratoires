# Architecture technique PulmoAI

## Date
9 décembre 2026, révisé le 10 décembre 2026

## 1. Principes architecturaux

### 1.1 Contraintes

- **Développement solitaire** : architecture simple, sans micro-services
- **Coût nul** : le projet n'a pas de budget, le MVP doit être hébergé et outillé **gratuitement**
- **Extensibilité** : ajout de régions, d'indicateurs et, plus tard, d'une API publique sans réécriture
- **Reproductibilité** : environnements figés, configuration centralisée, code versionné, données traçables
- **Open source** : code publiable sous licence libre

### 1.2 Exigences non fonctionnelles

- **Performance** : page déjà réveillée chargée en moins de 5 secondes, prédiction en moins de 500 millisecondes
- **Disponibilité** : « au mieux » ; l'application gratuite se met en veille sans visite et redémarre en quelques dizaines de secondes, ce qui est acceptable pour un outil de recherche
- **Mémoire** : moins de 800 Mo pour l'application, l'hébergement gratuit offrant environ 1 Go
- **Sécurité** : HTTPS fourni par l'hébergeur, aucune donnée individuelle, aucun secret dans le dépôt
- **Maintenabilité** : code Python modulaire, tests unitaires à au moins 80 % de couverture, documentation

---

## 2. Pile technique

| Composant | Technologie | Rôle |
|-----------|-------------|------|
| **Ingestion et traitement** | Python 3.11 (requests, pandas, xarray, cdsapi) | Téléchargement des sources, agrégation département × semaine |
| **Configuration** | YAML validé par Pydantic | Paramètres uniques du projet (`config/config.yaml`) |
| **Base de données** | DuckDB | Base analytique embarquée dans un fichier, sans serveur |
| **Statistiques** | R 4.3 et plus (dlnm, mgcv, metafor, mixmeta, betareg) | Modèles DLNM, méta-analyse, sensibilité |
| **Apprentissage automatique** | XGBoost, scikit-learn, MAPIE, SHAP | Prévision, incertitude, explicabilité |
| **Couche de services** | Python (`src/services`) | Prédiction, lecture des données et explication, partagées par l'application et une future API |
| **Application web** | Streamlit, Plotly, Folium | Tableau de bord à quatre pages |
| **Hébergement** | Streamlit Community Cloud | Mise en ligne gratuite depuis GitHub, adresse en `.streamlit.app`, HTTPS inclus |
| **Intégration et déploiement continus** | GitHub Actions | Tests Python et R, test de démarrage de l'application, avancement de la branche `deploy` |
| **Surveillance** | UptimeRobot (offre gratuite) | Disponibilité et alertes par courriel |
| **Site de présentation** (après le MVP) | GitHub Pages depuis un dépôt public dédié | Page vitrine gratuite en `github.io` |

L'API FastAPI (tickets PULMO-048 à PULMO-051 et PULMO-060) est **reportée après le MVP** : l'hébergement gratuit retenu ne fait tourner qu'une application Streamlit, et les offres gratuites d'hébergement d'API ne sont plus fiables. Elle enveloppera la couche de services le jour où un hébergement sera disponible.

---

## 3. Architecture globale

```mermaid
graph TD
    subgraph "Sources ouvertes"
        A1[Odissé OSCOUR]
        A2[Pollution : Atmo Data, Airparif ou CAMS]
        A3[Pollen : CAMS]
        A4[ERA5 CDS]
        A5[Sentinelles]
        A6[INSEE, vacances, fériés]
    end

    subgraph "Pipeline local ou GitHub Actions"
        B[src/ingestion : téléchargement]
        C[src/processing : nettoyage, agrégation, fusion, variables]
        D[(DuckDB pulmoai.duckdb)]
        E[R : DLNM, méta-analyse, rapports]
        F[Python : XGBoost, quantiles, conforme, SHAP]
        G[scripts/build_artifacts.py]
    end

    subgraph "Dépôt GitHub"
        H[(artifacts/ : modèles, base, contours)]
        I[branche main]
        J[branche deploy]
    end

    subgraph "Streamlit Community Cloud (gratuit)"
        K[src/frontend : application Streamlit]
        L[src/services : prédiction, données, explication]
    end

    U[Navigateur]
    M[UptimeRobot]

    A1 & A2 & A3 & A4 & A5 & A6 --> B --> C --> D
    D --> E
    D --> F
    F --> G
    D --> G
    G --> H --> I
    I -- "tests verts (GitHub Actions)" --> J
    J --> K
    K --> L
    L --> H
    U --> K
    M --> K
```

Le pipeline de données et l'entraînement tournent **en local** (ou ponctuellement dans GitHub Actions). Seuls les **artefacts** nécessaires à l'application (modèles, base DuckDB, contours des départements) sont versionnés dans `artifacts/` et déployés.

---

## 4. Description des composants

### 4.1 Ingestion (`src/ingestion`)

```
src/ingestion/
├── fetch_oscour.py        # Odissé : taux hebdomadaires d'asthme (PULMO-007)
├── fetch_atmo.py          # Pollution quotidienne, source décidée au ticket PULMO-009
├── fetch_pollen.py        # Pollen CAMS ou équivalent (PULMO-077)
├── fetch_era5.py          # ERA5 : t2m et d2m horaires (PULMO-010)
├── fetch_sentinelles.py   # Infections respiratoires aiguës (PULMO-011)
├── fetch_vacances.py      # Calendrier scolaire (PULMO-012)
├── generate_feries.py     # Jours fériés (PULMO-013)
└── fetch_population.py    # Population INSEE (PULMO-014)
```

- Reprise automatique : 4 tentatives espacées de 4, 8, 16 et 32 secondes.
- Journaux au format JSON Lines dans `logs/`.
- Clés d'accès (CDS, ADS, Atmo) dans des variables d'environnement ou `~/.cdsapirc`, jamais dans le dépôt.
- Exécution manuelle pour l'historique ; une mise à jour programmée par GitHub Actions est possible après le MVP.

### 4.2 Traitement (`src/processing`)

```
src/processing/
├── clean_oscour.py             # Cohérence temporelle, valeurs aberrantes, secret statistique (PULMO-008)
├── aggregate_pollution.py      # Commune ou maille → département, jour → semaine (PULMO-009)
├── aggregate_pollen.py         # Maille → département, jour → semaine (PULMO-077)
├── aggregate_meteo.py          # Humidité par la formule de Magnus, pondération par surface (PULMO-010)
├── create_covid_indicator.py   # Années ISO 2020 et 2021 (PULMO-015)
├── merge_data.py               # 9 tables, noms de colonnes canoniques (PULMO-016)
└── feature_engineering.py      # Retards, retards autorégressifs, variables cycliques (PULMO-017)
```

- Semaines au format ISO AAAA-Www dans les fichiers, et en DATE (lundi) dans la base.
- Aucune imputation automatique à l'ingestion ni à la fusion.

### 4.3 Base de données (DuckDB)

Fichier unique `data/duckdb/pulmoai.duckdb`, copié dans `artifacts/` pour l'application. Huit tables (ticket PULMO-018) : `oscour`, `pollution`, `meteo`, `sentinelles`, `vacances`, `feries`, `covid` et `features`, chacune avec une contrainte d'unicité sur (departement, semaine).

Colonnes canoniques de la table `features` (extrait) :

```sql
CREATE TABLE features (
    id INTEGER PRIMARY KEY,
    departement VARCHAR(2) NOT NULL,
    semaine DATE NOT NULL,              -- lundi de la semaine ISO
    taux_asthme FLOAT,                  -- pour 100 000 passages
    taux_asthme_lag1 FLOAT, taux_asthme_lag2 FLOAT, taux_asthme_lag3 FLOAT, taux_asthme_lag4 FLOAT,
    pm25_mean FLOAT, no2_mean FLOAT, o3_mean FLOAT, pollen_total FLOAT,
    pm25_lag0 FLOAT, pm25_lag1 FLOAT, pm25_lag2 FLOAT, pm25_lag3 FLOAT, pm25_lag4 FLOAT,
    -- idem pour no2, o3, temperature, humidity (retards 0 à 4)
    pm25_ma2 FLOAT, pm25_ma4 FLOAT,     -- idem pour no2 et o3
    pollen_lag0 FLOAT, pollen_lag1 FLOAT,
    ira_lag0 FLOAT, ira_lag1 FLOAT,
    temperature_mean FLOAT, humidity_mean FLOAT,
    week_of_year_sin FLOAT, week_of_year_cos FLOAT,
    vacances BOOLEAN, ferie BOOLEAN, periode_covid BOOLEAN,
    population INTEGER,
    UNIQUE (departement, semaine)
);
```

Volume attendu : environ 2 900 lignes pour 8 départements, soit une base de quelques mégaoctets.

### 4.4 Modèles

```
src/models/
├── prepare_dlnm_data.py            # Export par département pour R (PULMO-025)
├── dlnm_crossbasis.R               # build_crossbasis() et choix par AIC (PULMO-026)
├── dlnm_fit.R                      # 24 modèles (PULMO-027)
├── dlnm_predict.R, dlnm_rr.R       # Courbes et multiplicateurs (PULMO-028, PULMO-029)
├── dlnm_metaanalysis.R             # metafor et mixmeta (PULMO-030)
├── dlnm_sensitivity.R              # Sensibilité (PULMO-031, PULMO-032)
├── split_data.py, baselines.py     # Découpage et références (PULMO-035, PULMO-036)
├── train_xgboost.py, optimize_xgboost.py, evaluate_xgboost.py, export_model.py
├── train_xgboost_quantiles.py, conformal_prediction.py, evaluate_uncertainty.py
├── compute_shap.py, visualize_shap.py
└── validate_spatial.py
```

Artefacts produits dans `models/` (non versionnés), puis copiés dans `artifacts/` par `scripts/build_artifacts.py` (chaque fichier < 50 Mo, total < 200 Mo) :

```
artifacts/
├── xgboost_v1.pkl, xgboost_v1_metadata.json
├── xgboost_q05_v1.pkl, xgboost_q50_v1.pkl, xgboost_q95_v1.pkl
├── shap_explainer_v1.pkl
├── xgboost_final_metrics.csv, xgboost_quantiles_metrics.csv
├── pulmoai.duckdb
└── idf_departements.geojson
```

### 4.5 Couche de services (`src/services`, ticket PULMO-078)

```
src/services/
├── models.py       # load_artifacts() : modèles, explicateur, métadonnées, connexion DuckDB en lecture seule
├── features.py     # prepare_features(departement, semaine, overrides, con)
├── prediction.py   # predict(departement, semaine, overrides=None)
├── data.py         # get_data(departement, start_week, end_week, variables, limit, offset)
└── explain.py      # explain(departement, semaine, overrides=None)
```

- Aucun import de Streamlit ni de FastAPI : la même logique sert à l'application et, plus tard, à l'API.
- `prepare_features` lit l'historique du département dans DuckDB et reproduit exactement les variables du ticket PULMO-017.
- Requêtes SQL paramétrées et table de correspondance des noms de variables (pm25 vers pm25_mean, etc.).
- Exceptions explicites (`DonneesIndisponibles`, `ParametreInvalide`).

### 4.6 Application (`src/frontend`, tickets PULMO-052 à PULMO-056)

```
src/frontend/
├── app.py            # Configuration, navigation latérale
├── state.py          # get_artifacts() avec @st.cache_resource
├── style.css
└── pages/
    ├── accueil.py        # Description, avertissements, indicateurs clés
    ├── carte.py          # Carte des 8 départements, mode scénario signalé
    ├── evolution.py      # Observé contre prédit sur la période de test
    └── explicabilite.py  # Cascades SHAP, rappel non causal, comparaison de départements
```

- Aucun appel HTTP : l'application appelle directement `src/services`.
- Résultats mis en cache avec `@st.cache_data`.

---

## 5. Hébergement gratuit et déploiement

### 5.1 Environnement de développement

```bash
git clone https://github.com/God-s-children/-PulmoAI-Pr-diction-des-risques-respiratoires.git pulmoai
cd pulmoai
python3.11 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
Rscript -e 'renv::restore()'
cp config.example.yaml config/config.yaml        # puis renseigner les paramètres
python scripts/build_artifacts.py                 # après l'entraînement des modèles
streamlit run src/frontend/app.py
```

### 5.2 Mise en ligne (tickets PULMO-064 et PULMO-065)

- **Streamlit Community Cloud** : application créée depuis le dépôt GitHub, fichier principal `src/frontend/app.py`, Python 3.11, dépendances `requirements-app.txt` (allégées : streamlit, pandas, duckdb, xgboost, shap, plotly, folium, streamlit-folium, pyyaml).
- Le fichier `.streamlit/config.toml` est à la racine du dépôt (seul emplacement lu par le service).
- Le dépôt étant privé, l'application occupe l'unique place « privée » de l'offre gratuite et se partage avec une liste de courriels ; elle peut devenir publique si le dépôt l'est.
- Les éventuels secrets sont saisis dans les paramètres de l'application, jamais dans le dépôt.

### 5.3 Déploiement continu (ticket PULMO-066)

- L'application suit la branche `deploy`, et non `main`.
- À chaque envoi sur `main`, le workflow `.github/workflows/deploy.yml` enchaîne : tests Python et R (`ci.yml` appelé par `workflow_call`), test de démarrage des quatre pages avec `streamlit.testing.v1.AppTest`, puis `git push origin HEAD:deploy` avec le jeton `GITHUB_TOKEN`.
- Cette branche remplace la protection de branche, indisponible sur un dépôt privé avec l'offre GitHub gratuite.
- Retour arrière : pousser un commit antérieur sur `deploy`.

### 5.4 Surveillance (tickets PULMO-067 et PULMO-068)

- Moniteur UptimeRobot gratuit toutes les 5 minutes, alerte par courriel après 2 échecs.
- Journaux structurés de l'application, consultables dans le menu Manage app de Streamlit Community Cloud.
- Après le MVP : rapport mensuel de disponibilité produit par GitHub Actions.

### 5.5 Limites des offres gratuites

| Service | Limite | Conséquence pour PulmoAI |
|---------|--------|--------------------------|
| Streamlit Community Cloud | Environ 1 Go de mémoire par application | Dépendances allégées, modèles légers, budget mémoire mesuré |
| Streamlit Community Cloud | Mise en veille sans visite | Réveil en quelques dizaines de secondes, documenté |
| Streamlit Community Cloud | Une seule application privée, pas de domaine personnalisé, serveurs aux États-Unis | Adresse en `.streamlit.app` ; aucune donnée personnelle hébergée |
| GitHub Actions | 2 000 minutes par mois sur un dépôt privé avec l'offre gratuite (illimité sur un dépôt public) | Caches pip et renv, workflows courts, consommation mesurée |
| GitHub Pages | Gratuit uniquement pour un dépôt public | Site publié depuis un dépôt public dédié |
| Conditions des services | Peuvent changer sans préavis | Architecture portable : la couche de services fonctionne aussi derrière une API ou un autre hébergeur |

Les données obtenues par convention avec Santé publique France (après le MVP) ne seront **jamais** déployées sur l'hébergement public gratuit ; elles resteront dans un environnement sécurisé.

---

## 6. Coûts

| Poste | MVP | Après le MVP |
|-------|-----|--------------|
| **Hébergement de l'application** | 0 € (Streamlit Community Cloud) | 0 € tant que les limites suffisent |
| **Nom de domaine** | 0 € (adresse en `.streamlit.app`) | 0 € (`github.io` pour le site) |
| **Intégration continue** | 0 € (GitHub Actions) | 0 € |
| **Surveillance** | 0 € (UptimeRobot gratuit) | 0 € |
| **Sources de données** | 0 € (Odissé, Copernicus, Sentinelles, INSEE, data.gouv.fr, Atmo) | 0 € |
| **Total** | **0 €** | **0 €**, hors frais facultatifs de congrès |

---

## 7. Évolutions prévues

- **API FastAPI** (après le MVP) : envelopper `src/services` dans les points d'accès `/v1/predict`, `/v1/data` et `/v1/explain` lorsqu'un hébergement d'API sera disponible.
- **Mise à jour automatique des données** : workflow GitHub Actions programmé qui relance l'ingestion et reconstruit les artefacts.
- **Multi-régions** : ajout d'Auvergne-Rhône-Alpes (tickets PULMO-069 et PULMO-070), avec un budget mémoire à revérifier.
- **Données quotidiennes** : traitement dans un environnement sécurisé distinct, seuls des résultats agrégés autorisés étant publiés.

---

## 8. Synthèse

- **Données** : Python 3.11, DuckDB, maille département × semaine ISO
- **Statistiques** : R, dlnm, metafor, mixmeta
- **Prédiction** : XGBoost, quantiles, prédiction conforme, SHAP
- **Application** : couche de services Python et Streamlit
- **Hébergement** : Streamlit Community Cloud, GitHub Actions, UptimeRobot, pour un coût de 0 €

---

**Auteur :** Agent IA PulmoAI
**Date :** 9 décembre 2026, révisé le 10 décembre 2026
**Version :** 1.1
