# Model card — modelo de valor de mercado de Football Intelligence

| Campo | Valor |
|---|---|
| Nombre del modelo | `football-intelligence-market-value` |
| Campeón del registro | `v2` — `HGB(leaves=16,iter=800)` |
| Baseline del registro | `v1` — `HGB(leaves=16,iter=400)` |
| Responsable | Adrián Potenciano (TFM) |
| Licencia | MIT (código); fuente de datos CC0-1.0 |
| Última actualización | 2026-12-03 |
| Tarea | Regresión supervisada: `log(market_value_in_eur)` |
| Tipo de inferencia | Batch (ranking) + online (FastAPI) |

## Uso previsto

Football Intelligence es una **herramienta de cribado para scouting**. Dada una
posición y un presupuesto, genera una lista corta de jugadores cuyo valor de
mercado estimado es superior a su valor actual en Transfermarkt. Ayuda a un
director deportivo o a un ojeador a decidir **a quién ver**, no cuánto pagar.

**Usuarios:** directores deportivos, ojeadores y analistas de clubes con
presupuestos de scouting limitados. **Decisión apoyada:** priorizar qué jugadores
merecen una observación en directo.

## Uso fuera de alcance

- No es una valoración de traspaso, una oferta de contrato ni una recomendación
  salarial.
- No predice rendimiento futuro, lesiones ni potencial.
- No es válido para porteros ni defensas (están excluidos de los datos).
- No es válido para ligas fuera de las 14 ligas domésticas soportadas.
- No sustituye ver al jugador ni las comprobaciones médicas o de antecedentes.

## Datos de entrenamiento

| Elemento | Detalle |
|---|---|
| Fuente | [Transfermarkt datasets](https://github.com/dcaribou/transfermarkt-datasets) (David Cariboo), CC0-1.0 |
| Unidad | Una temporada de un jugador (`player_id` + `season`) |
| Cobertura | 2021/22–2025/26, Attack y Midfield, 14 ligas domésticas |
| Filas | 13.946 jugador-temporada (Gold v1) |
| Temporadas de entrenamiento | 2021/22, 2022/23, 2023/24 — 8.235 filas |
| Temporada de test (nunca vista) | 2024/25 — 2.747 filas |
| Temporada de scoring del producto | 2025/26 — 2.833 filas |
| Versión de datos | `gold-2025-26-v1`, SHA-256 `74a10d8c…36d35` en `data/versions/manifest.json` |
| Objetivo | `log(market_value_in_eur)` a 30 de junio de la temporada |
| Features | edad, edad², minutos, partidos, goles, asistencias, goles/90, asistencias/90, amarillas/90, rojas, posición, subposición, grupo de liga |
| Features prohibidas | valor de mercado actual y del año siguiente, fechas de valoración (barrera anti-leakage en `train.py`) |

## Modelo y validación

Familia de modelo: `HistGradientBoostingRegressor` (learning rate 0,05, 16 hojas,
800 iteraciones, mínimo 30 muestras por hoja, L2 1,0, semilla 42). Está envuelto
en un pipeline de scikit-learn con codificación one-hot para las features
categóricas.

Los hiperparámetros se seleccionaron con `GroupKFold` por jugador usando **solo
las temporadas de entrenamiento**. La temporada de test 2024/25 nunca se usó para
la selección.

### Métricas del campeón (v2) en la temporada no vista 2024/25

| Métrica | Valor |
|---|---:|
| MAE (log) | 0,589 |
| RMSE (log) | 0,761 |
| R² (log) | 0,758 |
| Error porcentual absoluto mediano (MdAPE) | 44,98 % |
| Predicciones dentro de ×1,5 del valor real | 44,2 % |
| Correlación de Spearman | 0,859 |
| MAE del baseline (posición × liga) | 0,927 |
| Mejora sobre el baseline | 36,4 % menos MAE |

### Backtest de utilidad (2024/25 → 2025/26)

Los jugadores marcados en el top 10 % de infravaloración dentro de cada cuartil
de valor cambiaron su valor de mercado en **+0,043 puntos log** de media frente a
**−0,094** del resto; diferencia **+0,137** (IC 95 % 0,066–0,214). La señal es
real pero moderada; es más fuerte en los extremos que entre jugadores adyacentes.

## Limitaciones y riesgos

1. **Error absoluto alto.** El error típico ronda el 45 %. Úsalo para hacer una
   lista corta, no para valorar.
2. **Contracción hacia la media.** Los jugadores de bajo valor se sobreestiman y
   los de alto valor se subestiman. Filtra siempre por presupuesto y compara
   dentro de una banda de valor.
3. **Conjunto de features estrecho.** Solo se observan goles, asistencias,
   tarjetas, minutos, edad, posición y liga. El trabajo defensivo, la construcción
   de juego, el potencial, las lesiones y la situación contractual son invisibles.
4. **Cobertura de ligas.** Solo se puntúan las ligas con al menos 100 filas de
   entrenamiento; el grupo `OTHER` se estima mal y se excluye del producto.
5. **Etiqueta de mercado.** El objetivo es la estimación colectiva de
   Transfermarkt, no un precio real de traspaso.
6. **Sin garantía de equidad individual.** El modelo puede reproducir sesgos de
   mercado por liga, edad o proxies de nacionalidad; no debe usarse para ordenar
   personas fuera del contexto de scouting.

## Monitorización y mantenimiento

- Los logs estructurados de inferencia se escriben como líneas JSON
  (`logs/inference.jsonl`).
- El volumen de peticiones, la tasa de error y la latencia p50/p95 se derivan de
  los logs y se exponen en `GET /metrics`.
- El drift de features se mide con PSI y KS contra el baseline de entrenamiento
  (`scripts/check_drift.py`, `reports/drift_report.json`).
- El reentrenamiento y la promoción se definen en `docs/retraining.md` y
  `docs/model_management.md`. Un challenger solo se convierte en campeón si
  mejora la métrica elegida (MdAPE para el producto).

## Notas éticas y legales

El dataset es CC0-1.0. El modelo es una herramienta de apoyo a la decisión; una
persona debe revisar cada lista corta antes de cualquier decisión deportiva o
financiera. No lo uses para tomar decisiones automatizadas sobre personas ni para
inferir atributos sensibles.

## Firma

El contrato legible por máquina de entrada/salida se guarda con cada versión en
`models/registry/<v>/signature.json` y se sirve en `GET /model`. Requiere campos
tipados de jugador-temporada (`position`, `sub_position`, `competition_id`,
`age`, `matches_played`, `minutes_played`, `goals`, `assists`, `yellow_cards`,
`red_cards`) y, opcionalmente, `market_value_in_eur` para calcular la señal.
