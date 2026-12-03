# Despliegue y operación

## 1. Docker Compose (local / servidor pequeño)

```bash
docker compose up --build -d
docker compose ps
curl http://localhost:8000/health
curl http://localhost:8501/_stcore/health   # dashboard de producto
curl http://localhost:8502/_stcore/health   # dashboard de monitorización
docker compose logs --tail=50 api
docker compose down
```

Servicios:

| Servicio | Imagen | Puerto | Health check |
|---|---|---:|---|
| `api` | misma imagen, `uvicorn` | 8000 | `HEALTHCHECK` → `/health` |
| `dashboard` | misma imagen, `streamlit` | 8501 | `HEALTHCHECK` → `/_stcore/health` |
| `monitoring` | misma imagen, `streamlit` | 8502 | `HEALTHCHECK` → `/_stcore/health` |

El compose espera a que la API esté sana antes de arrancar los dashboards
(`depends_on: condition: service_healthy`). `monitoring` monta `reports/` y
`experiments/` en solo lectura para mostrar métricas, drift y versiones del
registro.

## 2. Kubernetes

Manifiestos en `deploy/k8s/`:

| Fichero | Contenido |
|---|---|
| `namespace.yaml` | namespace `football-intelligence` |
| `configmap.yaml` | variables (`FI_MODEL_ALIAS`, thresholds, rutas) |
| `api-deployment.yaml` | Deployment con 2 réplicas, readiness/liveness probes, recursos y securityContext |
| `api-service.yaml` | Service `ClusterIP` en el puerto 80 → 8000 |
| `cronjob-drift.yaml` | CronJob diario (03:00) que ejecuta `scripts/check_drift.py` |
| `cronjob-retrain.yaml` | CronJob semanal (lunes 04:00) que ejecuta `scripts/retrain_and_promote.py` |
| `kustomization.yaml` | agrupa todo para `kubectl apply -k` |

Aplicar y verificar:

```bash
kubectl apply -k deploy/k8s
kubectl -n football-intelligence rollout status deploy/football-intelligence-api
kubectl -n football-intelligence get pods,svc,cronjob
kubectl -n football-intelligence port-forward svc/football-intelligence-api 8000:80
curl http://localhost:8000/health
curl http://localhost:8000/model
kubectl -n football-intelligence logs deploy/football-intelligence-api --tail=50
```

El `Deployment` define `readinessProbe` y `livenessProbe` contra `/health`, y el
`Service` expone el puerto 80. El `CronJob` de drift ejecuta
`python scripts/check_drift.py`; el de reentrenamiento ejecuta
`python scripts/retrain_and_promote.py --metric mdape_eur --min-improvement 0.01`.

## 3. Imagen

```bash
docker build -t football-intelligence:1.0.0 .
docker run --rm -p 8000:8000 football-intelligence:1.0.0
```

El `Dockerfile` instala el wheel desde `pyproject.toml`, copia solo los
artefactos necesarios (código, registro, ranking, app) y corre como usuario no
root (`app`). `HEALTHCHECK` usa `/health`.

## 4. Evidencia de operación

La ejecución real de Compose, el health check y los logs están registrados en
[`docs/operation_evidence.md`](operation_evidence.md). El despliegue K8s está
descrito y listo para aplicar; en este entorno no hay clúster disponible, por lo
que la verificación real se hizo con Compose (mismo contenedor y mismos probes).

## 5. Rollback

```bash
# Volver al baseline en el registro
python -c "from football_intelligence import registry; registry.assign_alias('champion', 1)"
docker compose restart api
# o en K8s
kubectl -n football-intelligence rollout restart deploy/football-intelligence-api
```

Las versiones son inmutables, así que el rollback solo cambia el alias; no hay
que reconstruir ni reentrenar.
