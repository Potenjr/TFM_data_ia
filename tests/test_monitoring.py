"""Observability tests: structured logs, log metrics, drift and alerts."""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from football_intelligence.logging_utils import JsonFormatter, log_event, read_jsonl
from football_intelligence.monitoring import (
    check_alerts,
    drift_report,
    evaluate_threshold,
    ks_test,
    log_metrics,
    population_stability_index,
)


def test_structured_logging_is_json_lines(tmp_path):
    log_file = tmp_path / "inference.jsonl"
    handler = logging.FileHandler(log_file, encoding="utf-8")
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("test.structured")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    log_event(logger, "prediction", model_version="v1", predicted_value_eur=1_000_000, latency_ms=12.5)
    handler.flush()
    records = read_jsonl(log_file)
    assert len(records) == 1
    assert records[0]["event"] == "prediction"
    assert records[0]["level"] == "INFO"
    assert records[0]["predicted_value_eur"] == 1_000_000


def test_log_metrics_from_records():
    records = [
        {"event": "http_request", "status": 200, "latency_ms": 10},
        {"event": "http_request", "status": 500, "latency_ms": 30},
        {"event": "prediction", "predicted_value_eur": 1_000_000, "latency_ms": 12},
        {"event": "prediction", "predicted_value_eur": 3_000_000, "latency_ms": 14},
    ]
    metrics = log_metrics(records)
    assert metrics["n_predictions"] == 2
    assert metrics["n_requests"] == 2
    assert metrics["error_rate"] == 0.5
    assert metrics["predicted_value_eur"]["p50"] == 1_000_000
    assert metrics["alerting"] is True


def test_psi_is_zero_for_identical_samples():
    values = np.linspace(1, 100, 500)
    assert population_stability_index(values, values) == 0.0


def test_psi_and_ks_detect_shift():
    rng = np.random.default_rng(42)
    baseline = pd.DataFrame({"age": rng.normal(25, 3, 2000), "minutes_played": rng.normal(2000, 400, 2000)})
    current = pd.DataFrame({"age": rng.normal(32, 5, 2000), "minutes_played": rng.normal(2000, 400, 2000)})
    report = drift_report(baseline, current, ["age", "minutes_played"])
    assert report["drift_detected"] is True
    assert report["features"]["age"]["drift"] is True
    assert report["features"]["minutes_played"]["drift"] is False
    assert ks_test(baseline["age"], current["age"])["p_value"] < 0.05


def test_threshold_alert_has_test():
    assert evaluate_threshold(0.10, 0.05) is True
    assert evaluate_threshold(0.01, 0.05) is False
    alerts = check_alerts({"error_rate": 0.2, "latency_p95_ms": 5000})
    names = {alert["name"] for alert in alerts}
    assert names == {"HighErrorRate", "HighLatencyP95"}
    assert check_alerts({"error_rate": 0.0, "latency_p95_ms": 10}) == []


def test_read_jsonl_skips_bad_lines(tmp_path):
    path = tmp_path / "logs.jsonl"
    path.write_text('{"event":"ok"}\nnot-json\n{"event":"ok2"}\n', encoding="utf-8")
    assert [record["event"] for record in read_jsonl(path)] == ["ok", "ok2"]
