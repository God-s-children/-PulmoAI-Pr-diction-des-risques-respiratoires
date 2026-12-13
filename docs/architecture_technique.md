# Architecture technique

Document de reprise du produit minimal viable. Il décrit le chemin des données, les huit tables DuckDB, la couche de services Python appelée par l'application Streamlit, l'hébergement gratuit et la mise en place d'un environnement de développement.

Le taux prédit est un nombre de passages aux urgences pour asthme pour 100 000 passages toutes causes (OSCOUR, même département, même semaine, classe d'âge). La population INSEE est une covariable, pas le dénominateur de ce taux.

## Vue ensemble architecture

PulmoAI relie des sources ouvertes à une application de consultation. Le pipeline local télécharge les séries, les agrège à la maille département × semaine ISO, les fusionne et calcule les retards. La base DuckDB `data/pulmoai.duckdb` conserve le résultat. Les modèles DLNM sont estimés en R. Le modèle servi par l'application est un XGBoost entraîné sur `log(taux + 1)`, accompagné de trois régressions par quantiles (5 %, 50 %, 95 %) et d'un explicateur SHAP.

L'application Streamlit (`src/frontend/app.py`) a quatre pages : Accueil, Carte risque, Évolution temporelle et Explicabilité SHAP. Elle n'appelle pas de serveur HTTP. Chaque page passe par `predict`, `get_data` ou `explain` dans `src/services`. Ces fonctions chargent une seule fois le modèle, les quantiles, l'explicateur et une connexion DuckDB en lecture seule.

```mermaid
flowchart LR
    sources[Sources ouvertes] --> ingestion[src/ingestion]
    ingestion --> traitement[src/processing]
    traitement --> base[(DuckDB)]
    base --> modeles[Modèles XGBoost et SHAP]
    modeles --> artefacts[artifacts/]
    artefacts --> application[Application Streamlit]
    application --> services[src/services]
    services --> base
    services --> modeles
```

## Schéma DuckDB

Le schéma est `src/db/schema.sql` (PULMO-018). Le chargement est `python src/db/import_data.py --config config/config.yaml` (PULMO-019). Le détail des colonnes est dans [schema_bdd.md](schema_bdd.md) et [features.md](features.md).

Les huit tables partagent les conventions suivantes.

| Élément | Règle |
|---|---|
| Clé primaire | `id INTEGER`, séquence `seq_<table>` |
| Unicité | `UNIQUE (departement, semaine)` : une ligne par département et par semaine |
| `departement` | `VARCHAR(2)`, limité aux codes 75, 77, 78, 91, 92, 93, 94 et 95 |
| `semaine` | `DATE` du lundi ISO, `CHECK (isodow(semaine) = 1)` |
| `semaine_iso` | `VARCHAR(8)` au format AAAA-Www |

La période sanitaire va de 2021-W01 à 2026-W49, soit 309 semaines. Huit départements donnent 2472 lignes pour les tables sources de cette période. La table `features` retire les quatre premières semaines, nécessaires aux retards : 2440 lignes (2021-W05 à 2026-W49). L'ordre de grandeur retenu au cadrage du ticket, avant ce recalcul, était d'environ 2900 lignes. La table `covid` commence en 2020-W01 et compte davantage de lignes que les sept autres.

| Table | Colonnes principales | Unicité | Volumétrie |
|---|---|---|---|
| `oscour` | `taux_passages_asthme_sau`, `z_score`, `is_outlier`, `is_masked`, `is_imputed` | département + semaine | 2472 |
| `pollution` | `pm25_mean`, `no2_mean`, `o3_mean` et les écarts types | département + semaine | 2472 |
| `meteo` | `temperature_mean`, `humidity_mean` et les écarts types | département + semaine | 2472 |
| `sentinelles` | `ira_incidence_regional`, `source` | département + semaine | 2472 |
| `vacances` | `zone`, `vacances` | département + semaine | 2472 |
| `feries` | `ferie` | département + semaine | 2472 |
| `covid` | `periode_covid` | département + semaine | à partir de 2020-W01 |
| `features` | `taux_asthme`, polluants, météo, pollen, retards, moyennes mobiles, `week_of_year_sin`, `week_of_year_cos` | département + semaine ; clé étrangère vers `oscour` | 2440, environ 2900 au cadrage |

`features` est la seule table en clé étrangère : `(departement, semaine)` référence `oscour`. Les autres tables sources restent indépendantes, car certaines semaines existent sans passage sanitaire. Le pollen et la population n'ont pas de table propre : leurs colonnes sont dans `features`.

## Couche de services

Le paquet `src/services` expose trois fonctions. Les exceptions publiques sont dans `src/services/__init__.py`.

| Exception | Quand elle est levée |
|---|---|
| `ParametreInvalide` | Département hors Île-de-France, semaine mal formée ou inexistante, scénario inconnu, variable de `get_data` inconnue, `limit` ou `offset` illégal, `start_week` postérieure à `end_week` |
| `DonneesIndisponibles` | Modèle, métadonnées ou base absents, base illisible, historique manquant pour le département et la semaine, erreur DuckDB à la lecture |

`load_artifacts()` ouvre `xgboost_v1.pkl`, `xgboost_q05_v1.pkl`, `xgboost_q50_v1.pkl`, `xgboost_q95_v1.pkl`, `shap_explainer_v1.pkl`, `xgboost_v1_metadata.json` et la base. Les chemins viennent de `config/config.yaml` : `chemins.models` (`models/`) et `chemins.database` (`data/pulmoai.duckdb`). Le second appel avec la racine par défaut réutilise le même chargement.

### `predict`

```python
def predict(departement, semaine, overrides=None) -> dict
```

| Paramètre | Rôle |
|---|---|
| `departement` | Code parmi 75, 77, 78, 91, 92, 93, 94, 95. Un entier 75 est accepté. |
| `semaine` | Semaine ISO `AAAA-Www`, par exemple `2025-W10`. |
| `overrides` | Dictionnaire optionnel. Clés admises : `pm25`, `no2`, `o3`, `temperature`, `humidity`. `None` ou `{}` laisse l'historique inchangé. |

Valeur de retour : `departement` (entier), `semaine`, `taux_predit` (pour 100 000 passages), `intervalle_prediction_90` avec `lower` et `upper`, `scenario` (booléen) et `timestamp_prediction` (ISO 8601, UTC). La cible du modèle est `log(taux + 1)`. Le taux affiché est `exp(y) - 1`, ramené à 0 s'il est négatif. Les bornes viennent des quantiles 5 % et 95 %, puis sont ramenées de part et d'autre du taux central pour que `lower` ≤ `taux_predit` ≤ `upper`.

### `get_data`

```python
def get_data(departement, start_week, end_week, variables=None, limit=1000, offset=0) -> dict
```

| Paramètre | Rôle |
|---|---|
| `departement` | Un code, ou `None` pour les huit départements. |
| `start_week`, `end_week` | Bornes inclusives au format `AAAA-Www`. |
| `variables` | Noms courts. Défaut : `taux_asthme`, `pm25`, `no2`, `o3`. Autres noms admis : `pollen`, `temperature`, `humidity`, `ira`, `vacances`. |
| `limit` | Entier de 1 à 5000. Défaut 1000. |
| `offset` | Entier ≥ 0. |

Valeur de retour : `donnees` (liste de dictionnaires avec `semaine`, `departement` et les variables demandées), `total`, `limit` et `offset`. Les valeurs manquantes deviennent `None`. Le filtre et la pagination sont des paramètres de la requête, jamais une chaîne assemblée depuis l'appelant.

### `explain`

```python
def explain(departement, semaine, overrides=None) -> dict
```

Les paramètres sont ceux de `predict`. Valeur de retour : `departement`, `semaine`, `shap_values` (dictionnaire variable → contribution), `expected_value`, `prediction` et `top_contributors` (dix éléments au plus, triés par valeur absolue décroissante). `prediction` et les contributions sont sur `log(taux + 1)`. Pour une ligne, la valeur de base plus la somme des contributions égale la prédiction du modèle.

### Exemples d'appel

Depuis la racine du projet, avec la base et les modèles accessibles aux chemins de la configuration :

```python
from src.services.prediction import predict
from src.services.data import get_data
from src.services.explain import explain

prediction = predict("75", "2025-W10")
series = get_data(
    "75",
    "2025-W01",
    "2025-W10",
    variables=["taux_asthme", "pm25"],
    limit=100,
    offset=0,
)
explication = explain("75", "2025-W10", overrides={"pm25": 25.0})
```

`prediction["taux_predit"]` est le taux central. `series["donnees"]` est la page demandée et `series["total"]` le nombre de lignes qui passent le filtre. `explication["top_contributors"]` donne les dix plus fortes contributions de la semaine.

## Hébergement gratuit

L'application du produit minimal viable est hébergée sur Streamlit Community Cloud, reliée au dépôt GitHub. L'adresse est en `.streamlit.app` et le service fournit HTTPS. Le fichier lancé est `src/frontend/app.py`, en Python 3.11, avec les dépendances de `requirements-app.txt` une fois ce fichier ajouté (PULMO-064).

Limites de l'offre gratuite retenues pour le projet :

- mémoire d'environ 1 Go par application ;
- mise en veille après une période sans visite, puis redémarrage en quelques dizaines de secondes ;
- une seule application privée, les applications publiques étant sans quota sur cette offre ;
- absence de domaine personnalisé ;
- serveurs situés aux États-Unis.

Il n'y a pas de service payant dans ce produit minimal : pas de serveur à administrer, pas de base distante. L'application lit ses fichiers dans le dépôt.

La branche `deploy` est celle que l'application en ligne suit. GitHub Actions l'avance depuis `main` après la réussite des tests (PULMO-066). Le workflow `python-ci` de `.github/workflows/ci.yml` est déjà appelable par `workflow_call`, ce qui permet au workflow de déploiement de le réutiliser.

Le dossier `artifacts/` contient les fichiers dont l'application hébergée a besoin : modèle principal, trois modèles de quantiles, explicateur SHAP, métadonnées, base `pulmoai.duckdb` et contours des départements. `scripts/build_artifacts.py` les copie depuis `models/` et `data/`, et refuse un fichier de plus de 50 Mo. L'ensemble visé reste sous 200 Mo. Aujourd'hui, `load_artifacts()` lit encore `models/` et `data/pulmoai.duckdb`, exclus du dépôt par `.gitignore`. La bascule de lecture vers `artifacts/` fait partie de la préparation du dépôt (PULMO-064).

La surveillance est faite avec UptimeRobot sur l'offre gratuite : interrogation de l'adresse et courriel en cas d'indisponibilité (PULMO-067). Une application privée ne laisse voir que la page de connexion du service. Une application endormie faute de visites n'est pas une panne. Les journaux se lisent dans le menu Manage app de Streamlit Community Cloud.

## Stack technique

Versions épinglées dans `requirements.txt` et `renv.lock` au moment de la rédaction.

| Composant | Technologie | Version | Rôle |
|---|---|---|---|
| Ingestion | Python 3.11, requests, pandas | Python 3.11, requests 2.34.2, pandas 3.1.2 | Téléchargement Odissé, CAMS, ERA5, Sentinelles, calendriers et population |
| Traitement | Python, pandas | pandas 3.1.2 | Nettoyage, fusion département × semaine et variables dérivées |
| Base de données | DuckDB | 2.0.1 | Fichier analytique, sans serveur |
| Apprentissage | XGBoost, MAPIE, scikit-learn | XGBoost 3.2.0, MAPIE 1.6.0, scikit-learn 1.9.1 | Prévision, intervalles conformes, validation. SHAP 0.51.0 fournit les contributions |
| Causal | R 4.3 ou supérieur, dlnm, metafor, mixmeta | R 4.6.2, dlnm 2.4.10, metafor 5.2-1, mixmeta 1.2.2 | Modèles DLNM, méta-analyse et sensibilité |
| Couche de services | Python | 3.11 | `predict`, `get_data` et `explain` |
| Frontend | Streamlit | 1.68.0 | Quatre pages, Plotly 7.2.0 et Folium 1.0.0 |
| Intégration continue | GitHub Actions, pytest, ruff | pytest 9.2.0, ruff 0.17.6 | `python-ci` et `r-ci` sur `main` et sur les pull requests |
| Hébergement | Streamlit Community Cloud | offre gratuite | Application en ligne depuis GitHub |
| Surveillance | UptimeRobot | offre gratuite | Disponibilité et alerte par courriel |

## Diagrammes

Le premier diagramme suit une prédiction, de l'utilisateur jusqu'à l'affichage. Le second reprend le flux des données, de l'ingestion jusqu'à l'application.

```mermaid
sequenceDiagram
    participant Utilisateur
    participant Page as Page Streamlit
    participant Services as Couche de services
    participant Modele as Modèle XGBoost
    Utilisateur->>Page: Département et semaine
    Page->>Services: predict(departement, semaine)
    Services->>Modele: Ligne de variables sur log(taux + 1)
    Modele-->>Services: Taux central et quantiles 5 % et 95 %
    Services-->>Page: taux_predit et intervalle à 90 %
    Page-->>Utilisateur: Affichage du taux et de l'intervalle
```

```mermaid
flowchart TD
    ingestion[Ingestion des sources ouvertes] --> base[(Base DuckDB)]
    base --> modeles[Entraînement des modèles]
    modeles --> artefacts[Dossier artifacts/]
    artefacts --> application[Application Streamlit]
    application --> services[Couche de services]
    services --> base
    services --> artefacts
```

## Instructions développeurs

Dépôt : `https://github.com/God-s-children/-PulmoAI-Pr-diction-des-risques-respiratoires`.

Mise en place, depuis un interpréteur de commandes Unix :

```bash
git clone https://github.com/God-s-children/-PulmoAI-Pr-diction-des-risques-respiratoires.git
cd -- -PulmoAI-Pr-diction-des-risques-respiratoires
python3.11 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
Rscript -e 'renv::restore()'
python scripts/build_artifacts.py
```

`python scripts/build_artifacts.py` assemble le dossier `artifacts/` (PULMO-064). Tant que ce script n'est pas dans la branche, les modèles restent dans `models/` et la base dans `data/pulmoai.duckdb`, aux chemins de `config/config.yaml`.

Lancement des tests et de l'application, depuis la racine, environnement activé :

```bash
pytest
streamlit run src/frontend/app.py
```

Sous Windows, l'environnement du dépôt s'active avec `.\venv\Scripts\Activate.ps1` et les mêmes commandes `pip`, `pytest` et `streamlit` s'y lancent. `pytest` mesure la couverture de `src` (seuil du dépôt : 50 %). Le style Python se contrôle avec `ruff check src/ tests/`.

Les secrets ne vont pas dans le dépôt. `.streamlit/secrets.toml` est ignoré. Les identifiants Copernicus ou Odissé restent dans la configuration locale, hors de Git.

## Évolutions prévues

L'API FastAPI (PULMO-048 à PULMO-051, tests PULMO-060) vient après le produit minimal viable. Elle enveloppera les trois fonctions déjà écrites : un `POST` de prédiction autour de `predict`, un `GET` de séries autour de `get_data`, un `GET` d'explication autour de `explain`. Les schémas de réponse et les codes HTTP seront ceux de ces tickets. L'application Streamlit continuera d'appeler les services directement.

Pour l'héberger, il faudra un processus Python durable, une adresse HTTPS et assez de mémoire pour charger les mêmes artefacts que l'application. L'offre retenue aujourd'hui ne lance qu'une application Streamlit. Le jour où un hébergement d'API est disponible, le même dossier `artifacts/` et la même couche de services évitent de réentraîner les modèles.

Ensuite, hors de ce document : le guide utilisateur (PULMO-062) et la documentation méthodologique des modèles (PULMO-063).

## Références

- Schéma complet : [schema_bdd.md](schema_bdd.md), script `src/db/schema.sql`
- Variables du jeu de modélisation : [features.md](features.md)
- Principes et pile déjà posés : [04_architecture.md](04_architecture.md)
- Usage du modèle exporté : [model_usage.md](model_usage.md)
- Services : `src/services/prediction.py`, `src/services/data.py`, `src/services/explain.py`, `src/services/models.py`
- Application : `src/frontend/app.py`
- Tickets : PULMO-018, PULMO-019, PULMO-064, PULMO-065, PULMO-066, PULMO-067, PULMO-078
