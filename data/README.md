# Datos

Esta carpeta contiene los datasets utilizados en el proyecto, organizados según el flujo
Bronze → Silver → Gold.

## Estructura

```
data/
├── bronze/     # Datos originales sin modificar (NO se sube a GitHub, ver más abajo)
├── samples/    # Muestra pequeña (100 filas) de cada fuente original, sí versionada
├── silver/     # Datos limpios, filtrados y transformados
└── gold/       # Dataset final listo para la siguiente fase (modelado)
```

## Fuente de los datos

Dataset público **Transfermarkt** (David Cariboo), licencia **CC0-1.0** (dominio público):
- Repositorio: https://github.com/dcaribou/transfermarkt-datasets
- Kaggle: https://www.kaggle.com/datasets/davidcariboo/player-scores

De las 12 tablas disponibles, este proyecto utiliza 3:

| Fichero | Filas aprox. | Contenido |
|---|---|---|
| `players.csv` | ~50.000 | Perfil y valor de mercado de cada jugador |
| `appearances.csv` | ~1.890.000 | Rendimiento por partido jugado |
| `player_valuations.csv` | ~656.000 | Histórico de valor de mercado |

## `bronze/` — no versionado en GitHub

Los 3 CSV completos van en `data/bronze/`, pero **no se suben al repositorio** por su tamaño
(hasta 190 MB) — están incluidos en `.gitignore`. Para reproducir el proyecto:

1. Descarga los 3 ficheros desde el [repositorio de Kaggle](https://www.kaggle.com/datasets/davidcariboo/player-scores)
   o desde el [repositorio de GitHub](https://github.com/dcaribou/transfermarkt-datasets).
2. Colócalos en `data/bronze/` con esos mismos nombres.
3. Ejecuta `python src/build_gold_dataset.py` desde la raíz del proyecto.

## `samples/` — sí versionado

Una muestra de 100 filas de cada CSV original (`sample_players.csv`, `sample_appearances.csv`,
`sample_player_valuations.csv`), solo para que cualquiera pueda ver la forma de los datos de
entrada sin tener que descargar los ficheros completos.

## `silver/` y `gold/`

Generados automáticamente por `src/build_gold_dataset.py`:
- `silver/`: tablas limpias e intermedias (`players_silver.csv`, `appearances_silver.csv`).
- `gold/gold_players.csv`: dataset final, una fila por jugador con su rendimiento de la
  última temporada y su métrica de relación rendimiento/valor de mercado. Es el fichero que
  consumirá la fase de modelado.

Ver el detalle completo de las transformaciones en
[`docs/entregas/02_datos_y_preparacion.md`](../docs/entregas/02_datos_y_preparacion.md).
