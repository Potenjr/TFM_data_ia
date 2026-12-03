# Entrega 3 - Machine Learning

**Producto:** Football Intelligence — motor de jugadores infravalorados
**Entrada:** Gold de la entrega 2 → [`data/gold/gold_player_seasons.csv`](../../data/gold/gold_player_seasons.csv)
**Código:** [`src/train_models.py`](../../src/train_models.py) · [`src/recommend.py`](../../src/recommend.py)
**Resultados:** carpeta [`results/`](../../results/)

> **Resumen.** Un modelo de regresión que estima el valor de mercado "esperable" de un jugador
> (a partir de rendimiento, edad, posición y liga) reduce un **37 % el error** frente al baseline
> más razonable. Los jugadores que marca como infravalorados evolucionan mejor un año después que
> el resto, pero la señal es **moderada**, y el error típico del modelo ronda el 45 %. Es suficiente
> para un MVP como herramienta de **cribado** (preseleccionar a quién mirar), no como valoración
> ni recomendación de fichaje.

---

## 1. Qué problema resuelve el modelo

**Funcionalidad que necesita ML:** decidir si un jugador está *caro* o *barato* respecto a lo que
ofrece. Sin un modelo, "barato" es solo "tiene poco valor"; hace falta saber cuánto valor
**corresponde** a su rendimiento.

**Quién lo usa y qué decisión permite:** un director deportivo o ojeador de un club con presupuesto
limitado que, dada una posición y un presupuesto, quiere una **lista corta de jugadores que merece
la pena revisar** antes de dedicar horas de scouting.

**Tipo de problema:** regresión supervisada, utilizada como base de un ranking/recomendación.

- El modelo predice `log(valor de mercado)`.
- La señal del producto es `undervaluation_score = log(valor predicho / valor actual)`.
  Positivo = el modelo le atribuye más valor del que tiene hoy.

---

## 2. Datos de entrada y salida

Se parte del Gold de la entrega 2 sin repetir la adquisición (13.946 jugadores-temporada,
Attack y Midfield, 2021/22–2025/26). **Una fila = un jugador en una temporada**, con su valoración
a 30 de junio de ese año.

**Variable objetivo:** `log(market_value_in_eur)` a la fecha de referencia.

**Variables de entrada**

| Tipo | Variables |
|---|---|
| Numéricas | `age`, `age²`, `minutes_played`, `matches_played`, `goals`, `assists`, `goals_per_90`, `assists_per_90`, `yellow_per_90`, `red_cards` |
| Categóricas | `position`, `sub_position`, `league_group` (liga doméstica; las ligas con menos de 100 filas en entrenamiento se agrupan en `OTHER`) |

**Disponibilidad en el momento de uso:** todas son conocidas al cierre de temporada, igual que el
valor de mercado que se quiere contrastar.

**Riesgos controlados**

| Riesgo | Cómo se controla |
|---|---|
| **Data leakage por el valor de mercado** | El valor actual **no es una variable de entrada** (haría el problema trivial y vaciaría el concepto de "infravalorado"). El código lo comprueba con un `assert` sobre una lista de columnas prohibidas. |
| **Leakage temporal** | Separación por temporada (ver apartado 4). `market_value_next_year_eur` existe en el Gold **solo para el backtest** y nunca entra en el modelo. |
| **Mismo jugador en varias filas** | La validación cruzada agrupa por `player_id`. |
| **Agrupación de ligas** | La lista de ligas "frecuentes" se calcula **solo con el entrenamiento**. |
| **Calidad del objetivo** | El valor de mercado de Transfermarkt es una estimación colectiva, no un precio de traspaso. |
| **Sesgo de cobertura** | Solo goles/asistencias/tarjetas: no se puede valorar bien a porteros ni defensas (ya excluidos), y el rendimiento de mediocentros defensivos queda infrarrepresentado. |

---

## 3. Baseline y selección de modelos

