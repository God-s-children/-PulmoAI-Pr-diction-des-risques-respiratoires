"""Schémas des requêtes et des réponses HTTP (PULMO-049, PULMO-050, PULMO-051)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.services.data import COLONNES, VARIABLES_DEFAUT
from src.services.features import DEPARTEMENTS, MOTIF_SEMAINE


def _departement(valeur: int) -> int:
    if str(valeur) not in DEPARTEMENTS:
        raise ValueError("département hors d'Île-de-France")
    return valeur


def _semaine(valeur: str) -> str:
    if MOTIF_SEMAINE.fullmatch(valeur) is None:
        raise ValueError("semaine au format AAAA-Www")
    return valeur


class IntervallePrediction(BaseModel):
    lower: float
    upper: float


class PredictionRequest(BaseModel):
    departement: int
    semaine: str
    pm25: float | None = None
    no2: float | None = None
    o3: float | None = None
    temperature: float | None = None
    humidity: float | None = None

    @field_validator("departement")
    @classmethod
    def departement_idf(cls, valeur: int) -> int:
        return _departement(valeur)

    @field_validator("semaine")
    @classmethod
    def semaine_iso(cls, valeur: str) -> str:
        return _semaine(valeur)

    @field_validator("pm25", "no2", "o3")
    @classmethod
    def polluant_positif(cls, valeur: float | None) -> float | None:
        if valeur is not None and valeur < 0:
            raise ValueError("la concentration est positive ou nulle")
        return valeur

    @field_validator("humidity")
    @classmethod
    def humidite_borne(cls, valeur: float | None) -> float | None:
        if valeur is not None and not 0 <= valeur <= 100:
            raise ValueError("l'humidité est entre 0 et 100")
        return valeur

    def scenario(self) -> dict[str, float] | None:
        champs = {
            nom: getattr(self, nom)
            for nom in ("pm25", "no2", "o3", "temperature", "humidity")
            if getattr(self, nom) is not None
        }
        return champs or None


class PredictionResponse(BaseModel):
    departement: int
    semaine: str
    taux_predit: float
    intervalle_prediction_90: IntervallePrediction
    scenario: bool
    timestamp_prediction: str


class DataQuery(BaseModel):
    departement: int | None = None
    start_week: str
    end_week: str
    variables: list[str] = Field(default_factory=lambda: list(VARIABLES_DEFAUT))
    limit: int = Field(default=1000, ge=1, le=5000)
    offset: int = Field(default=0, ge=0)

    @field_validator("departement")
    @classmethod
    def departement_idf(cls, valeur: int | None) -> int | None:
        if valeur is None:
            return None
        return _departement(valeur)

    @field_validator("start_week", "end_week")
    @classmethod
    def semaine_iso(cls, valeur: str) -> str:
        return _semaine(valeur)

    @field_validator("variables")
    @classmethod
    def variables_connues(cls, valeur: list[str]) -> list[str]:
        if not valeur:
            raise ValueError("la liste de variables est vide")
        if len(set(valeur)) != len(valeur):
            raise ValueError("variables en double")
        inconnues = [nom for nom in valeur if nom not in COLONNES]
        if inconnues:
            raise ValueError(f"variable inconnue : {inconnues}")
        return valeur


class DataPoint(BaseModel):
    model_config = ConfigDict(extra="ignore")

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


class Contribution(BaseModel):
    feature: str
    shap_value: float
    feature_value: float | None = None


class ExplainResponse(BaseModel):
    departement: int
    semaine: str
    shap_values: dict[str, float]
    expected_value: float
    prediction: float
    top_contributors: list[Contribution]
