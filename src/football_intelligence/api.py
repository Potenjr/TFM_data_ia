"""FastAPI inference service.

Endpoints
---------
GET  /health        liveness/readiness with model version
GET  /model         model card metadata and signature
POST /predict       one typed player-season
POST /predict/batch up to 500 player-seasons
GET  /metrics       Prometheus-style operational metrics derived from requests

Run with ``uvicorn football_intelligence.api:app --host 0.0.0.0 --port 8000``.
"""
from __future__ import annotations

import time
import uuid
from collections import Counter
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse

from . import __version__
from .config import ALERT_ERROR_RATE, DEFAULT_MODEL_ALIAS, LATENCY_BUDGET_MS
from .logging_utils import REQUEST_ID, configure_logging, get_logger, log_event
from .model import load_bundle, predict_one, predict_players
from .schemas import (
    BatchPredictionRequest,
    BatchPredictionResponse,
    HealthResponse,
    ModelInfoResponse,
    PlayerFeatures,
    PredictionResponse,
)

configure_logging()
logger = get_logger("football_intelligence.api")

STATE = {
    "model_loaded": False,
    "model_version": None,
    "model_alias": DEFAULT_MODEL_ALIAS,
    "model_name": None,
    "requests_total": Counter(),
    "predictions_total": 0,
    "errors_total": 0,
    "latencies_ms": [],
}


def _load_model() -> None:
    try:
        _, metadata, _ = load_bundle(DEFAULT_MODEL_ALIAS)
        STATE.update(
            model_loaded=True,
            model_version=f"v{metadata.get('version')}",
            model_alias=DEFAULT_MODEL_ALIAS,
            model_name=metadata.get("model"),
        )
        log_event(logger, "model_loaded", model_version=STATE["model_version"], alias=DEFAULT_MODEL_ALIAS)
    except Exception as exc:  # pragma: no cover - exercised when the registry is empty
        STATE["model_loaded"] = False
        log_event(logger, "model_load_failed", level=40, error=str(exc))


