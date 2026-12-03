# Reproducibilidad

## Reconstruir el entorno desde cero

```bash
git clone https://github.com/Potenjr/TFM_data_ia.git
cd TFM_data_ia
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate
pip install -e ".[dev]"
```

`pyproject.toml` y `requirements.txt` fijan todas las versiones. La instalación
editable da acceso al paquete `football_intelligence` y a los entry points.

## Datos

- **Gold versionado** en `data/gold/gold_player_seasons.csv` (2 MB).
- **Manifiesto** `data/versions/manifest.json` con versión, SHA-256, filas y bytes.
- **Checkout estable** `.gitattributes` fija los CSV de datos como binarios byte a
  byte, de modo que Git no convierte CRLF/LF y el SHA-256 es el mismo en Windows
  y en Linux.
- El entrenamiento llama a `verify_dataset()` antes de leer: si el hash no
  coincide, aborta con `DataIntegrityError`.
- `data/bronze/` se descarga de la fuente pública (ver `data/bronze/README.md`).
- Los tests de datos comprueban esquema, rangos, unicidad, temporadas y hash
  (`tests/test_data.py`).

Regenerar el Gold:

```bash
python scripts/build_dataset.py --bronze data/bronze
# escribe data/gold, data/silver y data/versions/manifest.json
```

## Entrenamiento

```bash
python scripts/train.py                 # ~2 min, semilla 42
```

Cada ejecución escribe `experiments/runs/<run_id>/` con `model.joblib`,
`metrics.json`, `params.json`, `signature.json`, `data_version.json`,
`baseline_stats.json` y artefactos (comparación, errores, backtest, gráfico,
ranking). `experiments/index.csv` permite comparar ejecuciones.

La ejecución actual de referencia es
`20261203T100421Z-baseline-fd6cc5` (v1 baseline) y
`20261203T100519Z-challenger-163008` (v2 champion).

## Predicción batch

```bash
python scripts/predict.py --input data/gold/gold_player_seasons.csv --output /tmp/predicciones.csv
python -m football_intelligence.cli recommend --position Attack --budget 3000000 --min-minutes 1500 --max-age 30 --top 5
streamlit run app/streamlit_app.py
```

## Verificación rápida

```bash
pytest -q                 # 41 tests, cobertura 79 %
ruff check .
python scripts/smoke_train.py
```

## Docker

```bash
docker build -t football-intelligence:1.0.0 .
docker run --rm -p 8000:8000 football-intelligence:1.0.0
```

La imagen instala el paquete desde `pyproject.toml`, copia el registro y no
necesita red para arrancar.
