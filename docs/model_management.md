# Gestión y promoción del modelo

## Registro local

El registro vive en `models/registry/`:

```
models/registry/
├── registry.json          # versiones, aliases e historial
├── v1/                    # baseline (primera versión, inmutable)
│   ├── model.joblib
│   ├── metrics.json
│   ├── params.json
│   ├── metadata.json
│   ├── signature.json
│   ├── data_version.json
│   └── baseline_stats.json
└── v2/                    # challenger promocionado a champion
    └── ...
```

Cada versión es **inmutable**: un modelo nuevo se registra como versión nueva, no
se sobrescribe. El alias `baseline` queda fijado para siempre a `v1`. Los aliases
`champion` (producción) y `challenger` (mejor candidata no productiva) apuntan a
la versión correspondiente en `registry.json`.

### Versiones actuales

| Versión | Modelo | MdAPE | MAE log | Alias |
|---|---|---:|---:|---|
| v1 (baseline) | HGB 16 hojas / 400 iter | 45,36 % | 0,587 | `baseline` |
| v2 | HGB 16 hojas / 800 iter | **44,98 %** | 0,589 | `challenger`, `champion` |

`v2` se promocionó porque mejora la **MdAPE**, la métrica que importa al producto
(error relativo típico), aunque su MAE absoluto sea 0,002 peor. La decisión y los
números quedan en `reports/promotion_v2_*.json`.

## Ciclo de vida

```bash
# 1. Entrenar una candidata (escribe experiments/runs/<run_id>/)
python scripts/train.py --run-name challenger-v3 --model hgb --hgb-leaves 16 --hgb-iters 600

# 2. Registrarla como challenger (no toca champion)
python scripts/register_model.py --run-dir experiments/runs/<run_id> --alias challenger

# 3. Comparar challenger vs champion con una métrica y promover si mejora
python scripts/promote_model.py --candidate challenger --metric mdape_eur --min-improvement 0.01
```

`promote_model.py` devuelve código 0 si promociona y 2 si rechaza. El informe
JSON incluye métricas de ambas versiones, el umbral, la decisión y el motivo.

## Criterio de promoción

- **Manual pero ejecutable:** la promoción se lanza con un comando o un job
  programado; no se cambia ningún alias a mano en `registry.json`.
- **Métrica primaria:** `mdape_eur` (menor es mejor). Alternativas admitidas:
  `mae_log`, `rmse_log` (menor) y `r2_log`, `spearman` (mayor).
- **Umbral:** `--min-improvement` exige una mejora relativa mínima. En el ejemplo
  `0.01` significa un 1 % mejor que el champion.
- **Sin fuga:** la comparación usa las métricas del test 2024/25 guardadas en la
  ejecución; nunca se re-evalúa con la temporada de scoring.
- **Rollback:** para volver atrás, `python -c "from football_intelligence import registry; registry.assign_alias('champion', 1)"`
  y reiniciar la API (o hacer rollout del Deployment).

## Firma del modelo

Cada versión guarda `signature.json` (generado desde `schemas.py`) con:

- campos de entrada obligatorios y sus rangos;
- campos derivados (`age_sq`, ratios por 90);
- esquema de salida (`predicted_value_eur`, `undervaluation_score`, `signal_strength`);
- lista exacta de features del pipeline.

La API valida contra ese contrato y `/model` publica la firma de la versión
`champion`.
