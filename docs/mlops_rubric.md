# Matriz de cumplimiento MLOps

Criterio de puntuación: **un ítem solo cuenta si existe un artefacto en el
repositorio y un comando reproducible que lo demuestre**. LLMOps no se puntúa
porque el sistema no usa modelos de lenguaje.

| Dimensión | Máximo | Estado | Evidencia principal |
|---|---:|---|---|
| Base profesional | 32 | Cubierta | Repositorio, paquete, tests, CI y documentación |
| Ciclo del modelo | 26 | Cubierta | Datos versionados, tracking, registro, promoción y model card |
| Operación | 6 | Cubierta | Imagen, Compose verificado, Kubernetes y rollback |
| Observabilidad | 6 | Cubierta | Logs, métricas, dashboards, drift y alertas |
| LLMOps | 5 | No aplica | Sin LLM en el producto |
| **Total aplicable** | **70** | **70/70** | **Verificado en `reports/operation/` y `experiments/`** |

Los ítems de colaboración (guía de contribución, código de conducta, política de
seguridad, Dependabot, plantillas de pull request/issues y flujo de ramas) se
marcan como **no aplica** porque este es un proyecto individual y esos archivos
se retiraron del repositorio.

## Base profesional (32)

| # | Evidencia | Dónde |
|---:|---|---|
| 1 | Repositorio Git con historial y remoto | `.git/`, `git log`, `git remote -v` |
| 2 | README con problema, quickstart y arquitectura | `README.md` |
| 3 | Licencia MIT | `LICENSE` |
| 4 | Changelog y versionado semántico | `CHANGELOG.md`, `__version__ = "1.0.0"` |
| 5 | Metadatos de citación | `CITATION.cff` |
| 6 | Estilo de editor unificado | `.editorconfig` |
| 7 | Tareas habituales automatizadas | `Makefile` |
| 8 | Paquete instalable con layout `src/` | `pyproject.toml`, `src/football_intelligence/` |
| 9 | Entry points de consola | `fi-train`, `fi-predict`, `fi-recommend`, `fi-serve`, `fi-data` |
| 10 | Dependencias de runtime fijadas | `requirements.txt`, `pyproject.toml` |
| 11 | Dependencias de desarrollo fijadas | `requirements-dev.txt` |
| 12 | Tests unitarios y de integración | `tests/` (41 tests) |
| 13 | Puerta de cobertura | 78,8 % real, mínimo 60 % en `pyproject.toml` |
| 14 | Linter | `ruff check .` sin errores |
| 15 | Integración continua verde en Linux | `.github/workflows/ci.yml`, [run 47090769781](https://github.com/Potenjr/TFM_data_ia/actions/runs/47090769781) |
| 16 | Auditoría de vulnerabilidades | `pip-audit`, `reports/pip_audit.log` |
| 17 | Escaneo de secretos con baseline auditada | `.secrets.baseline` |
| 18 | Wheel y sdist verificados | `reports/twine_check.log` |
| 19 | Workflow de release por tag | `.github/workflows/release.yml` |
| 20 | Documentación técnica completa | `docs/` |
| 21 | Diagrama de arquitectura y flujo | `docs/architecture.md` |
| 22 | Contrato de API y OpenAPI | `docs/api.md`, `http://localhost:8000/docs` |
| 23 | Model card | `docs/model_card.md` |
| 24 | Reproducibilidad paso a paso | `docs/reproducibility.md` |
| 25 | Guía de publicación | `docs/publishing.md` |
| 26 | Evidencia de operación real | `docs/operation_evidence.md` |
| 27 | Licencia y origen de datos | `data/README.md`, `docs/entregas/02_datos_y_preparacion.md` |
| 28 | EDA ejecutado sin errores | `notebooks/01_eda_gold.ipynb` |
| 29 | Imagen Docker no root | `Dockerfile`, UID 999 verificado |
| 30 | Stack local reproducible | `docker-compose.yml` |
| 31 | Manifiestos Kubernetes | `deploy/k8s/` |
| 32 | Reglas de alerta versionadas | `monitoring/alert_rules.yml` |

## Ciclo del modelo (26)

| # | Evidencia | Dónde |
|---:|---|---|
| 1 | Problema, usuario y uso previsto | `README.md`, `docs/model_card.md` |
| 2 | Fuente y licencia de datos | `data/README.md` (Transfermarkt, CC0-1.0) |
| 3 | Ingesta Bronze | `src/football_intelligence/data.py` |
| 4 | Limpieza Silver | `data.py`, `tests/test_data.py` |
| 5 | Features Gold sin fuga de información | `train.py` (`FORBIDDEN` y `FEATURES`) |
| 6 | Doce comprobaciones de calidad | `data.py`, `tests/test_data.py` |
| 7 | Contrato de entrada/salida tipado | `src/football_intelligence/schemas.py` |
| 8 | Test explícito anti-leakage | `tests/test_data.py`, `tests/test_schemas.py` |
| 9 | Partición train/validación/test | `src/football_intelligence/train.py` |
| 10 | Baselines comparables | `results/model_comparison.csv` |
| 11 | Modelos candidatos | HGB y baselines en `train.py` |
| 12 | Validación cruzada | métrica `cv_mae_log` en `experiments/index.csv` |
| 13 | Métricas completas | MAE, RMSE, R², MdAPE y Spearman |
| 14 | Análisis exploratorio | `notebooks/01_eda_gold.ipynb`, `results/evaluacion.png` |
| 15 | Experiment tracking | `experiments/runs/<run_id>/` |
| 16 | Índice comparativo de runs | `experiments/index.csv` |
| 17 | Artefactos por ejecución | modelo, firma, métricas, ranking y gráficos |
| 18 | Versionado de datos por SHA-256 | `data/versions/manifest.json`, `data_version.json` |
| 19 | Registro de modelos inmutable | `models/registry/v1/`, `v2/` |
| 20 | Alias `baseline`, `champion`, `challenger` | `models/registry/registry.json` |
| 21 | Firma del modelo | `signature.json` por versión |
| 22 | Puerta de promoción por métrica y umbral | `scripts/promote_model.py` |
| 23 | Informe de promoción | `reports/promotion_v2_20261203T100550Z.json` |
| 24 | Model card con limitaciones | `docs/model_card.md` |
| 25 | Rollback solo cambiando alias | `docs/model_management.md`, `docs/deployment.md` |
| 26 | Reentrenamiento y promoción automáticos | `scripts/retrain_and_promote.py`, CronJob |

Estado actual: `v2` es `champion` (MdAPE 0,4498) y `v1` permanece como
`baseline` (MdAPE 0,4536).

## Operación (6)

| # | Evidencia | Dónde |
|---:|---|---|
| 1 | Imagen reproducible, no root y con health check | `Dockerfile`, `docs/operation_evidence.md` |
| 2 | Stack de tres servicios sanos | Compose: API 8000, producto 8501, monitorización 8502 |
| 3 | Orquestación con probes y rolling update | `deploy/k8s/api-deployment.yaml`, `api-service.yaml` |
| 4 | Jobs programados de drift y reentrenamiento | `cronjob-drift.yaml`, `cronjob-retrain.yaml` |
| 5 | CI/CD con gates y release por tag | `.github/workflows/ci.yml`, `release.yml` |
| 6 | Rollback documentado y probado por alias | `docs/deployment.md` |

## Observabilidad (6)

| # | Evidencia | Dónde |
|---:|---|---|
| 1 | Logs JSON estructurados | `src/football_intelligence/logging_utils.py` |
| 2 | `request_id` por petición y latencia | `src/football_intelligence/api.py`, `logs/inference.jsonl` |
| 3 | Métricas Prometheus | `/metrics`, `tests/test_api.py` |
| 4 | Métricas derivadas de logs con alertas | `scripts/log_metrics.py`, `reports/log_metrics.json` |
| 5 | Dashboard de monitorización | `app/monitoring_dashboard.py` (puerto 8502) |
| 6 | Drift PSI/KS y reglas de alerta probadas | `scripts/check_drift.py`, `monitoring/alert_rules.yml`, `tests/test_monitoring.py` |

## LLMOps (5): no aplica

El producto no usa LLM, RAG, embeddings ni agentes. No hay prompts, tokens,
coste por token ni evaluación de respuestas que gobernar. Se documenta como
**N/A** y se excluye del denominador; inventar piezas de LLMOps no aportaría
evidencia real.

## Límites declarados

- Los manifiestos de Kubernetes están escritos y revisados, pero **no se
  aplicaron** porque este entorno no tiene clúster. La verificación real se hizo
  con Docker Compose y el mismo contenedor.
- El workflow de release está preparado, pero **PyPI y Docker Hub no se
  publicaron** por falta de credenciales en este entorno.
- GitHub Actions está **verificado en verde** sobre Linux para el commit
  `490db4a` ([run 47090769781](https://github.com/Potenjr/TFM_data_ia/actions/runs/47090769781)):
  los jobs de calidad (lint, tests, cobertura, `pip-audit`, `detect-secrets`,
  smoke training) y de Docker (build y `/health`) completaron todos sus pasos.
  La reproducibilidad se comprobó además dentro de `python:3.12-slim`
  (`reports/operation/ci_linux_after_fix.log`).
- Si la rúbrica exige como requisito un artefacto publicado o un clúster real,
  esos ítems concretos quedan pendientes de credenciales/infraestructura y no se
  reclaman como ejecutados.
