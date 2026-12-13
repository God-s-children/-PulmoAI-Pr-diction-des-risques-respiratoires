# Déploiement continu

Streamlit Community Cloud redéploie l'application à chaque envoi sur la branche qu'elle suit. Cette branche doit être `deploy`, pas `main`. Le workflow `.github/workflows/deploy.yml` n'avance `deploy` qu'après la réussite de l'intégration continue et du test de fumée.

## Enchaînement

1. Un envoi sur `main` déclenche le workflow.
2. Le travail `test` appelle `.github/workflows/ci.yml`.
3. Le travail `smoke` installe `requirements-app.txt` et lance `pytest tests/test_app_smoke.py`. Le test charge les quatre pages avec `AppTest`, à partir des fichiers de `artifacts/`, sans accès réseau. `tests/conftest.py` n'importe FastAPI que dans le client HTTP des tests d'API, pour que cette installation sans FastAPI puisse collecter le test.
4. Le travail `promote` a `permissions: contents: write`. Il exécute `git push origin HEAD:deploy`, sans `--force`. Le jeton est `GITHUB_TOKEN`.

Si `test` ou `smoke` échoue, `promote` ne part pas. `deploy` reste sur le dernier commit qui a réussi.

## Retour arrière

La seule poussée forcée prévue est un retour arrière :

```bash
git push origin <commit>:deploy --force-with-lease
```

`<commit>` est un commit antérieur qui avait déjà passé les tests.

## Durée

L'objectif est une exécution complète en moins de 15 minutes. La durée réelle est celle du journal GitHub Actions (`gh run list --workflow=deploy.yml`). Elle n'est pas encore mesurée : le workflow n'a pas encore tourné sur `main`. Le cache pip de `actions/setup-python` et le cache renv du workflow d'intégration continue limitent les minutes. L'offre gratuite d'un dépôt privé inclut 2000 minutes par mois. Une exécution de 15 minutes, une fois par jour, consomme environ 450 minutes par mois.

## Réglage Streamlit

Dans les paramètres de l'application, la branche suivie doit être `deploy`. Ce réglage se fait dans Streamlit Community Cloud. Il n'est pas dans le dépôt. L'adresse https://pulmoai.streamlit.app répond, avec une redirection vers l'authentification. Cette exécution n'a pas ouvert les paramètres de l'application.
