"""Product consumption layer: filter the undervaluation ranking.

Used by the Streamlit app, the batch CLI and the tests. It does not train or
score; it reads the ranking produced by the registered model.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import RANKING_PATH

RANKING = RANKING_PATH


def recommend(
    position: str,
    max_budget_eur: float,
    top_n: int = 10,
    min_minutes: int = 900,
    max_age: float | None = None,
    leagues: list[str] | None = None,
    ranking: pd.DataFrame | None = None,
) -> pd.DataFrame:
    data = pd.read_csv(RANKING) if ranking is None else ranking
    mask = (
        (data["position"] == position)
        & (data["market_value_in_eur"] <= max_budget_eur)
        & (data["minutes_played"] >= min_minutes)
    )
    if max_age is not None:
        mask &= data["age"] <= max_age
    if leagues:
        mask &= data["competition_id"].isin(leagues)
    out = data[mask].sort_values("undervaluation_score", ascending=False).head(top_n)
    return out[
        [
            "name", "sub_position", "competition_id", "age", "minutes_played", "goals", "assists",
            "market_value_in_eur", "predicted_value_eur", "undervaluation_score", "signal_strength",
        ]
    ]


def recommend_from_csv(path: str | Path, **kwargs) -> pd.DataFrame:
    return recommend(ranking=pd.read_csv(path), **kwargs)
