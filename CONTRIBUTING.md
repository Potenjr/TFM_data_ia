# Contribuir

Gracias por mejorar Football Intelligence. Es un proyecto MLOps pequeño y
reproducible; las reglas de contribución son deliberadamente sencillas.

## Preparación del entorno

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
ruff check .
```

## Ramas y pull requests

1. Crea la rama desde `main`: `git switch -c feat/<descripcion-corta>`.
2. Mantén los cambios acotados y añade tests para el comportamiento nuevo.
3. Ejecuta las mismas puertas que CI antes de abrir un PR:

```bash
ruff check .
pytest -q                    # aplica el umbral de cobertura de pyproject.toml
pip-audit -r requirements.txt
detect-secrets scan --baseline .secrets.baseline
python scripts/smoke_train.py
```

4. Abre un PR. El workflow `CI` debe estar en verde; está configurado como check
   obligatorio en `main` (ver `docs/git_workflow.md`).

## Cambios de datos y modelo

- Nunca subas los ficheros crudos de `data/bronze/` (son grandes y se pueden
  reproducir desde la fuente pública).
- Si `data/gold/` cambia de forma intencionada, regenera el manifiesto:
  `python -c "from football_intelligence.data_version import build_manifest, write_manifest; from football_intelligence.config import GOLD_PATH; write_manifest(build_manifest(GOLD_PATH))"`
  e incluye el nuevo `data/versions/manifest.json`.
- Los modelos nuevos se registran como **challenger**, nunca se editan in situ.
  La promoción se decide por métricas mediante `scripts/promote_model.py` (ver
  `docs/model_management.md`).
- No subas secretos, tokens ni credenciales. `detect-secrets` se ejecuta en CI.

## Estilo

- Python 3.12, con anotaciones de tipo cuando aportan claridad.
- Ruff es la puerta de lint/formato (`ruff check .`).
- Las funciones públicas llevan un docstring breve; las decisiones complejas
  llevan un comentario que explica el compromiso adoptado, no la sintaxis.
