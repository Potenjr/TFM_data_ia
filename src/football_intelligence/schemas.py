"""Typed request/response contracts for the inference API and the batch CLI.

The same Pydantic models are used to build ``models/registry/<v>/signature.json``,
so the model card, the API docs and the contract tests share one source of truth.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Position = Literal["Attack", "Midfield"]
Signal = Literal["alta", "media", "baja"]

# Raw columns accepted at inference time. Derived columns (age_sq, *_per_90)
# are computed by ``features_from`` so callers do not need to know the model
# internals.
RAW_INPUT_FIELDS = [
    "position",
    "sub_position",
    "competition_id",
    "age",
    "matches_played",
    "minutes_played",
    "goals",
    "assists",
    "yellow_cards",
    "red_cards",
]
DERIVED_FIELDS = ["age_sq", "goals_per_90", "assists_per_90", "yellow_per_90"]
MODEL_FEATURES = [
    "age",
    "age_sq",
    "minutes_played",
    "matches_played",
    "goals",
    "assists",
    "goals_per_90",
    "assists_per_90",
    "yellow_per_90",
    "red_cards",
    "position",
    "sub_position",
    "league_group",
]


class PlayerFeatures(BaseModel):
    """One player-season. All fields are known at the end of the season."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, max_length=120, description="Display name, optional")
    position: Position = Field(description="Attack or Midfield (model scope)")
    sub_position: str = Field(min_length=1, max_length=60)
    competition_id: str = Field(min_length=2, max_length=10, description="Domestic league code, e.g. ES1")
    age: float = Field(ge=15, le=45, description="Age at 30 June of the season")
    matches_played: int = Field(ge=0, le=80)
    minutes_played: int = Field(ge=0, le=5000)
    goals: int = Field(ge=0, le=100)
    assists: int = Field(ge=0, le=100)
    yellow_cards: int = Field(ge=0, le=50)
    red_cards: int = Field(ge=0, le=10)
    market_value_in_eur: float | None = Field(
        default=None, gt=0, le=1_000_000_000, description="Current market value, optional"
    )

    @model_validator(mode="after")
    def minutes_are_possible(self) -> PlayerFeatures:
        if self.matches_played and self.minutes_played > self.matches_played * 120:
            raise ValueError("minutes_played cannot exceed 120 minutes per match")
        return self


class PredictionResponse(BaseModel):
    """Model output plus the product signal."""

    model_version: str
    model_alias: str
    predicted_value_eur: float = Field(ge=0)
    undervaluation_score: float | None = None
    signal_strength: Signal | None = None
    model_name: str | None = None
    latency_ms: float | None = None


class BatchPredictionRequest(BaseModel):
    records: list[PlayerFeatures] = Field(min_length=1, max_length=500)


class BatchPredictionResponse(BaseModel):
    predictions: list[PredictionResponse]
    count: int
    model_version: str


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    model_loaded: bool
    model_version: str | None = None
    model_alias: str | None = None


class ModelInfoResponse(BaseModel):
    model_version: str
    model_alias: str
    model_name: str
    trained_at: str | None = None
    data_version: str | None = None
    metrics: dict[str, float] = Field(default_factory=dict)
    features: list[str]
    intended_use: str | None = None
    limitations: str | None = None
    signature: dict


def features_from(player: PlayerFeatures) -> dict[str, float | str]:
    """Expand raw input into the exact feature vector used by the sklearn model."""
    n90 = player.minutes_played / 90 if player.minutes_played else 0.0
    return {
        "age": float(player.age),
        "age_sq": float(player.age) ** 2,
        "minutes_played": int(player.minutes_played),
        "matches_played": int(player.matches_played),
        "goals": int(player.goals),
        "assists": int(player.assists),
        "goals_per_90": round(player.goals / n90, 4) if n90 else 0.0,
        "assists_per_90": round(player.assists / n90, 4) if n90 else 0.0,
        "yellow_per_90": round(player.yellow_cards / n90, 4) if n90 else 0.0,
        "red_cards": int(player.red_cards),
        "position": player.position,
        "sub_position": player.sub_position,
        "league_group": player.competition_id,
    }


def signature_document() -> dict:
    """JSON-schema-like description of the inference contract, stored with the model."""
    return {
        "input": {
            "type": "object",
            "required": RAW_INPUT_FIELDS,
            "additionalProperties": False,
            "properties": {
                "name": {"type": ["string", "null"], "maxLength": 120},
                "position": {"type": "string", "enum": ["Attack", "Midfield"]},
                "sub_position": {"type": "string", "maxLength": 60},
                "competition_id": {"type": "string", "maxLength": 10},
                "age": {"type": "number", "minimum": 15, "maximum": 45},
                "matches_played": {"type": "integer", "minimum": 0, "maximum": 80},
                "minutes_played": {"type": "integer", "minimum": 0, "maximum": 5000},
                "goals": {"type": "integer", "minimum": 0, "maximum": 100},
                "assists": {"type": "integer", "minimum": 0, "maximum": 100},
                "yellow_cards": {"type": "integer", "minimum": 0, "maximum": 50},
                "red_cards": {"type": "integer", "minimum": 0, "maximum": 10},
                "market_value_in_eur": {"type": ["number", "null"], "exclusiveMinimum": 0},
            },
        },
        "output": {
            "type": "object",
            "required": ["model_version", "model_alias", "predicted_value_eur"],
            "properties": {
                "model_version": {"type": "string"},
                "model_alias": {"type": "string"},
                "predicted_value_eur": {"type": "number", "minimum": 0},
                "undervaluation_score": {"type": ["number", "null"]},
                "signal_strength": {"type": ["string", "null"], "enum": ["alta", "media", "baja", None]},
            },
        },
        "model_features": MODEL_FEATURES,
        "derived_features": DERIVED_FIELDS,
    }
