# Mise à jour automatique

Chaque lundi à 06:00 UTC, le workflow `.github/workflows/actualiser.yml` interroge Odissé. S'il n'y a pas de semaine plus récente que `periode.fin` dans `config/config.yaml`, il s'arrête. Le modèle affiché ne change pas.

S'il y a une semaine nouvelle et que le secret `CDSAPI_KEY` est défini, le workflow reprend la collecte, reconstruit les variables, réentraîne XGBoost (50 tirages), les quantiles et SHAP, puis importe la base. Les fichiers déjà présents dans le cache du workflow ne sont pas retéléchargés. La même clé sert à CAMS et à ERA5. Elle se pose dans les secrets du dépôt, pas dans les fichiers.

Le modèle en ligne n'est remplacé que si la nouvelle erreur absolue moyenne sur le jeu de test ne dépasse pas 115 % de celle des artefacts actuels. Sinon les artefacts restent, et `periode.fin` revient en arrière. Sans `CDSAPI_KEY`, le workflow le signale et laisse le modèle tel qu'il est.

Un envoi sur `main` déclenche ensuite `.github/workflows/deploy.yml`. Après les tests, la branche `deploy` avance. Streamlit, s'il suit `deploy`, redémarre et charge les nouveaux fichiers. Le cache de l'application est vide à ce redémarrage.

Le workflow peut aussi être lancé à la main : Actions, Actualiser, Run workflow.
