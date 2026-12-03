# Football Intelligence

[![CI](https://github.com/Potenjr/TFM_data_ia/actions/workflows/ci.yml/badge.svg)](https://github.com/Potenjr/TFM_data_ia/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Trabajo de Fin de Máster — Máster en Data Science & IA.

**Football Intelligence** es una herramienta de cribado para scouting: dada una
posición y un presupuesto, propone una lista corta de jugadores a los que merece
la pena ir a ver. Un modelo de Machine Learning estima el valor de mercado que
corresponde a un jugador según su rendimiento, edad, posición y liga; si supera su
valor actual, es candidato a revisar. Cubre delanteros y centrocampistas de 14
ligas.

> **Es una señal para decidir a quién ver, no una valoración.** El error
> porcentual mediano del modelo es ≈ 45 %. Mira minutos y aportación antes de
> concluir nada. Detalle en la [model card](docs/model_card.md).

![Aplicación](docs/img/app_mvp.png)

## Qué problema resuelve y para quién

Un club con presupuesto limitado no puede ver jugar a miles de futbolistas. El
producto reduce el mercado a una lista corta priorizada, para que un director
deportivo o un ojeador dedique las horas de scouting a los candidatos con mejor
señal. La decisión que soporta es **a quién observar primero**, no cuánto pagar.

## Arquitectura y tipo de inferencia

- **Inferencia batch:** el ranking 2025/26 se calcula al entrenar y la app
  Streamlit lo filtra. Es el modo principal del MVP.
- **Inferencia online:** API FastAPI con `/predict` y `/predict/batch` para
  integraciones y demos.
- **Servicios:** API (8000), dashboard de producto (8501) y dashboard de
  monitorización (8502), imagen Docker común.
- **Despliegue:** Docker Compose en local/servidor y manifiestos Kubernetes en
  `deploy/k8s/` (Deployment, Service, probes, CronJob).
- **Modelo:** se carga desde `models/registry/` (alias `champion`), nunca desde
  un notebook.

Diagrama completo, artefactos y flujo de una predicción:
[docs/architecture.md](docs/architecture.md).

## Cómo ejecutarlo

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"

streamlit run app/streamlit_app.py     # app (usa results/ranking ya incluido)
pytest -q                              # tests + cobertura (umbral 60 %)
ruff check .                           # lint
```

`requirements.txt` y `pyproject.toml` fijan todas las versiones. La app funciona
sin descargar los datos originales porque `results/ranking_infravalorados_2025_26.csv`
está versionado.

## Cómo entrenar el modelo

```bash
python scripts/train.py
# equivale a: python -m football_intelligence.cli train
```

Dura ≈ 2 min, usa semilla 42 y escribe:

- `experiments/runs/<run_id>/` — modelo, métricas, parámetros, firma, estadísticas
  de baseline y artefactos (comparación, errores, backtest, gráfico, ranking);
- `experiments/index.csv` — bitácora comparable de ejecuciones;
- `results/` — ranking del producto y tablas de evaluación.

Para un smoke test rápido (lo usa el CI):

```bash
python scripts/smoke_train.py
```

### Datos y versionado

El Gold está en `data/gold/gold_player_seasons.csv` y su hash en
`data/versions/manifest.json`. El entrenamiento **verifica el hash** antes de
leer; si no coincide, aborta. Origen: Transfermarkt (David Cariboo), CC0-1.0.
Para regenerar el Gold desde los CSV originales:

```bash
# coloca players.csv, appearances.csv y player_valuations.csv en data/bronze/
python scripts/build_dataset.py --bronze data/bronze
```

Ver [data/README.md](data/README.md) y [docs/reproducibility.md](docs/reproducibility.md).

## Cómo obtener una predicción

### Batch (CSV)

```bash
python scripts/predict.py \
  --input data/gold/gold_player_seasons.csv \
  --output /tmp/predicciones.csv
```

### Ranking de producto

```bash
python -m football_intelligence.cli recommend \
  --position Attack --budget 3000000 --min-minutes 1500 --max-age 30 --top 5
```

### API online

```bash
uvicorn football_intelligence.api:app --host 0.0.0.0 --port 8000
curl http://localhost:8000/health
curl -X POST http://localhost:8000/predict -H "Content-Type: application/json" \
  -d '{"position":"Attack","sub_position":"Centre-Forward","competition_id":"ES1","age":24,"matches_played":30,"minutes_played":2000,"goals":10,"assists":5,"yellow_cards":2,"red_cards":0,"market_value_in_eur":1000000}'
```

| Método | Ruta | Entrada | Salida |
|---|---|---|---|
| GET | `/health` | — | estado y versión del modelo |
| GET | `/model` | — | métricas, features y firma |
| POST | `/predict` | `PlayerFeatures` | `PredictionResponse` |
| POST | `/predict/batch` | 1–500 jugadores | lista de predicciones |
| GET | `/metrics` | — | métricas Prometheus |

Contrato completo, errores 422/503 y ejemplos: [docs/api.md](docs/api.md).
OpenAPI interactivo en `http://localhost:8000/docs`.

## Docker

```bash
docker compose up --build -d
docker compose ps
curl http://localhost:8000/health          # API
curl http://localhost:8501/_stcore/health  # dashboard de producto
curl http://localhost:8502/_stcore/health  # dashboard de monitorización
docker compose logs --tail=50 api
docker compose down
```

| Servicio | Imagen | Puerto | Health check |
|---|---|---:|---|
| `api` | `football-intelligence` | 8000 | `HEALTHCHECK` → `/health` |
| `dashboard` | `football-intelligence` | 8501 | `HEALTHCHECK` → `/_stcore/health` |
| `monitoring` | `football-intelligence` | 8502 | `HEALTHCHECK` → `/_stcore/health` |

Build y ejecución de un solo contenedor:

```bash
docker build -t football-intelligence:1.0.0 .
docker run --rm -p 8000:8000 football-intelligence:1.0.0
```

Kubernetes y verificación: [docs/deployment.md](docs/deployment.md). Evidencia de
la ejecución real con Compose: [docs/operation_evidence.md](docs/operation_evidence.md).

## MLOps: ciclo del modelo

| Pieza | Dónde | Cómo se usa |
|---|---|---|
| Experiment tracking | `experiments/` | Cada run guarda métricas comparables y artefactos; índice en `index.csv` |
| Registro de modelos | `models/registry/` | Versiones inmutables + aliases `baseline`, `champion`, `challenger` |
| Firma del modelo | `signature.json` | Esquema de entrada/salida compartido con la API |
| Promoción | `scripts/promote_model.py` | Compara challenger vs champion por métrica y umbral |
| Entrenamiento | `scripts/train.py` | Reproducible, semilla fija, datos verificados |
| Inferencia | API + `scripts/predict.py` | Modelo cargado desde el registro |
| CI/CD | `.github/workflows/ci.yml` | Lint, tests+cobertura, pip-audit, detect-secrets, smoke train |

### Registro y promoción

```bash
# registrar una candidata (no toca producción)
python scripts/register_model.py --run-dir experiments/runs/<run_id> --alias challenger

# promover solo si mejora la MdAPE al menos un 1 %
python scripts/promote_model.py --candidate challenger --metric mdape_eur --min-improvement 0.01
```

El informe de decisión queda en `reports/promotion_*.json`. Criterio, rollback y
estado actual: [docs/model_management.md](docs/model_management.md).

### Observabilidad y reentrenamiento

- Logs JSON (`logs/inference.jsonl`) con evento, versión, latencia y predicción.
- Métricas de volumen, error rate y p95 desde logs y `/metrics`.
- Drift PSI/KS contra el baseline de entrenamiento (`scripts/check_drift.py`).
- Alertas con test en `monitoring/alert_rules.yml` y `tests/test_monitoring.py`.
- Estrategia y CronJob: [docs/observability.md](docs/observability.md) y
  [docs/retraining.md](docs/retraining.md).

## Estructura

```
.
├── src/football_intelligence/   # paquete instalable (data, train, model, api, monitoring)
├── src/                         # wrappers compatibles para scripts antiguos
├── app/streamlit_app.py         # MVP: filtros, lista, detalle y exportación
├── scripts/                     # ejecuciones repetibles (train, predict, promote, drift…)
├── data/                        # gold + manifest + samples (bronze no versionado)
├── experiments/                 # runs + index.csv + artefactos
├── models/registry/             # versiones, aliases y firmas
├── results/                     # ranking, comparación, errores, backtest
├── notebooks/                   # EDA ejecutado, fuera del paquete
├── tests/                       # tests de datos, contrato, API, drift, registro
├── deploy/k8s/                  # manifiestos Kubernetes
├── monitoring/                  # reglas Prometheus
├── docs/                        # arquitectura, model card, API, operación, etc.
├── Dockerfile · docker-compose.yml · pyproject.toml
└── README.md · LICENSE · CONTRIBUTING.md
```

## Resultados en una línea

El modelo reduce un 36 % el error frente al mejor baseline (MAE log 0,927 → 0,589)
y los jugadores que marca evolucionan mejor un año después, pero su error típico
es del 45 %: por eso se usa como cribado, no como valoración. Detalle en
[docs/model_card.md](docs/model_card.md) y [entrega 3](docs/entregas/03_machine_learning.md).

## Documentación

- [Arquitectura y artefactos](docs/architecture.md)
- [Model card](docs/model_card.md)
- [API](docs/api.md)
- [Gestión y promoción del modelo](docs/model_management.md)
- [Despliegue y operación](docs/deployment.md)
- [Observabilidad](docs/observability.md)
- [Reentrenamiento](docs/retraining.md)
- [Reproducibilidad](docs/reproducibility.md)
- [Cumplimiento de la rúbrica MLOps](docs/mlops_rubric.md)
- [Evidencia de operación](docs/operation_evidence.md)
- [Flujo de ramas y gates](docs/git_workflow.md)
- [Publicación PyPI/Docker Hub](docs/publishing.md)
- Entregas del TFM: [1](docs/entregas/01_ideas_producto.md) ·
  [2](docs/entregas/02_datos_y_preparacion.md) ·
  [3](docs/entregas/03_machine_learning.md) ·
  [4](docs/entregas/04_diseno_frontal_ux.md) ·
  [5](docs/entregas/05_mvp_final.md)

## Fuente de datos y licencia

Transfermarkt (David Cariboo), licencia CC0-1.0:
[GitHub](https://github.com/dcaribou/transfermarkt-datasets) ·
[Kaggle](https://www.kaggle.com/datasets/davidcariboo/player-scores).

Código bajo licencia [MIT](LICENSE). Contribuciones: [CONTRIBUTING.md](CONTRIBUTING.md).

Autor: Adrián Potenciano.
