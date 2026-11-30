# Football Intelligence

Trabajo de Fin de Máster — Máster en Data Science & IA

## Descripción

**Football Intelligence** es un motor de apoyo al scouting que detecta jugadores de fútbol
potencialmente infravalorados. Un modelo de Machine Learning estima el valor de mercado que
corresponde a un jugador según su rendimiento, edad, posición y liga; si supera su valor actual, es
candidato a revisar. Dada una posición y un presupuesto, el sistema devuelve una lista corta.

El alcance es deliberadamente acotado: delanteros y centrocampistas de 14 ligas, usado como
herramienta de **cribado** (preselección), no como valoración ni recomendación de fichaje.

## Estructura del repositorio

```
.
├── docs/entregas/
│   ├── 01_ideas_producto.md          # Entrega 1: ideas de producto
│   ├── 02_datos_y_preparacion.md     # Entrega 2: datos, Bronze -> Silver -> Gold
│   ├── 03_machine_learning.md        # Entrega 3: modelo, evaluación y uso en el producto
│   └── 04_diseno_frontal_ux.md       # Entrega 4: diseño del frontal y experiencia de usuario
├── docs/img/                         # Mockup del frontal (imagen)
├── docs/mockup/                      # Mockup del frontal (HTML editable)
├── data/
│   ├── bronze/                       # CSV originales completos (NO versionado, ver data/README.md)
│   ├── samples/                      # Muestra de 100 filas de cada fuente original
│   ├── silver/                       # Datos limpios e intermedios
│   └── gold/                         # Dataset final (gold_player_seasons.csv) e informe de calidad
├── src/
│   ├── build_gold_dataset.py         # Pipeline Bronze -> Silver -> Gold (con controles de calidad)
│   ├── train_models.py               # Experimentos de ML, evaluación y ranking del producto
│   └── recommend.py                  # Filtros de consumo (posición, presupuesto, minutos, edad)
├── results/                          # Métricas, errores, backtest, gráficos y ranking del producto
├── notebooks/
├── models/
├── .gitignore
└── README.md
```

## Cómo reproducirlo

```bash
pip install pandas numpy scikit-learn scipy matplotlib

# 1. Descargar los 3 CSV (ver data/README.md) y colocarlos en data/bronze/
python src/build_gold_dataset.py --bronze data/bronze     # genera el Gold
python src/train_models.py                                # entrena, evalúa y genera el ranking (~2 min)
python src/recommend.py --position Attack --budget 3000000 --min-minutes 1500 --max-age 30 --top 5
```

## Fuente de datos

Dataset público **Transfermarkt** (David Cariboo), licencia CC0-1.0:
[GitHub](https://github.com/dcaribou/transfermarkt-datasets) ·
[Kaggle](https://www.kaggle.com/datasets/davidcariboo/player-scores)

## Entregas

| Entrega | Descripción | Estado |
|---|---|---|
| [Entrega 1](docs/entregas/01_ideas_producto.md) | Propuesta inicial de ideas de producto | ✅ |
| [Entrega 2](docs/entregas/02_datos_y_preparacion.md) | Datos y preparación (v2, revisada tras feedback) | ✅ |
| [Entrega 3](docs/entregas/03_machine_learning.md) | Machine Learning: baseline, modelo, evaluación y backtest | ✅ |
| [Entrega 4](docs/entregas/04_diseno_frontal_ux.md) | Diseño del frontal y experiencia de usuario (mockup) | ✅ |

## Autor

Adrián Potenciano — Máster en Data Science & IA


