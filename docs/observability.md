# Observabilidad

## Logs estructurados

Todas las capas usan `logging_utils.JsonFormatter`: una línea JSON por evento,
legible por máquina y por humanos. Ejemplo real de una predicción:

```json
{"timestamp":"2026-12-03T10:06:03.472570+00:00","level":"INFO","logger":"football_intelligence.api","message":"prediction","request_id":"d0db57f3e5b14985","event":"prediction","model_version":"v2","predicted_value_eur":15327000.0,"undervaluation_score":2.7296,"signal_strength":"alta","latency_ms":61.414}
```

Campos garantizados: `timestamp`, `level`, `logger`, `message`, `event`. Las
peticiones HTTP añaden `request_id`, `method`, `path`, `status`, `latency_ms`.

Destinos:

- stdout (Docker/Kubernetes, recogido por el runtime);
- `logs/inference.jsonl` si `FI_LOG_FILE` está definido (Compose lo activa).

## Métricas derivadas de logs

`scripts/log_metrics.py` lee el JSONL y escribe `reports/log_metrics.json` con:

- volumen por evento y por status HTTP;
- `error_rate`;
- latencia p50/p95/máximo;
- distribución de `predicted_value_eur` (min, p50, p95, max);
- alertas activas.

La API expone además `/metrics` en formato Prometheus:

```
fi_requests_total{route="POST /predict 200"} 12
fi_predictions_total 12
fi_error_rate 0.0000
fi_latency_p95_ms 63.322
fi_alert_latency 0
```

## Alertas con test

`monitoring/alert_rules.yml` contiene reglas Prometheus (`HighErrorRate`,
`HighLatencyP95`, `FeatureDrift`). La lógica Python equivalente está en
`monitoring.py` y tiene test explícito:

- `tests/test_monitoring.py::test_threshold_alert_has_test` comprueba que
  `error_rate > 0.05` y `p95 > 1000 ms` disparan;
- `tests/test_monitoring.py::test_psi_and_ks_detect_shift` comprueba que un
  desplazamiento de edad (25 → 32 años) se detecta y que una feature estable no.

Umbrales configurables por entorno: `FI_ALERT_ERROR_RATE` (0.05),
`FI_ALERT_LATENCY_P95_MS` (1000), `FI_DRIFT_PSI_THRESHOLD` (0.20),
`FI_DRIFT_KS_ALPHA` (0.05).

## Dashboard de monitorización

`app/monitoring_dashboard.py` (puerto 8502 en Compose) muestra en una sola
pantalla: peticiones, predicciones, error rate, p95, alertas estructuradas,
tabla de drift por feature, versiones del registro con sus aliases y las últimas
ejecuciones de entrenamiento. Lee `reports/log_metrics.json`,
`reports/drift_report.json`, `models/registry/registry.json` y
`experiments/index.csv`; no necesita base de datos.

## Drift contra baseline

`scripts/check_drift.py` compara la población actual (por defecto el ranking
2025/26) contra las temporadas de entrenamiento del Gold. Calcula **PSI** y
**KS** por feature (`age`, `minutes_played`, `matches_played`, `goals`,
`assists`) y escribe `reports/drift_report.json`. Sale con código 1 si hay
drift, lo que el CronJob usa como señal de alerta/reentrenamiento.

El baseline estadístico de cada modelo se guarda en
`models/registry/<v>/baseline_stats.json` (medias, desviación, cuantiles,
histograma y distribución de categorías).

## Qué mirar en producción

| Señal | Fuente | Acción |
|---|---|---|
| Error rate > 5 % | `/metrics`, `reports/log_metrics.json` | Revisar logs, rollback si persiste |
| p95 > 1000 ms | `/metrics` | Escalar réplicas o revisar carga |
| Drift PSI ≥ 0.20 o KS p < 0.05 | `reports/drift_report.json` | Abrir ciclo de reentrenamiento |
| Caída de MdAPE del champion | `experiments/index.csv` | Entrenar challenger y promover si mejora |
