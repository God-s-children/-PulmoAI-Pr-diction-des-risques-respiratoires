# REST et GraphQL

Les deux interfaces appellent les mêmes fonctions : `predict`, `get_data` et `explain`. REST reste l'interface de la version 1. GraphQL est ajouté en parallèle sur `/graphql`.

## Ce que GraphQL apporte

Le client choisit les champs. Un seul point d'accès reçoit la requête. L'abonnement `predictionUpdates` pousse une prédiction par WebSocket, au lieu d'interroger le serveur à intervalle fixe. L'introspection du schéma liste les types, dont `IntervallePrediction`.

## Ce que GraphQL coûte

La mise en place est plus longue qu'une route REST. Le cache HTTP s'applique mal à un POST unique. Pour des données hebdomadaires, un abonnement en temps réel est souvent excessif : la série ne change qu'une fois par semaine.

## Décision

REST reste en place. GraphQL reste disponible pour un client qui a un besoin fort de temps réel. La dépréciation de REST n'est pas annoncée. Elle ne le serait, en version 3, que si GraphQL était adopté à la place de REST. Le frontend Streamlit continue d'appeler les services directement. Il peut plus tard choisir l'interrogation REST ou l'abonnement GraphQL.
