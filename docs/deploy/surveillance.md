# Surveillance de la disponibilité

L'application est privée : https://pulmoai.streamlit.app répond par une redirection vers la page de connexion de Streamlit. Un moniteur externe peut donc vérifier que le service répond, pas que les quatre pages s'affichent. Le test de fumée `tests/test_app_smoke.py` vérifie le démarrage de chaque version avant qu'elle n'avance sur la branche `deploy`.

## Moniteur

Aucun compte UptimeRobot n'est créé dans ce dépôt, et aucun secret `UPTIMEROBOT_API_KEY` n'est présent (`gh secret list` est vide). Le moniteur décrit ci-dessous n'est donc pas actif. Quand le compte gratuit existera, sans carte bancaire :

1. Créer un moniteur HTTPS sur `https://pulmoai.streamlit.app`.
2. Intervalle : 5 minutes.
3. Type de vérification : code de réponse. Un code 303 vers la page de connexion est une réponse du service, pas une panne de l'application. Ne pas exiger un mot du contenu des pages : l'application privée ne le renvoie pas sans session.
4. Alerte par courriel à l'administrateur après 2 échecs consécutifs.

Aucun test d'alerte n'a été envoyé : il n'y a pas de moniteur.

## Mise en veille et panne

Une application sans visite est mise en veille. Le premier chargement suivant prend quelques dizaines de secondes. Ce n'est pas une panne, et le moniteur peut le signaler à tort si le réveil dépasse le délai de la sonde. Une panne est une erreur au démarrage, un échec d'installation ou un processus qui ne répond plus après un redémarrage.

## Journaux

Manage app, puis Logs, affiche la sortie. L'application écrit, via le journal `pulmoai.app` :

- `page=<nom> duree_ms=<durée>` quand une page s'affiche ;
- la pile d'exception, avec le même préfixe `page=<nom>`, si le rendu échoue.

Ces lignes ne contiennent ni département, ni semaine, ni adresse de courriel.

## Redémarrage

Manage app, puis Reboot, relance le processus. À utiliser après un correctif déjà présent sur la branche `deploy`, ou si le processus ne répond plus.

## Alerte non reçue

Vérifier que l'adresse de courriel du compte de surveillance est confirmée, que le moniteur n'est pas en pause, et que le dossier de courrier indésirable ne filtre pas l'expéditeur. Deux échecs consécutifs sont nécessaires avant l'envoi. Une seule sonde en échec ne produit pas de message.
