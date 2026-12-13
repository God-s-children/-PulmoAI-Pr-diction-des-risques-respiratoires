# GraphQL

## Motivation

REST impose un point d'accès par ressource. GraphQL laisse le client nommer les champs et permet un abonnement WebSocket. Les données de PulmoAI sont hebdomadaires : l'abonnement ne remplace pas REST, il s'ajoute.

## Architecture

Strawberry expose le schéma sur FastAPI, route `/graphql`, via `GraphQLRouter`. Les résolveurs appellent `predict`, `get_data` et `explain`, donc la même `prepare_features` et les mêmes requêtes paramétrées que REST. La publication tient dans le processus, en mémoire (`src/api/graphql/bus.py`). Redis serait le relais si plusieurs processus devaient partager les abonnements WebSocket. Ce n'est pas le cas : l'API tient dans un processus, et aucun Redis n'est démarré.

## Schéma

Types : `Prediction` (`departement`, `semaine`, `taux_predit`, `intervalle_prediction_90`, `scenario`), `IntervallePrediction`, `DataPoint`, `Explanation`, `DataFilters`.

Requêtes : `getPrediction(departement, semaine)`, `listData(filters)`, `getExplanation(departement, semaine)`.

Mutation : `triggerIngestion`. Elle renvoie vrai seulement si l'en-tête `Authorization: Bearer` correspond à la variable d'environnement `PULMOAI_INGESTION_TOKEN`. Sans jeton, la réponse est une erreur `authentification requise`. La mutation ne télécharge pas les sources.

Abonnement : `predictionUpdates(departement)`. À la fin d'une ingestion, `signaler_fin_ingestion` calcule la prédiction et la publie. Les clients WebSocket abonnés à ce département la reçoivent.

## Exemples

Prédiction :

```graphql
query {
  getPrediction(departement: 75, semaine: "2024-W10") {
    taux_predit
    intervalle_prediction_90 { lower upper }
    scenario
  }
}
```

Abonnement :

```graphql
subscription {
  predictionUpdates(departement: 75) {
    semaine
    taux_predit
  }
}
```

Le protocole du WebSocket est `graphql-transport-ws`.

## Client

Un client React peut utiliser Apollo Client, avec un lien HTTP pour les requêtes et un lien WebSocket pour `predictionUpdates`. Streamlit n'a pas de client Apollo : un WebSocket vers `/graphql` suffit, avec le même protocole. Le frontend actuel ne branche ni l'un ni l'autre.

## Feuille de route

Version 1 : REST seul, déjà en service. Version 2 : GraphQL en parallèle, sans retirer REST. Version 3 : dépréciation de REST seulement si GraphQL est adopté. Cette dépréciation n'est pas décidée.