| Modelo | Qué es | Por qué |
|---|---|---|
| **Baseline global** | Media del log-valor del entrenamiento | Referencia mínima: "no sé nada" |
| **Baseline posición × liga** | Media del log-valor por posición y liga | Referencia razonable sin ML: lo que haría un analista con una tabla dinámica |
| **Ridge** | Regresión lineal regularizada | Simple, interpretable; mide cuánto se explica con efectos lineales |
| **HistGradientBoosting (HGB)** | Árboles potenciados | Captura relaciones no lineales (p. ej. edad × rendimiento) sin ingeniería manual |

**Selección:** rejilla pequeña (Ridge α ∈ {1, 10, 100}; HGB con 8/16 hojas y 200/400 iteraciones,
tasa 0,05), elegida **solo con validación cruzada del entrenamiento** (5 grupos por jugador). No se
ha hecho un ajuste intensivo: el objetivo es un experimento sencillo y reproducible.

| Configuración | MAE log (CV, entrenamiento) |
|---|---|
| Baseline global | 1,274 |
| Baseline posición × liga | 0,916 |
| Ridge (α = 1 / 10 / 100) | 0,616 / 0,617 / 0,636 |
| HGB (8 hojas, 200 / 400 iter.) | 0,591 / 0,581 |
| HGB (16 hojas, 200 / 400 iter.) | 0,580 / **0,578** |

---

## 4. Validación y evaluación

**Estrategia (separación temporal):**

| Conjunto | Temporadas | Filas |
|---|---|---|
| Entrenamiento | 2021/22, 2022/23, 2023/24 | 8.235 |
| **Test (nunca visto)** | 2024/25 | 2.747 |
| Puntuación del producto | 2025/26 (modelo reentrenado con 2021/22–2024/25) | 2.833 |

Hay una limitación: los jugadores del test suelen aparecer también en temporadas de
entrenamiento. Es coherente con el uso real (el producto puntúa jugadores que ya existen en el
histórico), pero significa que el test no mide el rendimiento sobre jugadores completamente nuevos.

**Métricas** (en escala logarítmica, porque el valor de mercado varía de 25 mil a 200 millones de €):
MAE y RMSE del log-valor, R², error porcentual mediano (MdAPE), % de predicciones dentro de un
factor ×1,5 del valor real, y correlación de Spearman (importa el orden, porque el producto
hace un ranking).

### Resultados en test (2024/25)

| Modelo | MAE log | RMSE log | R² | MdAPE | Dentro de ×1,5 | Spearman |
|---|---|---|---|---|---|---|
| Baseline global | 1,281 | 1,550 | −0,005 | 84,6 % | 18,1 % | — |
| Baseline posición × liga | 0,927 | 1,173 | 0,424 | 67,2 % | 26,7 % | 0,640 |
| Ridge (α = 1) | 0,630 | 0,802 | 0,731 | 48,6 % | 39,9 % | 0,842 |
| **HGB (16 hojas, 400 iter.)** | **0,587** | **0,759** | **0,759** | **45,4 %** | **42,9 %** | **0,860** |

- HGB reduce el MAE un **36,7 %** frente al baseline posición × liga (0,927 → 0,587) y un 6,8 %
  frente a Ridge. La mejora sobre Ridge es pequeña: la mayor parte de la ganancia viene de usar
  rendimiento y edad, no de la complejidad del algoritmo.
- Aun así, el modelo **no es preciso en términos absolutos**: el error porcentual mediano es del
  45 % y solo el 43 % de las predicciones queda dentro de ×1,5 del valor real.

### Análisis de errores (HGB, test)

