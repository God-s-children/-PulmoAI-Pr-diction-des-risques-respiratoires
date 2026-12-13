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

L'objectif est une exécution complète en moins de 15 minutes. Le run [49109460039](https://github.com/God-s-children/-PulmoAI-Pr-diction-des-risques-respiratoires/actions/runs/49109460039), le 13 décembre 2026, a duré 4 min 49 s, de 12:27:32 à 12:32:21 UTC. Les travaux ont pris 3 min 40 s (python-ci), 1 min 57 s (r-ci), 55 s (smoke) et 7 s (promote). GitHub compte les minutes de chaque travail : environ 7 minutes pour cette exécution. Une fois par jour, cela fait environ 210 minutes sur les 2000 minutes gratuites d'un dépôt privé. Le run 49107991912, avant le correctif de collecte, a échoué au test de fumée en 2 min 58 s et n'a pas avancé `deploy`.

## Réglage Streamlit

Dans les paramètres de l'application, la branche suivie doit être `deploy`. Ce réglage se fait dans Streamlit Community Cloud. Il n'est pas dans le dépôt. L'adresse https://pulmoai.streamlit.app répond, avec une redirection vers l'authentification. Cette exécution n'a pas ouvert les paramètres de l'application.
