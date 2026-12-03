# Arquitectura y artefactos

## Servicios

```
                    ┌──────────────────────────────────────────────┐
                    │  Offline pipeline (batch, reproducible)      │
Transfermarkt CSV ─►│ scripts/build_dataset.py                     │
                    │   Bronze → Silver → Gold + 12 checks         │
                    └───────────────┬──────────────────────────────┘
                                    │ data/gold + data/versions/manifest.json
                                    ▼
                    ┌──────────────────────────────────────────────┐
                    │ scripts/train.py                             │
                    │   GroupKFold → test 2024/25 → backtest      │
                    │   experiments/runs/<run_id>/                 │
                    └───────────────┬──────────────────────────────┘
                                    │ register + promote
                                    ▼
                    ┌──────────────────────────────────────────────┐
                    │ models/registry/ (v1, v2, aliases)           │
                    │ baseline · champion · challenger             │
                    └───────────────┬──────────────────────────────┘
                                    │
              ┌─────────────────────┴──────────────────────┐
              ▼                                            ▼
   ┌────────────────────────┐                  ┌────────────────────────┐
   │ FastAPI (online)       │                  │ Streamlit (batch UX)   │
   │ /predict /predict/batch│                  │ reads results/ranking  │
   │ /health /model /metrics│                  │ + src/recommend.py     │
   └────────────┬───────────┘                  └────────────────────────┘
                │ JSON logs + Prometheus metrics
                ▼
   logs/inference.jsonl → reports/log_metrics.json → alerts
   data/gold baseline   → reports/drift_report.json → retraining trigger
```

## Dónde corre cada cosa

| Entorno | Servicios | Cómo se levanta |
|---|---|---|
| Local (desarrollo) | Python venv, Streamlit, FastAPI opcional | `pip install -e ".[dev]"` + comandos del README |
| Docker Compose | `api` (8000), `dashboard` (8501) y `monitoring` (8502) | `docker compose up --build` |
| Kubernetes | `Deployment` API + `Service` + `CronJob` de drift/reentrenamiento + `ConfigMap` | `kubectl apply -k deploy/k8s` |
| CI | GitHub Actions (lint, tests+cobertura, seguridad, secretos, smoke train) | `.github/workflows/ci.yml` |

El modelo **no** se entrena al arrancar el contenedor: la imagen incluye el
registro ya versionado (`models/registry/`). El entrenamiento es un job separado
y reproducible.

## Artefactos y metadatos

| Ruta | Qué contiene | Se versiona |
|---|---|---|
| `data/gold/gold_player_seasons.csv` | Dataset Gold (13.946 filas) | Sí |
| `data/versions/manifest.json` | Versión, SHA-256, filas y bytes | Sí |
| `experiments/runs/<run_id>/model.joblib` | Modelo entrenado (pipeline sklearn) | Sí (≈0,4 MB) |
| `experiments/runs/<run_id>/metrics.json` | Métricas comparables de la ejecución | Sí |
| `experiments/runs/<run_id>/params.json` | Semilla, temporadas, hiperparámetros, versión de datos | Sí |
| `experiments/runs/<run_id>/signature.json` | Esquema de entrada/salida | Sí |
| `experiments/runs/<run_id>/data_version.json` | Snapshot y hash usados en el entrenamiento | Sí |
| `experiments/runs/<run_id>/baseline_stats.json` | Distribuciones para drift | Sí |
| `experiments/runs/<run_id>/artifacts/` | Comparación, errores, backtest, gráfico, ranking | Sí |
| `experiments/index.csv` | Bitácora append-only de todas las ejecuciones | Sí |
| `models/registry/registry.json` | Versiones, aliases e historial de promoción | Sí |
| `models/registry/v*/` | Modelo + metadatos + firma + métricas inmutables | Sí |
| `results/ranking_infravalorados_2025_26.csv` | Salida batch que consume el frontal | Sí |
| `results/model_comparison.csv` | Comparación de modelos | Sí |
| `logs/inference.jsonl` | Logs estructurados de inferencia | No (runtime) |
| `reports/*.json` | Métricas de logs, drift y promoción | Sí (evidencia) |

## Flujo de una predicción online

1. El cliente envía `POST /predict` con el contrato tipado de `schemas.py`.
2. Pydantic rechaza campos extra, edades fuera de rango o minutos imposibles
   (`422`) antes de tocar el modelo.
3. `model.py` carga el alias `champion` desde `models/registry/` y deriva
   `age_sq`, `goals_per_90`, `assists_per_90`, `yellow_per_90`.
4. El pipeline sklearn devuelve `log(valor)`; se exponen valor estimado, score
   de infravaloración y señal (`alta`/`media`/`baja`).
5. Se emite un log JSON con latencia, versión y predicción; `/metrics` agrega
   volumen, error rate y p95.

## Flujo batch

`results/ranking_infravalorados_2025_26.csv` se genera al final del entrenamiento
y la app Streamlit lo filtra con `src/recommend.py`. El mismo contrato se puede
usar con `scripts/predict.py --input jugadores.csv --output predicciones.csv`.
