# Datos

Flujo Bronze → Silver → Gold. Detalle completo en
[`docs/entregas/02_datos_y_preparacion.md`](../docs/entregas/02_datos_y_preparacion.md).

```
data/
├── bronze/     # Originales sin modificar (NO se sube a GitHub)
├── samples/    # Muestra de 100 filas de cada fuente original (sí versionada)
├── silver/     # players_silver.csv, player_season_performance_silver.csv
└── gold/       # gold_player_seasons.csv + gold_build_report.json
```

## Fuente

Dataset público **Transfermarkt** (David Cariboo), licencia **CC0-1.0**:
[GitHub](https://github.com/dcaribou/transfermarkt-datasets) ·
[Kaggle](https://www.kaggle.com/datasets/davidcariboo/player-scores)

| Fichero | Filas aprox. | Contenido |
|---|---|---|
| `players.csv` | 50.000 | Perfil de cada jugador |
| `appearances.csv` | 1.894.000 | Rendimiento por partido |
| `player_valuations.csv` | 656.000 | Histórico fechado de valor de mercado |

## Reproducir

1. Descarga los 3 CSV y colócalos en `data/bronze/` con esos nombres (no se versionan: hasta 190 MB).
2. `python src/build_gold_dataset.py --bronze data/bronze`

El pipeline aborta sin guardar el Gold si falla alguno de sus 12 controles de calidad.

## Gold: `gold_player_seasons.csv`

Una fila = un jugador en una temporada (clave `player_id` + `season`), con edad y valor de mercado
**a una fecha de referencia fija** (30 de junio del año de cierre). Las columnas
`valuation_next_date` y `market_value_next_year_eur` son **solo para backtesting** y no deben usarse
como variables de entrada de ningún modelo.