| Hallazgo | Evidencia | Implicación |
|---|---|---|
| **Encogimiento hacia la media por valor** | Sesgo medio (log) +0,42 en el cuartil de valor más bajo y −0,43 en el más alto | El modelo sobrestima a los baratos y subestima a los caros: los "infravalorados" estarán sesgados hacia valores bajos |
| **Ligas poco representadas** | Grupo `OTHER` (n = 58): MAE 1,20 y sesgo −1,03; el resto de ligas, MAE 0,40–0,71 | El producto solo puntúa las 14 ligas con datos suficientes |
| **Sesgos por liga** | Subestima BE1 (−0,39) y PO1 (−0,31); sobrestima SC1 (+0,25), TR1 (+0,18), ES1 (+0,17) | Conviene comparar jugadores de la misma liga |
| **Edad y posición** | MAE estable por tramo de edad (0,58–0,61) y entre Attack (0,57) y Midfield (0,60) | Sin problemas sistemáticos |
| **Mayores fallos** | Los 6 mayores errores son subestimaciones de jugadores valorados en 13–30 M€ con muy pocos goles y asistencias (dos juegan en ligas del grupo `OTHER`) | Probablemente su valor se apoya en aspectos que el modelo no ve (juego defensivo o de construcción, potencial, traspasos recientes). Parece una limitación de las variables, no del algoritmo |
| **Sobreestimaciones** | Jugadores baratos de la liga turca con estadísticas decentes | Posible efecto de liga/mercado no capturado |

Detalle en `results/error_by_group.csv` y `results/top_errors.csv`.

### Backtest de utilidad: ¿acierta el modelo cuando marca a alguien como infravalorado?

La métrica de error no responde a la pregunta del producto. Se comprueba así: se marcan como
infravalorados (top 10 % de `undervaluation_score`) los jugadores de 2024/25 y se compara cómo
cambia su valor de mercado **un año después** (2025/26) frente al resto. Se usa la variación del
log-valor y un intervalo de confianza al 95 % remuestreando jugadores.

| Comparación (top 10 %) | Marcados | Resto | Diferencia [IC 95 %] | Ajustada por edad [IC 95 %] |
|---|---|---|---|---|
| **HGB, global** | +0,039 | −0,093 | **+0,132** [0,055 ; 0,216] | +0,174 [0,105 ; 0,248] |
| **HGB, dentro de cada tramo de valor** | +0,043 | −0,094 | **+0,137** [0,066 ; 0,214] | +0,126 [0,060 ; 0,196] |
| Baseline pos. × liga, dentro de cada tramo | −0,163 | −0,071 | −0,093 [−0,165 ; −0,016] | +0,057 [−0,006 ; 0,123] |

La versión "dentro de cada tramo de valor" marca al top 10 % **dentro de cada cuartil de valor**, que
equivale a filtrar por presupuesto, el uso real del producto, y elimina el sesgo anterior.

**Lectura honesta de los resultados:**

- Los marcados por el modelo evolucionan mejor (diferencia ≈ +0,13 en escala log, ≈ 15 % más de
  variación relativa del valor), y el intervalo excluye el cero.
- El baseline sin ajustar tiene señal negativa (probablemente porque no tiene en cuenta la edad y
  marca a jugadores veteranos con valores bajos, hipótesis que no se ha verificado). Ajustada por
  edad, su señal no se distingue de cero. El modelo ofrece una mejora, aunque los intervalos
  ajustados por edad del modelo y del baseline se solapan parcialmente.
- **La señal es débil para ordenar con precisión**: la correlación entre el score y la variación
  posterior es de solo 0,09. El efecto se concentra en los extremos: el decil menos infravalorado
  cae claramente (−0,22), el más infravalorado es el único con variación media positiva (+0,04)
  y los deciles intermedios son parecidos entre sí (`results/backtest_por_decil.csv`).
- El % de jugadores que suben de valor es casi igual en ambos grupos (28–31 % frente a 29 %). La
  diferencia viene de que los marcados **pierden menos valor**, no de que suban más.
- La variable que se predice es la variación de la *estimación* de Transfermarkt, no el
  beneficio real de un traspaso.

![Evaluación](../../results/evaluacion.png)

---

## 5. Decisión y uso en el producto

**Solución elegida: HistGradientBoosting.** Frente al baseline reduce el error un 37 % (MdAPE
del 67 % al 45 %), ordena mejor (Spearman 0,64 → 0,86) y su señal de infravaloración supera a la del baseline en el
backtest (Ridge no se sometió al backtest). Frente a Ridge la ventaja es pequeña, así que
Ridge sería una alternativa válida y más interpretable si se priorizara la explicabilidad.

