# Entrega 2 - Datos y preparación

## Producto: Football Intelligence — motor de jugadores infravalorados

Dado un presupuesto, una posición (y opcionalmente un club/competición), el sistema debe
devolver un ranking de jugadores con mejor relación rendimiento/valor de mercado.

---

## 1. Qué datos necesita el producto

**Unidad de observación:** un jugador activo en la temporada más reciente, con su rendimiento
agregado de esa temporada y su valor de mercado actual. Es decir, una fila = un jugador-temporada.

**Imprescindibles:**
- Identificación y perfil del jugador: nombre, posición, sub-posición, edad.
- Club actual y competición en la que juega.
- Rendimiento reciente: minutos jugados, partidos disputados, goles, asistencias.
- Valor de mercado actual (en euros).

**Deseables (no imprescindibles para esta entrega):**
- Histórico de valor de mercado (evolución, no solo el valor actual).
- Estadísticas más avanzadas de rendimiento (xG, duelos ganados, pases progresivos), que
  requerirían fuentes de datos de eventos más detalladas (p. ej. StatsBomb o FBref) no
  disponibles en el dataset elegido.
- Información sobre lesiones o disponibilidad física.

**Granularidad e histórico:** rendimiento a nivel de partido, agregado por jugador a nivel de
una temporada completa (la última disponible con datos cerrados). No se necesita un histórico
de muchas temporadas para esta primera versión: basta con la temporada más reciente para
estimar el rendimiento "actual" de cada jugador.

---

## 2. Fuentes reales y viabilidad

