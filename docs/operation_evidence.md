# Evidencia de operación

Registro de la verificación real ejecutada el **2026-12-03** en Windows con
Docker Desktop (motor 29.9.3). Los ficheros crudos están en
[`reports/operation/`](../reports/operation/).

## 1. Imagen

```text
$ docker build -t football-intelligence:1.0.0 .
#22 naming to docker.io/library/football-intelligence:1.0.0 done
#22 DONE 43.4s

$ docker image inspect football-intelligence:1.0.0 --format '{{.Id}}|{{.Size}}|{{.Config.User}}'
sha256:cdf401e538f14e9e57e13b890b0f22260861224be073b84d28263660720e5cfe|1198269638|app

$ docker run --rm football-intelligence:1.0.0 id
uid=999(app) gid=999(app) groups=999(app)
```

- La imagen corre como usuario no root `app` (UID/GID 999), coherente con
  `runAsUser: 999` de los manifiestos de Kubernetes.
- `docker image inspect` confirma que la imagen existe; en PowerShell el comando
  de build puede devolver código 1 porque Docker escribe el progreso por stderr,
  no porque el build falle. El log completo está en
  [`reports/docker_build.log`](../reports/docker_build.log).

## 2. Contenedor individual

```text
$ docker run -d --name fi-test -p 8000:8000 football-intelligence:1.0.0
$ docker inspect --format '{{.State.Health.Status}}' fi-test
healthy

$ curl http://localhost:8000/health
{"status":"ok","model_loaded":true,"model_version":"v2","model_alias":"champion"}

$ curl -X POST http://localhost:8000/predict -H 'Content-Type: application/json' -d '{...}'
{"model_version":"v2","model_alias":"champion","predicted_value_eur":15327000.0,
 "undervaluation_score":2.7296,"signal_strength":"alta",
 "model_name":"HGB(leaves=16,iter=800)","latency_ms":114.767}

$ curl -X POST http://localhost:8000/predict/batch -H 'Content-Type: application/json' -d '{"records":[...]}'
{"predictions":[...],"count":2,"model_version":"v2"}

$ curl http://localhost:8000/metrics
fi_requests_total{route="GET /health 200"} 2
fi_requests_total{route="GET /model 200"} 1
fi_requests_total{route="GET /version 200"} 1
fi_requests_total{route="POST /predict 200"} 1
fi_requests_total{route="POST /predict/batch 200"} 1
fi_predictions_total 3
fi_errors_total 0
fi_error_rate 0.0000
fi_latency_p95_ms 11.237
fi_latency_budget_ms 1500.0
fi_alert_error_rate 0
fi_alert_latency 0
```

Salida completa: [`single_container.json`](../reports/operation/single_container.json)
y [`single_container.log`](../reports/operation/single_container.log).

## 3. Docker Compose (tres servicios)

```text
$ docker compose up -d
 Container fi-api Started
 Container fi-api Healthy
 Container fi-dashboard Started
 Container fi-monitoring Started

$ docker compose ps
NAME            IMAGE                         SERVICE      STATUS                    PORTS
fi-api          football-intelligence:1.0.0   api          Up (healthy)              0.0.0.0:8000->8000/tcp
fi-dashboard    football-intelligence:1.0.0   dashboard    Up (healthy)              0.0.0.0:8501->8501/tcp
fi-monitoring   football-intelligence:1.0.0   monitoring   Up (healthy)              0.0.0.0:8502->8501/tcp

$ curl http://localhost:8000/health
{"status":"ok","model_loaded":true,"model_version":"v2","model_alias":"champion"}
$ curl http://localhost:8501/_stcore/health
ok
$ curl http://localhost:8502/_stcore/health
ok
```

Los tres contenedores quedaron en estado `healthy`. `api` arranca primero y los
dos dashboards esperan a `depends_on: condition: service_healthy`. Evidencia:
[`compose_health.json`](../reports/operation/compose_health.json),
[`compose_ps.txt`](../reports/operation/compose_ps.txt),
[`compose_up.log`](../reports/operation/compose_up.log).

## 4. Observabilidad dentro del contenedor

Predicción real registrada en `logs/inference.jsonl` (volumen de Compose):

```json
{"timestamp": "2026-12-03T10:33:40.622337+00:00", "level": "INFO", "logger": "football_intelligence.api", "message": "prediction", "request_id": "b4944647d99d462f", "event": "prediction", "model_version": "v2", "predicted_value_eur": 15327000.0, "undervaluation_score": 2.7296, "signal_strength": "alta", "latency_ms": 101.436}
```

