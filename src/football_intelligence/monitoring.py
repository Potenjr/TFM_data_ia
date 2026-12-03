"""Observability: log-derived metrics, drift detection and threshold alerts.

All functions are pure and testable. ``scripts/log_metrics.py`` and
``scripts/check_drift.py`` are thin CLI wrappers around them.
"""
from __future__ import annotations

import math
from collections.abc import Iterable
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from .config import ALERT_ERROR_RATE, ALERT_LATENCY_P95_MS, DRIFT_KS_ALPHA, DRIFT_PSI_THRESHOLD


def _histogram(values: np.ndarray, edges: np.ndarray) -> np.ndarray:
    counts, _ = np.histogram(values, bins=edges)
    total = counts.sum()
    return counts / total if total else np.zeros_like(counts, dtype=float)


def population_stability_index(expected: Iterable[float], actual: Iterable[float], bins: int = 10) -> float:
    """PSI between a reference sample and a current sample (0 = stable)."""
    expected_array = np.asarray(list(expected), dtype=float)
    actual_array = np.asarray(list(actual), dtype=float)
    if expected_array.size == 0 or actual_array.size == 0:
        return 0.0
    quantiles = np.quantile(expected_array, np.linspace(0, 1, bins + 1))
    edges = np.unique(quantiles)
    if edges.size < 2:
        return 0.0
    expected_pct = _histogram(expected_array, edges)
    actual_pct = _histogram(actual_array, edges)
    expected_pct = np.clip(expected_pct, 1e-6, None)
    actual_pct = np.clip(actual_pct, 1e-6, None)
    return float(np.sum((actual_pct - expected_pct) * np.log(actual_pct / expected_pct)))


def ks_test(expected: Iterable[float], actual: Iterable[float]) -> dict[str, float]:
    expected_array = np.asarray(list(expected), dtype=float)
    actual_array = np.asarray(list(actual), dtype=float)
    if expected_array.size < 2 or actual_array.size < 2:
        return {"statistic": 0.0, "p_value": 1.0}
    result = ks_2samp(expected_array, actual_array)
    return {"statistic": float(result.statistic), "p_value": float(result.pvalue)}


def drift_report(
    baseline: pd.DataFrame,
    current: pd.DataFrame,
    features: Iterable[str],
    *,
    psi_threshold: float = DRIFT_PSI_THRESHOLD,
    ks_alpha: float = DRIFT_KS_ALPHA,
) -> dict[str, Any]:
    """Per-feature PSI + KS drift report with an overall alert flag."""
    details: dict[str, dict[str, Any]] = {}
    alerts: list[str] = []
    for feature in features:
        if feature not in baseline or feature not in current:
            continue
        expected = pd.to_numeric(baseline[feature], errors="coerce").dropna()
        actual = pd.to_numeric(current[feature], errors="coerce").dropna()
        if expected.empty or actual.empty:
            continue
        psi = population_stability_index(expected, actual)
        ks = ks_test(expected, actual)
        drift = psi >= psi_threshold or ks["p_value"] < ks_alpha
        details[feature] = {
            "psi": round(psi, 4),
            "ks_statistic": round(ks["statistic"], 4),
            "ks_p_value": round(ks["p_value"], 6),
            "drift": bool(drift),
        }
        if drift:
            alerts.append(f"{feature}: PSI={psi:.3f}, KS p={ks['p_value']:.4g}")
    return {
        "n_baseline": int(len(baseline)),
        "n_current": int(len(current)),
        "psi_threshold": psi_threshold,
        "ks_alpha": ks_alpha,
        "drift_detected": bool(alerts),
        "alerts": alerts,
        "features": details,
    }


def log_metrics(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Derive volume, latency and prediction-distribution metrics from JSON logs."""
    records = list(records)
    predictions = [r for r in records if r.get("event") in {"prediction", "batch_prediction"}]
    requests = [r for r in records if r.get("event") == "http_request"]
    latencies = sorted(float(r["latency_ms"]) for r in records if isinstance(r.get("latency_ms"), (int, float)))
    values = sorted(
        float(r["predicted_value_eur"])
        for r in predictions
        if isinstance(r.get("predicted_value_eur"), (int, float))
    )
    errors = sum(1 for r in requests if int(r.get("status", 200)) >= 500) + sum(
        1 for r in records if r.get("level") in {"ERROR", "CRITICAL"}
    )

    def percentile(series: list[float], quantile: float) -> float:
        if not series:
            return 0.0
        index = min(len(series) - 1, max(0, int(round(quantile * (len(series) - 1)))))
        return round(series[index], 3)

    by_event: dict[str, int] = {}
    for record in records:
        event = str(record.get("event", "unknown"))
        by_event[event] = by_event.get(event, 0) + 1
    by_status: dict[str, int] = {}
    for record in requests:
        key = str(record.get("status", "unknown"))
        by_status[key] = by_status.get(key, 0) + 1

    error_rate = errors / max(1, len(requests))
    p95 = percentile(latencies, 0.95)
    alerts = []
    if error_rate > ALERT_ERROR_RATE:
        alerts.append(f"error_rate {error_rate:.3f} > {ALERT_ERROR_RATE}")
    if p95 > ALERT_LATENCY_P95_MS:
        alerts.append(f"latency_p95 {p95:.1f}ms > {ALERT_LATENCY_P95_MS}ms")

    return {
        "n_records": len(records),
        "n_predictions": len(predictions),
        "n_requests": len(requests),
        "errors": errors,
        "error_rate": round(error_rate, 4),
        "latency_p50_ms": percentile(latencies, 0.50),
        "latency_p95_ms": p95,
        "latency_max_ms": round(max(latencies), 3) if latencies else 0.0,
        "predicted_value_eur": {
            "count": len(values),
            "min": min(values) if values else 0.0,
            "p50": percentile(values, 0.50),
            "p95": percentile(values, 0.95),
            "max": max(values) if values else 0.0,
        },
        "by_event": by_event,
        "by_status": by_status,
        "alerts": alerts,
        "alerting": bool(alerts),
    }


def evaluate_threshold(value: float, threshold: float, *, higher_is_worse: bool = True) -> bool:
    """Small testable threshold evaluator used by alert rules and tests."""
    if math.isnan(value):
        return False
    return value > threshold if higher_is_worse else value < threshold


def check_alerts(metrics: dict[str, Any]) -> list[dict[str, Any]]:
    """Return triggered alerts as structured objects (also used by the cron job)."""
    alerts: list[dict[str, Any]] = []
    if evaluate_threshold(float(metrics.get("error_rate", 0)), ALERT_ERROR_RATE):
        alerts.append({
            "name": "HighErrorRate",
            "severity": "critical",
            "value": metrics["error_rate"],
            "threshold": ALERT_ERROR_RATE,
            "summary": "HTTP error rate above threshold",
        })
    if evaluate_threshold(float(metrics.get("latency_p95_ms", 0)), ALERT_LATENCY_P95_MS):
        alerts.append({
            "name": "HighLatencyP95",
            "severity": "warning",
            "value": metrics["latency_p95_ms"],
            "threshold": ALERT_LATENCY_P95_MS,
            "summary": "p95 latency above budget",
        })
    return alerts
