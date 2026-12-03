# Estrategia de reentrenamiento

## Disparadores

| Disparador | Umbral / cadencia | Acción |
|---|---|---|
| Calendario | semanal (CronJob `retrain-weekly`) | Reentrenar con el Gold vigente |
| Drift de features | PSI ≥ 0.20 o KS p < 0.05 en cualquier feature | Abrir ciclo de reentrenamiento y alertar |
| Degradación de producto | MdAPE del champion empeora > 2 pp en la evaluación del nuevo test | Priorizar nueva candidata |
| Cambio de datos | nueva versión de `data/gold` + manifiesto | Reentrenar y registrar |
| Incidente | error rate o latencia sostenidos | Rollback primero, investigar después |

## Procedimiento

```bash
# 0. Verificar integridad de la versión de datos
python -c "from football_intelligence.data_version import verify_dataset; print(verify_dataset())"

# 1. Reentrenar (crea experiments/runs/<run_id>/)
python scripts/train.py --run-name retrain-$(date +%Y%m%d)

# 2. Registrar como challenger (no cambia producción)
python scripts/register_model.py \
  --run-dir experiments/runs/<run_id> --alias challenger

# 3. Comparar y promover solo si mejora la MdAPE al menos un 1 %
python scripts/promote_model.py --candidate challenger --metric mdape_eur --min-improvement 0.01

# 4. Reiniciar la API para que cargue el nuevo champion
docker compose restart api
```

## Automatización

- **CronJob K8s** (`deploy/k8s/cronjob-retrain.yaml`):
  - `check-drift` diario → `scripts/check_drift.py`;
  - `retrain-weekly` semanal → entrena, registra y promociona.
- **GitHub Actions** puede ejecutar el mismo flujo con un runner autohospedado
  que tenga acceso a los datos; hoy el CI solo ejecuta el smoke train para no
  publicar modelos sin revisión.
- **Aprobación:** el paso de promoción es automático solo si se supera el
  umbral; si se quiere revisión humana, se ejecuta el comando manualmente y se
  revisa `reports/promotion_*.json`.

## Datos y versiones

Cada ejecución guarda `data_version.json` con el manifiesto (versión y SHA-256)
usado. Si el Gold cambia, el manifiesto debe regenerarse y el hash debe coincidir
o el entrenamiento falla (`DataIntegrityError`). Esto evita entrenar con datos
distintos a los declarados.

## Qué NO se reentrena

- No se reentrena con la temporada de scoring (2025/26) como test: la evaluación
  sigue siendo 2024/25 y la comparación con el champion es justa.
- No se reentrena en la API ni en el arranque del contenedor.
- No se sobrescribe una versión del registro; siempre se crea una nueva.
