"""API integration, contract and latency tests."""
from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from football_intelligence.api import app
from football_intelligence.config import LATENCY_BUDGET_MS


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_model_endpoints(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["model_loaded"] is True

    model = client.get("/model")
    assert model.status_code == 200
    body = model.json()
    assert body["model_version"].startswith("v")
    assert body["features"]
    assert "input" in body["signature"]


def test_predict_returns_typed_response(client, sample_payload):
    response = client.post("/predict", json=sample_payload)
    assert response.status_code == 200
    body = response.json()
    assert body["predicted_value_eur"] > 0
    assert body["signal_strength"] in {"alta", "media", "baja"}
    assert body["undervaluation_score"] is not None


def test_predict_works_without_market_value(client, sample_payload):
    payload = {k: v for k, v in sample_payload.items() if k != "market_value_in_eur"}
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    assert response.json()["undervaluation_score"] is None
    assert response.json()["signal_strength"] is None


def test_contract_rejects_invalid_payload(client, sample_payload):
    invalid = {**sample_payload, "age": 99}
    response = client.post("/predict", json=invalid)
    assert response.status_code == 422
    assert "detail" in response.json()

    missing = {k: v for k, v in sample_payload.items() if k != "position"}
    assert client.post("/predict", json=missing).status_code == 422


def test_batch_endpoint(client, sample_payload):
    response = client.post("/predict/batch", json={"records": [sample_payload, sample_payload]})
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert len(body["predictions"]) == 2


def test_empty_batch_is_rejected(client):
    assert client.post("/predict/batch", json={"records": []}).status_code == 422


def test_latency_is_bounded(client, sample_payload):
    client.post("/predict", json=sample_payload)  # warm-up (model load + JIT-free sklearn)
    latencies = []
    for _ in range(5):
        started = time.perf_counter()
        response = client.post("/predict", json=sample_payload)
        latencies.append((time.perf_counter() - started) * 1000)
        assert response.status_code == 200
    assert max(latencies) < LATENCY_BUDGET_MS


def test_metrics_endpoint_exposes_log_derived_metrics(client, sample_payload):
    client.post("/predict", json=sample_payload)
    response = client.get("/metrics")
    assert response.status_code == 200
    text = response.text
    assert "fi_predictions_total" in text
    assert "fi_latency_p95_ms" in text
    assert "fi_error_rate" in text


def test_version_and_root(client):
    assert client.get("/version").json()["version"]
    assert client.get("/").json()["docs"] == "/docs"
