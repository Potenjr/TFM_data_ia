# Football Intelligence

Trabajo de Fin de Máster — Máster en Data Science & IA

## Descripción

Este repositorio recoge el desarrollo incremental del Trabajo de Fin de Máster: **Football
Intelligence**, un motor de detección de jugadores de fútbol infravalorados. Dado un
presupuesto y una posición, el sistema genera un ranking de jugadores según su relación
rendimiento/valor de mercado, usando datos reales de estadísticas y mercado de fichajes.

El alcance de esta primera fase se centra deliberadamente en ese único caso de uso (ranking de
infravalorados), dejando como posibles ampliaciones futuras el resto de ideas exploradas en la
Entrega 1 (scouting completo, recomendador por club/presupuesto, interfaz conversacional con IA
Generativa).

El proyecto se desarrolla de forma incremental a lo largo del curso mediante entregas sucesivas,
documentadas en la carpeta [`docs/entregas/`](docs/entregas/).

## Estructura del repositorio

```
.
├── docs/
│   └── entregas/              # Documentación de cada entrega del TFM
│       ├── 01_ideas_producto.md
│       └── 02_datos_y_preparacion.md
├── data/
│   ├── bronze/                 # Datos originales completos (NO versionado, ver data/README.md)
│   ├── samples/                 # Muestra pequeña de cada fuente original (sí versionado)
│   ├── silver/                  # Datos limpios e intermedios
│   └── gold/                    # Dataset final listo para modelado
├── notebooks/                   # Notebooks de exploración y análisis
├── src/                         # Código fuente del proyecto
│   └── build_gold_dataset.py    # Pipeline Bronze → Silver → Gold
├── models/                      # Modelos entrenados / artefactos serializados
├── .gitignore
└── README.md
```

## Fuente de datos

Dataset público **Transfermarkt** (David Cariboo), licencia CC0-1.0:
[github.com/dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) ·
[Kaggle](https://www.kaggle.com/datasets/davidcariboo/player-scores)

Más detalle sobre fuentes, transformaciones y limitaciones en
[`docs/entregas/02_datos_y_preparacion.md`](docs/entregas/02_datos_y_preparacion.md).

## Entregas

| Entrega | Descripción | Estado |
|---|---|---|
| [Entrega 1](docs/entregas/01_ideas_producto.md) | Propuesta inicial de ideas de producto | ✅ Completada |
| [Entrega 2](docs/entregas/02_datos_y_preparacion.md) | Datos y preparación (Bronze → Silver → Gold) | ✅ Completada |
| Entrega 3 | Modelado y evaluación | ⏳ Pendiente |

## Autor

Adrián Potenciano — Máster en Data Science & IA