**¿Es suficiente para el MVP?** Sí, **como herramienta de cribado**. Reduce unos miles de
jugadores a una lista corta con una señal que se ha comprobado que apunta en la dirección correcta.
**No** lo es como valoración de un jugador ni como recomendación de fichaje: el error típico es del
45 % y el score no ordena bien entre posiciones cercanas.

**Salida que consume el frontal:** `results/ranking_infravalorados_2025_26.csv` (una fila por
jugador puntuado, 2.833 de 14 ligas, ordenado por `rank_overall`).

| Campo | Significado |
|---|---|
| `market_value_in_eur` | Valor de mercado vigente a 30-jun-2026 (última valoración disponible) |
| `predicted_value_eur` | Valor que el modelo considera acorde a su rendimiento, edad, posición y liga |
| `undervaluation_score` | `ln(predicho / actual)`. Un 0,69 equivale a que el modelo lo valora al doble |
| `signal_strength` | `alta` (> 1 RMSE ≈ 0,76; 307 jugadores), `media` (0,5–1 RMSE; 434), `baja` (2.092) |
| `rank_overall`, `rank_in_position` | Posición en el ranking global y dentro de su posición |

`src/recommend.py` aplica los filtros del usuario (posición, presupuesto, minutos, edad, liga).
Ejemplo real (delantero, valor ≤ 3 M€, ≥ 1.500 min, ≤ 30 años; se muestran 3 de las 5 filas devueltas):

```
           name   sub_position competition_id   age  minutes_played  goals  assists  market_value_in_eur  predicted_value_eur  undervaluation_score signal_strength
 Júnior Brumado Centre-Forward            DK1 27.13            1992     16        2             800000.0            6105000.0                 2.032            alta
     Joaquinete   Right Winger           UKR1 28.92            2416      8        7             500000.0            2468000.0                 1.597            alta
Aurelio Oehlers   Right Winger            NL1 22.40            1874      6        2             500000.0            2444000.0                 1.587            alta
```

**Cautelas que el frontal debe mostrar**

1. **Es una señal para revisar, no un veredicto.** Debe acompañarse siempre de las estadísticas del jugador y mostrar el rango de incertidumbre (error típico ≈ ±45 %).
2. **Sesgo hacia valores bajos:** el top 100 del ranking tiene un valor mediano de 0,4 M€ frente a 3,0 M€ de la población. Por eso el filtro de presupuesto es obligatorio y la comparación se hace dentro de un rango de valor, que es justo lo que valida el backtest.
3. **Filtros de edad y minutos:** sin ellos aparecen veteranos de 36–38 años con valor mínimo y jugadores con pocos minutos.
4. **Alcance:** solo delanteros y centrocampistas de 14 ligas. El modelo solo ve goles, asistencias y tarjetas, por lo que subestima el valor de los perfiles cuya aportación no se refleja en ellas (p. ej. mediocentros defensivos) y esos jugadores casi nunca aparecerán como infravalorados.
5. **El "valor" es la estimación de Transfermarkt**, no un precio de traspaso.

**Siguientes pasos** (fuera del alcance de esta entrega): incorporar métricas de eventos
(xG, duelos, pases progresivos; StatsBomb/FBref), un modelo específico para defensas y porteros, y
añadir contrato y potencial.

---

## Reproducibilidad

```bash
python src/build_gold_dataset.py --bronze data/bronze   # Entrega 2: genera el Gold
python src/train_models.py                              # Entrega 3: experimentos y ranking (≈2 min)
python src/recommend.py --position Attack --budget 3000000 --min-minutes 1500 --max-age 30 --top 5
```

Semilla fija (42). Los resultados detallados están en `results/`: `model_comparison.csv`,
`error_by_group.csv`, `top_errors.csv`, `backtest_infravalorados.csv`, `backtest_por_decil.csv`,
`evaluacion.png`, `summary.json` y el ranking del producto.
