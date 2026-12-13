# Mettre PulmoAI en ligne

L'application est une application Streamlit. Streamlit Community Cloud la lance depuis GitHub, en HTTPS, sans nom de domaine à acheter.

Adresse observée : https://pulmoai.streamlit.app

Le 13 décembre 2026, `curl -sI https://pulmoai.streamlit.app` a répondu `HTTP/1.1 303 See Other` avec une redirection vers `https://share.streamlit.io/-/auth/app`. L'application est donc privée. Cette exécution n'avait pas de session Streamlit. Les quatre pages, les journaux de Manage app et le temps de réveil après mise en veille n'ont pas été ouverts.

## Créer l'application

1. Ouvrez [share.streamlit.io](https://share.streamlit.io) avec le compte GitHub qui a accès au dépôt.
2. Créez l'application depuis `God-s-children/-PulmoAI-Pr-diction-des-risques-respiratoires`.
3. Branche suivie : `deploy`, après la mise en place du déploiement continu. Avant cette branche, `main` sert de point de départ.
4. Fichier principal : `src/frontend/app.py`.
5. Python 3.11 dans les paramètres avancés.
6. Fichier de dépendances : `requirements-app.txt`.
7. Adresse : `pulmoai.streamlit.app` si elle est libre. Elle répond déjà. Ne la recréez pas.

## Visibilité

Le dépôt est privé. L'offre gratuite n'autorise qu'une application privée. Partagez-la avec des adresses de courriel depuis les paramètres. Si le dépôt devient public, l'application peut devenir publique. Aucun secret n'est requis pour lire les artefacts versionnés. N'en mettez pas dans le dépôt. S'il en faut un plus tard, saisissez-le dans les secrets de l'application.

## Redémarrer et lire les journaux

Manage app, puis Reboot, relance le processus. Manage app, puis Logs, affiche la sortie. L'application écrit `page=<nom> duree_ms=<durée>` avec le journal `pulmoai.app`. Ces lignes ne contiennent pas de donnée personnelle.

Une application sans visite est mise en veille. Ce n'est pas une panne. Le premier chargement suivant prend quelques dizaines de secondes.

## Dépannage

Une erreur d'installation vient en général d'un paquet absent de `requirements-app.txt`. Ajoutez-le, laissez les tests de `main` réussir, puis laissez la branche `deploy` avancer.

Un dépassement de mémoire se voit dans les journaux après le chargement des modèles. Le plafond visé est décrit dans `docs/deploy/budget_memoire.md`.
