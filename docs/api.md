# API de inferencia

Servicio FastAPI. Documentación interactiva en `/docs` (Swagger) y `/redoc`.

Arranque local:

```bash
uvicorn football_intelligence.api:app --host 0.0.0.0 --port 8000
# o
python -m football_intelligence.cli serve
```

## Endpoints

| Método | Ruta | Entrada | Salida | Códigos |
|---|---|---|---|---|
| GET | `/health` | — | `{status, model_loaded, model_version, model_alias}` | 200, 503 |
| GET | `/model` | — | versión, métricas, features, firma, uso previsto y límites | 200, 503 |
| POST | `/predict` | `PlayerFeatures` (JSON) | `PredictionResponse` | 200, 422, 503 |
| POST | `/predict/batch` | `{records: PlayerFeatures[]}` (1–500) | `{predictions, count, model_version}` | 200, 422, 503 |
| GET | `/metrics` | — | texto Prometheus (requests, predicciones, error rate, p95) | 200 |
| GET | `/version` | — | versión de la app y del modelo | 200 |

## Contrato de entrada

`POST /predict`:

```json
{
  "name": "Júnior Brumado",
  "position": "Attack",
  "sub_position": "Centre-Forward",
  "competition_id": "DK1",
  "age": 27.13,
  "matches_played": 30,
  "minutes_played": 1992,
  "goals": 16,
  "assists": 2,
  "yellow_cards": 3,
  "red_cards": 0,
  "market_value_in_eur": 800000
}
```

`name` y `market_value_in_eur` son opcionales. Sin valor actual no se calcula
`undervaluation_score` ni `signal_strength`. `position` solo admite `Attack` o
`Midfield`. `extra="forbid"`: un campo desconocido devuelve 422.

## Contrato de salida

```json
{
  "model_version": "v2",
  "model_alias": "champion",
  "predicted_value_eur": 4687000.0,
  "undervaluation_score": 1.7679,
  "signal_strength": "alta",
  "model_name": "HGB(leaves=16,iter=800)",
  "latency_ms": 61.3
}
```

`undervaluation_score = log(predicho / actual)`. La señal se compara con el
`rmse_log` del modelo: `alta` si supera 1 RMSE, `media` entre 0,5 y 1 RMSE,
`baja` por debajo.

## Errores

| Código | Cuándo | Cuerpo |
|---|---|---|
| 422 | Edad fuera de 15–45, minutos imposibles, campo extra, `position` inválida, lote vacío | `{"detail": [...]}` de Pydantic |
| 503 | Registro de modelos vacío o no cargable | `{"detail": "Model unavailable"}` |
| 500 | Error inesperado | `{"detail": "Internal inference error"}` sin traza |

## Ejemplo con curl

```bash
curl -s http://localhost:8000/health
curl -s -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"position":"Attack","sub_position":"Centre-Forward","competition_id":"ES1","age":24,"matches_played":30,"minutes_played":2000,"goals":10,"assists":5,"yellow_cards":2,"red_cards":0,"market_value_in_eur":1000000}'
curl -s http://localhost:8000/metrics
```

## Presupuesto de latencia

`LATENCY_BUDGET_MS` (por defecto 1500 ms) se comprueba en `tests/test_api.py`.
El modelo se carga en el `lifespan` de la app, no en la primera petición. Si una
petición supera el presupuesto se emite el evento `latency_budget_exceeded` y
`/metrics` expone `fi_alert_latency`.