@asynccontextmanager
async def lifespan(app: FastAPI):
    _load_model()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Football Intelligence API",
        version=__version__,
        description=(
            "Screening API for undervalued football players. The model estimates a market value "
            "consistent with performance, age, position and league. It is a screening signal, "
            "not a transfer valuation."
        ),
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def request_logging(request: Request, call_next):
        request_id = request.headers.get("x-request-id", uuid.uuid4().hex[:16])
        token = REQUEST_ID.set(request_id)
        started = time.perf_counter()
        try:
            response: Response = await call_next(request)
            status = response.status_code
        except Exception:
            status = 500
            STATE["errors_total"] += 1
            raise
        finally:
            elapsed_ms = (time.perf_counter() - started) * 1000
            state_key = f"{request.method} {request.url.path} {status}"
            STATE["requests_total"][state_key] += 1
            STATE["latencies_ms"].append(round(elapsed_ms, 3))
            if len(STATE["latencies_ms"]) > 5000:
                STATE["latencies_ms"] = STATE["latencies_ms"][-5000:]
            if request.url.path not in {"/health", "/metrics"}:
                log_event(
                    logger,
                    "http_request",
                    method=request.method,
                    path=request.url.path,
                    status=status,
                    latency_ms=round(elapsed_ms, 3),
                    request_id=request_id,
                )
            REQUEST_ID.reset(token)
        response.headers["x-request-id"] = request_id
        return response

    @app.exception_handler(Exception)
    async def unhandled_exception(request: Request, exc: Exception):  # pragma: no cover - safety net
        STATE["errors_total"] += 1
        log_event(logger, "unhandled_error", level=40, path=request.url.path, error=str(exc))
        return JSONResponse(status_code=500, content={"detail": "Internal inference error", "error": type(exc).__name__})

    @app.get("/health", response_model=HealthResponse, tags=["ops"])
    def health(response: Response):
        if not STATE["model_loaded"]:
            response.status_code = 503
            return HealthResponse(status="degraded", model_loaded=False)
        return HealthResponse(
            status="ok",
            model_loaded=True,
            model_version=str(STATE["model_version"]),
            model_alias=str(STATE["model_alias"]),
        )

    @app.get("/model", response_model=ModelInfoResponse, tags=["model"])
    def model_info():
        try:
            _, metadata, signature = load_bundle(DEFAULT_MODEL_ALIAS)
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Model unavailable: {exc}") from exc
        return ModelInfoResponse(
            model_version=f"v{metadata.get('version')}",
            model_alias=DEFAULT_MODEL_ALIAS,
            model_name=str(metadata.get("model") or "unknown"),
            trained_at=metadata.get("finished_at"),
            data_version=metadata.get("data_version"),
            metrics={k: float(v) for k, v in metadata.get("metrics", {}).items() if isinstance(v, (int, float))},
            features=signature.get("model_features", []),
            intended_use="Screening only: shortlist players to watch, not a transfer valuation.",
            limitations="Median absolute percentage error around 45%; low-value players are overestimated.",
            signature=signature,
        )

    @app.post("/predict", response_model=PredictionResponse, tags=["inference"])
    def predict(player: PlayerFeatures):
        started = time.perf_counter()
        try:
            result = predict_one(player, alias=DEFAULT_MODEL_ALIAS)
        except Exception as exc:
            STATE["errors_total"] += 1
            log_event(logger, "prediction_failed", level=40, error=str(exc))
            raise HTTPException(status_code=503, detail="Model unavailable") from exc
        elapsed_ms = (time.perf_counter() - started) * 1000
        STATE["predictions_total"] += 1
        log_event(
            logger,
            "prediction",
            model_version=result.model_version,
            predicted_value_eur=result.predicted_value_eur,
            undervaluation_score=result.undervaluation_score,
            signal_strength=result.signal_strength,
            latency_ms=round(elapsed_ms, 3),
        )
        if elapsed_ms > LATENCY_BUDGET_MS:
            log_event(logger, "latency_budget_exceeded", level=30, latency_ms=elapsed_ms, budget_ms=LATENCY_BUDGET_MS)
        return result

    @app.post("/predict/batch", response_model=BatchPredictionResponse, tags=["inference"])
    def predict_batch(payload: BatchPredictionRequest):
        try:
            results = predict_players(payload.records, alias=DEFAULT_MODEL_ALIAS)
        except Exception as exc:
            STATE["errors_total"] += 1
            log_event(logger, "batch_prediction_failed", level=40, error=str(exc))
            raise HTTPException(status_code=503, detail="Model unavailable") from exc
        STATE["predictions_total"] += len(results)
        log_event(logger, "batch_prediction", count=len(results), model_version=results[0].model_version)
        return BatchPredictionResponse(
            predictions=results,
            count=len(results),
            model_version=results[0].model_version,
        )

    @app.get("/metrics", response_class=PlainTextResponse, tags=["ops"])
    def prometheus_metrics():
        totals = STATE["requests_total"]
        latencies = sorted(STATE["latencies_ms"])
        p95 = latencies[int(0.95 * (len(latencies) - 1))] if latencies else 0.0
        error_rate = STATE["errors_total"] / max(1, sum(totals.values()))
        lines = [
            "# HELP fi_requests_total HTTP requests by method, path and status.",
            "# TYPE fi_requests_total counter",
            *[f'fi_requests_total{{route="{key}"}} {value}' for key, value in sorted(totals.items())],
            "# HELP fi_predictions_total Predictions served.",
            "# TYPE fi_predictions_total counter",
            f"fi_predictions_total {STATE['predictions_total']}",
            "# HELP fi_errors_total Unhandled errors.",
            "# TYPE fi_errors_total counter",
            f"fi_errors_total {STATE['errors_total']}",
            "# HELP fi_error_rate Error rate over all HTTP requests.",
            "# TYPE fi_error_rate gauge",
            f"fi_error_rate {error_rate:.4f}",
            "# HELP fi_latency_p95_ms 95th percentile HTTP latency in milliseconds.",
            "# TYPE fi_latency_p95_ms gauge",
            f"fi_latency_p95_ms {p95:.3f}",
            "# HELP fi_latency_budget_ms Configured latency budget.",
            "# TYPE fi_latency_budget_ms gauge",
            f"fi_latency_budget_ms {LATENCY_BUDGET_MS}",
        ]
        if error_rate > ALERT_ERROR_RATE:
            lines.append("fi_alert_error_rate 1")
        else:
            lines.append("fi_alert_error_rate 0")
        if p95 > LATENCY_BUDGET_MS:
            lines.append("fi_alert_latency 1")
        else:
            lines.append("fi_alert_latency 0")
        return "\n".join(lines) + "\n"

    @app.get("/version", tags=["ops"])
    def version():
        return {"version": __version__, "model_version": STATE["model_version"]}

    @app.get("/", include_in_schema=False)
    def root():
        return {
            "name": "Football Intelligence API",
            "version": __version__,
            "docs": "/docs",
            "health": "/health",
        }

    return app


app = create_app()


def serve(argv: list[str] | None = None) -> None:
    """Console entry point for ``fi-serve`` with a real ``--help``."""
    import argparse

    import uvicorn

    from .config import API_HOST, API_PORT

    parser = argparse.ArgumentParser(prog="fi-serve", description="Serve the Football Intelligence inference API")
    parser.add_argument("--host", default=API_HOST, help=f"Bind address (default: {API_HOST})")
    parser.add_argument("--port", type=int, default=API_PORT, help=f"Port (default: {API_PORT})")
    parser.add_argument("--reload", action="store_true", help="Reload on source changes (development only)")
    args = parser.parse_args(argv)

    uvicorn.run("football_intelligence.api:app", host=args.host, port=args.port, reload=args.reload)
