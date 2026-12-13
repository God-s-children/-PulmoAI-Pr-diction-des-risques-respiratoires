"""Schéma GraphQL : prédiction, séries, SHAP, ingestion et abonnement."""

from __future__ import annotations

import hmac
import os
from collections.abc import AsyncGenerator

import strawberry
from strawberry.exceptions import GraphQLError
from strawberry.scalars import JSON
from strawberry.schema.config import StrawberryConfig

from src.api.graphql.bus import abonner, desabonner, publier
from src.api.http import exiger_modeles
from src.services import DonneesIndisponibles, ParametreInvalide
from src.services.data import get_data
from src.services.explain import explain
from src.services.prediction import predict

_CHAMPS_POINT = (
    "taux_asthme",
    "pm25",
    "no2",
    "o3",
    "pollen",
    "temperature",
    "humidity",
    "ira",
    "vacances",
)


def _jeton_valide(info: strawberry.Info) -> bool:
    attendu = os.environ.get("PULMOAI_INGESTION_TOKEN", "")
    recu = info.context["request"].headers.get("authorization", "")
    if recu.lower().startswith("bearer "):
        recu = recu[7:]
    if not attendu or not recu or len(attendu) != len(recu):
        return False
    return hmac.compare_digest(attendu, recu)


def _artefacts(info: strawberry.Info):
    try:
        return exiger_modeles(info.context["request"].app)
    except Exception as exc:
        detail = getattr(exc, "detail", None)
        raise GraphQLError(str(detail or exc)) from exc


def _appel(fonction, *args):
    try:
        return fonction(*args)
    except (ParametreInvalide, DonneesIndisponibles) as exc:
        raise GraphQLError(str(exc)) from exc


@strawberry.type
class IntervallePrediction:
    lower: float
    upper: float


@strawberry.type
class Prediction:
    departement: int
    semaine: str
    taux_predit: float
    intervalle_prediction_90: IntervallePrediction
    scenario: bool


@strawberry.type
class DataPoint:
    semaine: str
    departement: int
    taux_asthme: float | None = None
    pm25: float | None = None
    no2: float | None = None
    o3: float | None = None
    pollen: float | None = None
    temperature: float | None = None
    humidity: float | None = None
    ira: float | None = None
    vacances: float | None = None


@strawberry.type
class Contribution:
    feature: str
    shap_value: float
    feature_value: float | None = None


@strawberry.type
class Explanation:
    departement: int
    semaine: str
    shap_values: JSON
    expected_value: float
    prediction: float
    top_contributors: list[Contribution]


@strawberry.input
class DataFilters:
    start_week: str
    end_week: str
    departement: int | None = None
    variables: list[str] | None = None
    limit: int = 1000
    offset: int = 0


def _prediction(brut: dict) -> Prediction:
    bornes = brut["intervalle_prediction_90"]
    return Prediction(
        departement=brut["departement"],
        semaine=brut["semaine"],
        taux_predit=brut["taux_predit"],
        intervalle_prediction_90=IntervallePrediction(
            lower=bornes["lower"], upper=bornes["upper"]
        ),
        scenario=brut["scenario"],
    )


def query_get_prediction(info: strawberry.Info, departement: int, semaine: str) -> Prediction:
    """Même prepare_features et même modèle que POST /v1/predict."""
    art = _artefacts(info)
    return _prediction(_appel(predict, departement, semaine, None, art))


def query_list_data(info: strawberry.Info, filters: DataFilters) -> list[DataPoint]:
    """Même requêtes paramétrées que GET /v1/data."""
    art = _artefacts(info)
    brut = _appel(
        get_data,
        filters.departement,
        filters.start_week,
        filters.end_week,
        filters.variables,
        filters.limit,
        filters.offset,
        art,
    )
    points = []
    for ligne in brut["donnees"]:
        champs = {nom: ligne.get(nom) for nom in _CHAMPS_POINT}
        points.append(DataPoint(semaine=ligne["semaine"], departement=ligne["departement"], **champs))
    return points


def query_get_explanation(info: strawberry.Info, departement: int, semaine: str) -> Explanation:
    """Même prepare_features et même SHAP que GET /v1/explain."""
    art = _artefacts(info)
    brut = _appel(explain, departement, semaine, None, art)
    return Explanation(
        departement=brut["departement"],
        semaine=brut["semaine"],
        shap_values=brut["shap_values"],
        expected_value=brut["expected_value"],
        prediction=brut["prediction"],
        top_contributors=[Contribution(**item) for item in brut["top_contributors"]],
    )


def signaler_fin_ingestion(departement: int, semaine: str, artefacts) -> Prediction:
    """Publie la prédiction calculée à la fin d'une ingestion, pour ce département."""
    prediction = _prediction(_appel(predict, departement, semaine, None, artefacts))
    publier(departement, prediction)
    return prediction


@strawberry.type
class Query:
    getPrediction: Prediction = strawberry.field(resolver=query_get_prediction)
    listData: list[DataPoint] = strawberry.field(resolver=query_list_data)
    getExplanation: Explanation = strawberry.field(resolver=query_get_explanation)


@strawberry.type
class Mutation:
    @strawberry.mutation(name="triggerIngestion")
    def trigger_ingestion(self, info: strawberry.Info) -> bool:
        if not _jeton_valide(info):
            raise GraphQLError("authentification requise")
        return True


@strawberry.type
class Subscription:
    @strawberry.subscription(name="predictionUpdates")
    async def prediction_updates(self, departement: int) -> AsyncGenerator[Prediction, None]:
        file = abonner(departement)
        try:
            while True:
                yield await file.get()
        finally:
            desabonner(departement, file)


schema = strawberry.Schema(
    query=Query,
    mutation=Mutation,
    subscription=Subscription,
    config=StrawberryConfig(auto_camel_case=False),
)
