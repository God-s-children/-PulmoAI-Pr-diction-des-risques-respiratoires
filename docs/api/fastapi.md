# API FastAPI

L'application Streamlit appelle `src.services` directement. Cette API expose les mêmes opérations à d'autres clients. Elle n'est pas lancée par Streamlit Community Cloud.

Depuis la racine du dépôt :

```bash
uvicorn src.api.main:app
```

La documentation interactive est sur `/docs`. Les routes sont :

| Méthode | Chemin | Rôle |
| --- | --- | --- |
| GET | `/health` | Sonde de vie, toujours 200 |
| POST | `/v1/predict` | Taux prédit et intervalle à 90 % |
| GET | `/v1/data` | Séries filtrées, paginées |
| GET | `/v1/explain` | Valeurs SHAP d'une semaine |

`POST /v1/predict` lit l'historique du département dans DuckDB. Le corps peut remplacer les expositions de la semaine demandée. `scenario` vaut alors `true`.

Si les modèles ne se chargent pas au démarrage, les trois routes métier répondent 503. `/health` répond 200.