**Fuente elegida:** dataset público *Transfermarkt* mantenido por David Cariboo
(repositorio [`dcaribou/transfermarkt-datasets`](https://github.com/dcaribou/transfermarkt-datasets),
también publicado en [Kaggle](https://www.kaggle.com/datasets/davidcariboo/player-scores)).

**Cómo se accede:** descarga directa de ficheros CSV (o de un único fichero DuckDB con las
12 tablas) desde el repositorio de GitHub o desde Kaggle. No requiere API key ni autenticación.
Para este proyecto se han descargado y utilizado 3 de las 12 tablas disponibles:

| Tabla | Filas | Uso |
|---|---|---|
| `players.csv` | ~50.000 | Perfil y valor de mercado de cada jugador |
| `appearances.csv` | ~1.890.000 | Rendimiento por partido (se agrega por jugador/temporada) |
| `player_valuations.csv` | ~656.000 | Histórico de valor de mercado (no usado en esta primera versión, se deja preparado para el futuro) |

**Cobertura:** cubre más de 50.000 jugadores y las principales competiciones europeas, además
de confederaciones y selecciones nacionales.

**Actualización y estabilidad:** el dataset se actualizaba semanalmente de forma automatizada,
pero **la actualización está pausada desde mediados de julio de 2026** sin fecha prevista de
reanudación. Los datos publicados hasta esa fecha (`appearances` hasta 2025-06-28, `player_valuations`
hasta 2025-06-12) siguen disponibles y son los que se han usado en este proyecto. Para el alcance
de este TFM esto no supone un problema, ya que no se requieren datos en tiempo real.

**Alternativa si la fuente dejara de estar disponible:** el propio README del proyecto indica
que todo lo publicado permanece accesible como snapshot descargable (fichero DuckDB o CSVs
comprimidos en un bucket público), por lo que el riesgo de pérdida total de acceso es bajo.
Como alternativa de fuente completamente distinta, podría recurrirse a **FBref** (estadísticas
de rendimiento, vía scraping o datasets ya recopilados en Kaggle) para el rendimiento, aunque
no incluye valor de mercado, que habría que seguir obteniendo de Transfermarkt.

---

## 3. Uso, privacidad y datos personales

**Licencia:** el dataset se publica bajo licencia **CC0-1.0** (dominio público), por lo que no
existen restricciones de uso para un proyecto académico como este.

**Datos personales:** las tres tablas utilizadas contienen únicamente información pública y
profesional de futbolistas (nombre, nacionalidad, club, estadísticas de rendimiento, valor de
mercado estimado por el mercado de fichajes). No se trata de datos personales sensibles, y toda
la información es equivalente a la que cualquier medio deportivo publica abiertamente.

**Minimización aplicada:** de las 26 columnas originales de `players.csv` solo se han conservado
las estrictamente necesarias para el caso de uso (posición, edad, club, valor de mercado), 
descartando columnas como `agent_name`, `image_url`, `contract_expiration_date` o `url`, que no
aportan valor al producto y no tiene sentido conservar.

---

## 4. Del dato bruto al dato utilizable

### Bronze / Raw
Los tres ficheros CSV originales, descargados tal cual desde la fuente, sin ninguna modificación.
Dado su tamaño (hasta 190 MB en el caso de `appearances.csv`), en el repositorio solo se incluye
una muestra de 100 filas de cada uno en `data/samples/`, junto con la instrucción de descarga
completa indicada en el apartado 2.

### Silver
Transformaciones aplicadas (ver `src/build_gold_dataset.py`):

- **`players_silver`**: se filtran jugadores con `last_season >= 2024` (activos recientemente),
  se descarta la categoría de posición inválida `'Missing'` y los jugadores sin valor de mercado
  (no se puede calcular la métrica objetivo sin él). Se calcula la `age` a partir de la fecha de
  nacimiento y se seleccionan solo las columnas relevantes para el producto.
- **`appearances_silver`**: se filtran los partidos de la temporada 2024/2025 y se agregan por
  jugador (suma de minutos, goles, asistencias, tarjetas, y número de partidos).

### Gold
**`gold_players.csv`** — una fila por jugador activo con datos suficientes de la última
temporada. Columnas principales:

| Columna | Significado |
|---|---|
| `player_id`, `name`, `position`, `sub_position`, `age` | Identificación y perfil |
| `current_club_name`, `competition_id` | Contexto del jugador |
| `matches_played`, `minutes_played`, `goals`, `assists` | Rendimiento agregado de la temporada |
| `goals_per_90`, `assists_per_90` | Rendimiento normalizado por tiempo jugado |
| `market_value_in_eur` | Valor de mercado actual |
| `performance_score` | Score de rendimiento ponderado según la posición |
| `value_per_performance_m` | **Métrica clave del producto**: valor de mercado (en millones de €) por punto de rendimiento. Cuanto más bajo, mejor relación rendimiento/precio |

Esta tabla (5.136 filas tras los filtros) es la que consumirá la siguiente fase (ranking /
modelo de detección de infravalorados), ordenada ya de mejor a peor relación rendimiento/precio.

---

## 5. Riesgos y limitaciones

- **Sesgo hacia ligas/jugadores de bajo valor:** el ratio `value_per_performance_m` tiende a
  destacar jugadores con valores de mercado muy bajos (el mínimo registrado por Transfermarkt,
  25.000€) de ligas secundarias, simplemente porque el denominador económico es pequeño. Esto
  puede no reflejar una oportunidad de fichaje realista para un club con mayor presupuesto;
  habrá que normalizar o segmentar por rango de presupuesto en la siguiente fase.
- **Dato que falta:** no se dispone de ninguna métrica de rendimiento avanzada (xG, duelos,
  progresión de balón) ni de datos físicos (lesiones, carga de minutos reciente), lo que limita
  el `performance_score` a una aproximación basada solo en goles y asistencias.
- **Actualización pausada de la fuente:** como se ha explicado, la fuente no se actualiza desde
  julio de 2026; si el producto evolucionase a producción, habría que planificar una fuente de
  datos activa o un proceso propio de scraping.
- **Calidad desigual entre competiciones:** ligas con menos seguimiento mediático pueden tener
  estadísticas de `appearances` menos fiables o completas que las grandes ligas europeas.
- **Umbral de minutos arbitrario:** se ha fijado un mínimo de 450 minutos jugados para evitar
  ratios `/90` poco fiables con muestras muy pequeñas; este umbral es una decisión de diseño
  que convendrá revisar con más detalle en la fase de modelado.
