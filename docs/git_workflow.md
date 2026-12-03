# Flujo de ramas y gates

## Ramas

| Rama | Uso |
|---|---|
| `main` | Código desplegable; protegida |
| `feat/<tema>` | Nueva funcionalidad o modelo |
| `fix/<tema>` | Corrección de bug |
| `docs/<tema>` | Documentación |
| `release/<x.y.z>` | Preparación de release (opcional) |

Flujo: `main` → rama corta → PR → CI verde → revisión → squash merge a `main`.
No se hace push directo a `main` (salvo el bootstrap inicial del repositorio).

## Gates obligatorios

El workflow `.github/workflows/ci.yml` se ejecuta en cada push y PR:

1. `ruff check .` — lint.
2. `pytest -q` — tests + cobertura (umbral 60 % en `pyproject.toml`).
3. `pip-audit -r requirements.txt` — vulnerabilidades de dependencias.
4. `detect-secrets scan --baseline .secrets.baseline` — secretos.
5. `python scripts/smoke_train.py` — entrenamiento mínimo end-to-end.

Un run con cualquier paso en rojo queda en rojo y **no** permite merge. En GitHub:
`Settings → Branches → main → Require status checks to pass → CI`.

## Releases

- Tag semántico: `git tag v1.0.0 && git push origin v1.0.0`.
- `.github/workflows/release.yml` construye wheel/sdist, publica en PyPI
  (trusted publishing o `PYPI_API_TOKEN`) y publica la imagen en Docker Hub
  (`DOCKERHUB_TOKEN`). Sin esos secretos el job de publicación queda en rojo,
  nunca simula éxito.
- El changelog se escribe en la release de GitHub.

## Revisión de modelos

Los cambios de modelo no van en el mismo PR que cambios de contrato de la API sin
tests. Cualquier nuevo champion debe incluir:

- ejecución en `experiments/index.csv`;
- métricas comparables en `metrics.json`;
- informe de promoción en `reports/promotion_*.json`;
- actualización de `docs/model_card.md` si cambian datos, features o métricas.
