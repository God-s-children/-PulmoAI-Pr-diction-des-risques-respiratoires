# Budget mémoire

L'hébergement gratuit offre environ 1 Go par application. Deux mesures tiennent sous les plafonds du projet.

## Chargement des modèles

Mesure du 12/12/2026, ticket PULMO-078. Le chargement unique de `load_artifacts()` (modèle principal, trois modèles de quantiles, explicateur SHAP, métadonnées et connexion DuckDB en lecture seule) doit rester sous 700 Mo.

Sous Windows, la mémoire résidente est la taille du jeu de travail du processus, lue avec `GetProcessMemoryInfo` juste après `load_artifacts()` dans un interpréteur neuf :

```powershell
.\venv\Scripts\python.exe -c "from src.services.models import load_artifacts, memoire_residente_mo; load_artifacts(); print(round(memoire_residente_mo(), 1), 'Mo')"
```

Résultat : **369,5 Mo**.

Sous Linux, la même fonction lit `ru_maxrss` (kilo-octets) :

```bash
python -c "import resource; from src.services.models import load_artifacts; load_artifacts(); print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, 'Mo')"
```

## Quatre pages de l'application

Mesure du 13/12/2026, ticket PULMO-064. Environnement neuf : Python 3.11, `python -m venv`, puis uniquement `pip install -r requirements-app.txt`. Lancement :

```text
streamlit run src/frontend/app.py --server.headless true
```

Les quatre pages ont été ouvertes dans l'ordre : Accueil, Carte risque, Évolution temporelle, Explicabilité SHAP. Les modèles et la base venaient de `artifacts/` (7,81 Mo sur le disque).

Mémoire résidente du processus, ensemble de travail Windows, après ces quatre pages : **466 Mo**.

Le plafond pour cette mesure est 800 Mo. La mesure est en dessous.
