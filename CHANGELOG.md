# Registro de cambios

Todos los cambios relevantes de este proyecto se documentan aquí. El formato
sigue [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) y el proyecto usa
[versionado semántico](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-03

### Añadido

- Paquete instalable `football_intelligence` con puntos de entrada de consola
  (`fi-train`, `fi-predict`, `fi-recommend`, `fi-serve`, `fi-data`).
- Pipeline Bronze → Silver → Gold con comprobaciones de esquema, barreras contra
  fugas de información y un manifiesto de datos SHA-256
  (`data/versions/manifest.json`).
- Seguimiento de experimentos en `experiments/` y un registro local de modelos
  con versiones inmutables, alias y puertas de promoción.
- Servicio de inferencia FastAPI (`/health`, `/model`, `/predict`,
  `/predict/batch`, `/metrics`, `/version`) con logs JSON y métricas Prometheus.
- Dashboard de producto y dashboard de monitorización en Streamlit.
- Detección de drift PSI/KS, métricas derivadas de logs, reglas de alerta y
  scripts de reentrenamiento programado.
- Stack multicontenedor con Docker Compose y manifiestos de Kubernetes con
  probes y CronJobs.
- CI con GitHub Actions (lint, tests, cobertura, auditoría de dependencias,
  escaneo de secretos, smoke training y salud del contenedor) y un workflow de
  release disparado por tag.
- Documentación: arquitectura, model card, API, gestión del modelo, despliegue,
  observabilidad, reentrenamiento, reproducibilidad, publicación y evidencia de
  operación.

### Cambiado

- El modelo campeón es `v2` (HGB, 16 hojas, 800 iteraciones), promovido sobre
  `v1` por un MdAPE menor (0,4498 frente a 0,4536).

### Corregido

- `.gitattributes` mantiene los CSV de datos byte a byte, de modo que el dataset
  Gold genera el mismo hash en Windows y Linux y el test de integridad pasa en
  CI.
- Los tests de recomendación importan el paquete instalado
  `football_intelligence` en lugar del directorio `src`, que no es instalable.

[1.0.0]: https://github.com/Potenjr/TFM_data_ia/releases/tag/v1.0.0