Métricas derivadas de logs (`docker compose exec api python scripts/log_metrics.py`):

```json
{
  "n_records": 26,
  "n_predictions": 6,
  "n_requests": 9,
  "error_rate": 0.0,
  "latency_p50_ms": 7.525,
  "latency_p95_ms": 101.436,
  "latency_max_ms": 105.543,
  "alerts": [],
  "alerting": false,
  "source": "/app/logs/inference.jsonl"
}
```

## 5. Drift programado (CronJob)

Mismo comando que ejecuta `deploy/k8s/cronjob-drift.yaml`, lanzado dentro del
contenedor:

```text
$ docker compose exec -T api python scripts/check_drift.py
{
  "n_baseline": 8235,
  "n_current": 2833,
  "psi_threshold": 0.2,
  "ks_alpha": 0.05,
  "drift_detected": true,
  "alerts": ["age: PSI=0.014, KS p=5.437e-05"],
  ...
}
$ echo $?
1
```

El código de salida 1 es intencionado: el test KS detecta cambio en la
distribución de `age` y el job debe marcar la alerta. Log completo:
[`container_check_drift.log`](../reports/operation/container_check_drift.log).

## 6. Reentrenamiento y promoción

El pipeline se ejecutó de extremo a extremo antes de la contenedorización:

| Versión | Alias | Modelo | MdAPE | Estado |
|---|---|---|---:|---|
| v1 | `baseline` | HGB(16 hojas, 400 iteraciones) | 0.4536 | referencia |
| v2 | `champion`, `challenger` | HGB(16 hojas, 800 iteraciones) | 0.4498 | promovida |

Evidencia: [`models/registry/registry.json`](../models/registry/registry.json),
[`reports/promotion_v2_20261203T100550Z.json`](../reports/promotion_v2_20261203T100550Z.json)
y [`experiments/index.csv`](../experiments/index.csv).

## 7. Integración continua en Linux

El workflow `CI` corre en `ubuntu-latest`. Para reproducir ese entorno antes de
publicar se ejecutó el mismo flujo dentro de `python:3.12-slim`, con el
repositorio montado:

```text
$ docker run --rm -v "$PWD:/repo" -w /repo python:3.12-slim \
    sh -c "pip install -q -e '.[dev]' && pytest -q"
41 passed, 2 warnings in 12.27s
Required test coverage of 60% reached. Total coverage: 78.83%
```

La primera ejecución en Linux descubrió dos diferencias reales respecto a
Windows, ambas corregidas:

1. `tests/test_recommend.py` importaba `src.recommend`, que no es un paquete
   instalable en Linux. Ahora importa `football_intelligence.recommend`.
2. Git normalizaba el CSV Gold a LF en Linux mientras el manifiesto se había
   calculado sobre CRLF en Windows. `.gitattributes` fija los CSV como binarios
   byte a byte y el manifiesto usa el SHA-256 del contenido LF
   (`74a10d8c…36d35`), de modo que la verificación es idéntica en ambos
   sistemas.

Logs: [`ci_linux_before_fix.log`](../reports/operation/ci_linux_before_fix.log)
y [`ci_linux_after_fix.log`](../reports/operation/ci_linux_after_fix.log).

La ejecución real del workflow en GitHub Actions para el commit `490db4a`
terminó en verde: [run 47090769781](https://github.com/Potenjr/TFM_data_ia/actions/runs/47090769781).
Los dos jobs completaron todos sus pasos: lint, tests con cobertura, `pip-audit`,
`detect-secrets`, smoke training, build de la imagen y comprobación de
`/health`.

## 8. Alcance y límites

- **Verificado realmente:** build de imagen, contenedor individual, Compose con
  tres servicios sanos, endpoints, métricas Prometheus, logs JSONL y job de
  drift.
- **No aplicado en este entorno:** los manifiestos de `deploy/k8s/` no se
  desplegaron porque no hay clúster disponible. Están validados con
  `docker compose config` para el compose y revisados contra la imagen real
  (UID 999, puerto 8000, comandos de los CronJob).
- **Publicación externa:** PyPI y Docker Hub quedan documentados en
  [`publishing.md`](publishing.md); requieren credenciales que este entorno no
  tiene.
