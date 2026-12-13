"""Chargement et validation du fichier config/config.yaml (PULMO-005).

Usage :
    from src.config.load_config import load_config
    config = load_config()
    config["departements"]  # ['75', '77', ...]
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    ValidationError,
    field_validator,
    model_validator,
)

RACINE = Path(__file__).resolve().parents[2]
CHEMIN_DEFAUT = RACINE / "config" / "config.yaml"

DEPARTEMENTS_IDF = {"75", "77", "78", "91", "92", "93", "94", "95"}
MOTIF_SEMAINE = re.compile(r"^(\d{4})-W(\d{2})$")


class ConfigError(Exception):
    """Configuration absente, illisible ou invalide."""


def _verifier_semaine(valeur: str) -> str:
    """Vérifie le format ISO AAAA-Www et que le numéro de semaine existe."""
    correspondance = MOTIF_SEMAINE.match(valeur)
    if not correspondance:
        raise ValueError(f"semaine '{valeur}' : format attendu AAAA-Www, par exemple 2020-W01")
    annee, semaine = int(correspondance[1]), int(correspondance[2])
    # Le 28 décembre appartient toujours à la dernière semaine ISO de l'année.
    nb_semaines = date(annee, 12, 28).isocalendar().week
    if not 1 <= semaine <= nb_semaines:
        raise ValueError(f"semaine '{valeur}' : l'année {annee} compte {nb_semaines} semaines ISO")
    return valeur


class _Strict(BaseModel):
    """Base commune : champs inconnus refusés, aucune conversion de type implicite."""

    model_config = ConfigDict(extra="forbid", strict=True)


class Projet(_Strict):
    nom: str
    region: str


class Periode(_Strict):
    debut: str
    fin: str

    _semaines = field_validator("debut", "fin")(_verifier_semaine)

    @model_validator(mode="after")
    def _ordre(self) -> Periode:
        if self.debut > self.fin:
            raise ValueError(f"periode : debut {self.debut} postérieur à fin {self.fin}")
        return self


class Apis(_Strict):
    model_config = ConfigDict(extra="forbid", strict=False)  # URL fournies en chaînes

    odisse: HttpUrl
    atmo: HttpUrl
    era5_cds: HttpUrl
    cams_ads: HttpUrl
    sentinelles: HttpUrl
    insee: HttpUrl


class Chemins(_Strict):
    data_raw: str
    data_interim: str
    data_clean: str
    data_processed: str
    database: str
    models: str
    artifacts: str
    logs: str
    figures: str
    rapports: str


class Cen(_Strict):
    pm25: float = Field(ge=0)
    no2: float = Field(ge=0)
    o3: float = Field(ge=0)


class Dlnm(_Strict):
    lags_max: int = Field(ge=1, le=52)
    argvar_fun: Literal["ns", "bs", "lin", "poly"]
    argvar_df: int = Field(ge=1)
    arglag_fun: Literal["poly", "ns", "strata", "integer"]
    arglag_degree: int = Field(ge=1)
    time_df_per_year: int = Field(ge=1)
    family: Literal["gaussian", "quasipoisson"]
    cen: Cen

    @model_validator(mode="after")
    def _degre_compatible(self) -> Dlnm:
        # Un polynôme de degré d a d + 1 coefficients ; les retards 0..lags_max
        # n'offrent que lags_max + 1 points : il faut donc d <= lags_max.
        if self.arglag_degree > self.lags_max:
            raise ValueError(
                f"dlnm : arglag_degree ({self.arglag_degree}) ne peut pas dépasser "
                f"lags_max ({self.lags_max})"
            )
        return self


class Xgboost(_Strict):
    n_estimators: int = Field(ge=1)
    max_depth: int = Field(ge=1)
    learning_rate: float = Field(gt=0, le=1)
    subsample: float = Field(gt=0, le=1)
    random_state: int


class Decoupage(_Strict):
    fin_entrainement: str
    debut_test: str

    _semaines = field_validator("fin_entrainement", "debut_test")(_verifier_semaine)

    @model_validator(mode="after")
    def _sans_chevauchement(self) -> Decoupage:
        if self.debut_test <= self.fin_entrainement:
            raise ValueError("decoupage : debut_test doit suivre fin_entrainement")
        return self


class Config(_Strict):
    projet: Projet
    departements: list[str] = Field(min_length=8, max_length=8)
    periode: Periode
    apis: Apis
    chemins: Chemins
    dlnm: Dlnm
    xgboost: Xgboost
    decoupage: Decoupage

    @field_validator("departements")
    @classmethod
    def _departements_idf(cls, valeur: list[str]) -> list[str]:
        if len(set(valeur)) != len(valeur):
            raise ValueError("departements : codes en double")
        inconnus = sorted(set(valeur) - DEPARTEMENTS_IDF)
        if inconnus:
            raise ValueError(f"departements : codes hors Île-de-France {inconnus}")
        return valeur

    @model_validator(mode="after")
    def _decoupage_dans_periode(self) -> Config:
        if not self.periode.debut <= self.decoupage.fin_entrainement < self.periode.fin:
            raise ValueError("decoupage : fin_entrainement hors de la période d'étude")
        return self


def _formater_erreurs(erreur: ValidationError) -> str:
    lignes = []
    for detail in erreur.errors():
        champ = ".".join(str(p) for p in detail["loc"]) or "(racine)"
        lignes.append(f"  - {champ} : {detail['msg']}")
    return "\n".join(lignes)


def load_config(chemin: str | Path | None = None) -> dict[str, Any]:
    """Lit le fichier YAML, valide son schéma et renvoie un dictionnaire.

    Lève ConfigError si le fichier est absent, n'est pas un YAML valide
    ou ne respecte pas le schéma.
    """
    chemin = Path(chemin) if chemin is not None else CHEMIN_DEFAUT
    if not chemin.is_file():
        raise ConfigError(f"Fichier de configuration introuvable : {chemin}")
    try:
        brut = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"YAML illisible dans {chemin} : {exc}") from exc
    if not isinstance(brut, dict):
        raise ConfigError(f"{chemin} doit contenir un dictionnaire de sections")
    try:
        config = Config.model_validate(brut)
    except ValidationError as exc:
        raise ConfigError(f"Configuration invalide ({chemin}) :\n{_formater_erreurs(exc)}") from exc
    return config.model_dump(mode="json")
