"""Model loading and inference from the registry (never from a notebook)."""
from __future__ import annotations

import time
from functools import lru_cache
from typing import Any

import numpy as np
import pandas as pd

from . import registry
from .config import DEFAULT_MODEL_ALIAS
from .schemas import MODEL_FEATURES, PlayerFeatures, PredictionResponse, features_from


@lru_cache(maxsize=8)
def load_bundle(alias: str | int | None = DEFAULT_MODEL_ALIAS, root: str | None = None) -> tuple[Any, dict, dict]:
    model = registry.load_model(alias, root)
    metadata = registry.load_metadata(alias, root)
    signature_path = registry.version_dir(alias, root) / "signature.json"
    import json

    signature = json.loads(signature_path.read_text(encoding="utf-8")) if signature_path.exists() else {}
    return model, metadata, signature


def clear_cache() -> None:
    load_bundle.cache_clear()


def _signal_strength(score: float, rmse: float) -> str:
    if not rmse or not np.isfinite(rmse):
        return "media"
    ratio = score / rmse
    if ratio > 1.0:
        return "alta"
    if ratio >= 0.5:
        return "media"
    return "baja"


def predict_players(
    players: list[PlayerFeatures],
    *,
    alias: str | int | None = DEFAULT_MODEL_ALIAS,
    root: str | None = None,
) -> list[PredictionResponse]:
    """Predict a batch of typed players, computing derived features consistently."""
    if not players:
        return []
    start = time.perf_counter()
    model, metadata, _ = load_bundle(alias, root)
    rows = [features_from(player) for player in players]
    frame = pd.DataFrame(rows, columns=MODEL_FEATURES)
    predicted_log = np.asarray(model.predict(frame), dtype=float)
    predicted_eur = np.exp(predicted_log)
    rmse = float(metadata.get("metrics", {}).get("rmse_log", 0.76) or 0.76)
    latency_ms = (time.perf_counter() - start) * 1000
    per_item = latency_ms / len(players)

    responses: list[PredictionResponse] = []
    for player, pred_eur, pred_log in zip(players, predicted_eur, predicted_log, strict=True):
        score = None
        signal = None
        if player.market_value_in_eur:
            score = float(pred_log - np.log(player.market_value_in_eur))
            signal = _signal_strength(score, rmse)
        responses.append(
            PredictionResponse(
                model_version=f"v{metadata.get('version')}",
                model_alias=str(alias if alias is not None else DEFAULT_MODEL_ALIAS),
                predicted_value_eur=float(round(pred_eur, -3)),
                undervaluation_score=round(score, 4) if score is not None else None,
                signal_strength=signal,  # type: ignore[arg-type]
                model_name=str(metadata.get("model") or metadata.get("run_id") or "unknown"),
                latency_ms=round(per_item, 3),
            )
        )
    return responses


def predict_one(player: PlayerFeatures, *, alias: str | int | None = DEFAULT_MODEL_ALIAS, root: str | None = None) -> PredictionResponse:
    return predict_players([player], alias=alias, root=root)[0]


def predict_dataframe(frame: pd.DataFrame, *, alias: str | int | None = DEFAULT_MODEL_ALIAS, root: str | None = None) -> pd.DataFrame:
    """Batch inference for CSV files with the same raw columns as the API.

    Extra columns (ids, league, season, target) are ignored; only the contract
    fields are parsed and validated.
    """
    allowed = set(PlayerFeatures.model_fields)
    raw = frame[[column for column in frame.columns if column in allowed]]
    players = [PlayerFeatures(**row) for row in raw.to_dict(orient="records")]
    responses = predict_players(players, alias=alias, root=root)
    out = frame.copy()
    out["model_version"] = [item.model_version for item in responses]
    out["predicted_value_eur"] = [item.predicted_value_eur for item in responses]
    out["undervaluation_score"] = [item.undervaluation_score for item in responses]
    out["signal_strength"] = [item.signal_strength for item in responses]
    return out
