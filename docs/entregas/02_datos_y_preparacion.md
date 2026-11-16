# Entrega 2 - Datos y preparación (v2, revisada)

## Producto: Football Intelligence — motor de jugadores infravalorados

Dada una posición y un presupuesto, el sistema debe devolver una lista corta de jugadores cuyo
valor de mercado parece inferior al que corresponde a su rendimiento.

### Cambios respecto a la primera versión (feedback recibido)

| Observación | Corrección |
|---|---|
| La edad dependía del día de ejecución y la valoración no estaba fechada | Cada temporada tiene una **fecha de referencia fija (30 de junio de su año de cierre)**. Edad y valoración se calculan a esa fecha. La valoración se fecha en `valuation_date` (última valoración ≤ fecha de referencia, con antigüedad máxima de 365 días; mediana real: 26 días) |
| El score penalizaba a los porteros y saturaba a partir de 2.500 minutos | Se **acota el alcance a Attack y Midfield**. Con goles/asistencias/tarjetas no hay información para valorar a porteros ni defensas. Se elimina el score manual: el rendimiento se resolverá con un modelo (entrega 3) |
| Faltaban controles antes de guardar el Gold | El pipeline ejecuta **12 controles de calidad y aborta sin guardar** si alguno falla (claves, nulos, valores, fechas, rangos) |
| *(Errata propia)* El documento anterior indicaba que los datos acababan en 2025 | Los datos llegan hasta **junio de 2026** (`appearances` hasta 2026-06-28, `player_valuations` hasta 2026-06-12). Esto permite usar 5 temporadas completas (2021/22–2025/26) |

---

## 1. Qué datos necesita el producto

**Observación:** un jugador en una temporada (clave `player_id` + `season`), con su rendimiento
agregado y su valor de mercado a la fecha de referencia de esa temporada.

**Imprescindibles:** posición y sub-posición, edad, liga doméstica, minutos/partidos/goles/asistencias/tarjetas,
y valor de mercado fechado.

**Deseables (fuera de esta versión):** métricas de eventos (xG, duelos, pases progresivos),
lesiones, contrato y potencial.

**Granularidad e histórico:** rendimiento agregado por temporada (de partido a temporada) y 5
temporadas de histórico. Se necesitan varias para validar con separación temporal en la entrega 3.

---

## 2. Fuentes reales y viabilidad

**Fuente:** dataset público *Transfermarkt* de David Cariboo
([GitHub](https://github.com/dcaribou/transfermarkt-datasets) ·
[Kaggle](https://www.kaggle.com/datasets/davidcariboo/player-scores)), descarga directa de CSV, sin
API key. Se usan 3 de las 12 tablas:

| Tabla | Filas | Uso |
|---|---|---|
| `players.csv` | 50.149 | Perfil estático: nombre, posición, fecha de nacimiento |
| `appearances.csv` | ~1.894.000 | Rendimiento por partido (se agrega por jugador-temporada) |
| `player_valuations.csv` | ~656.000 | Histórico fechado de valor de mercado (valoración a la fecha de referencia) |

**Cobertura:** las principales ligas europeas de primera división y algunas de otros continentes;
jugadores de 2012 a 2026. **Actualización:** la actualización automática está pausada desde
mediados de julio de 2026 sin fecha de reanudación; lo publicado hasta entonces sigue disponible y
cubre las 5 temporadas usadas. **Alternativa si la fuente desapareciera:** el dataset se publica
como snapshot descargable; para rendimiento, FBref (scraping o datasets de Kaggle), aunque el valor
de mercado habría que seguir obteniéndolo de Transfermarkt.

---

## 3. Uso, privacidad y datos personales

**Licencia:** CC0-1.0 (dominio público), sin restricciones para un proyecto académico.

**Datos personales:** únicamente información profesional y pública de futbolistas (nombre,
posición, fecha de nacimiento, estadísticas y valor de mercado estimado).

**Minimización:** del perfil de jugador solo se conservan 5 columnas (`player_id`, `name`,
`position`, `sub_position`, `date_of_birth`). La fecha de nacimiento se usa únicamente para calcular la
edad y **no pasa al Gold**. Se descartan agente, imagen, URL, contrato, nacionalidad, club actual y valor máximo histórico.

---

## 4. Del dato bruto al dato utilizable

Código: [`src/build_gold_dataset.py`](../../src/build_gold_dataset.py)
(`python src/build_gold_dataset.py --bronze data/bronze`).

**Bronze / Raw:** los 3 CSV originales sin modificar en `data/bronze/` (no versionados por su tamaño,
hasta 190 MB). En el repositorio se incluyen muestras de 100 filas en `data/samples/`.

**Silver:**

- `players_silver.csv`: jugadores de Attack y Midfield con fecha de nacimiento (27.749 de 50.149).
- `player_season_performance_silver.csv`: agregado por jugador-temporada (partidos, minutos,
  goles, asistencias, tarjetas) y liga doméstica principal (la más frecuente entre sus partidos
  de liga, distinguiéndola de copas y competiciones europeas).

**Gold:** `data/gold/gold_player_seasons.csv` — **13.946 filas, una por jugador-temporada.**

| Paso del pipeline | Filas |
|---|---|
| Jugador-temporadas en Silver | 37.159 |
| En alcance de posición (Attack/Midfield) | 21.611 |
| Con liga doméstica identificable | 20.612 |
| Con ≥ 450 minutos (~5 partidos completos) | 14.126 |
| Con valoración vigente (≤ 365 días antes de la fecha de referencia) | 13.946 |
| Valor > 0 y edad plausible (15–45) | 13.946 |

Filas por temporada: 2021/22 → 2.595 · 2022/23 → 2.808 · 2023/24 → 2.832 · 2024/25 → 2.747 · 2025/26 → 2.964.

| Columna | Significado |
|---|---|
| `player_id`, `name`, `season` | Identificación (`season` = año de inicio; 2025 = 2025/26) |
| `reference_date` | 30 de junio del año de cierre de la temporada |
| `position`, `sub_position`, `competition_id` | Perfil y liga doméstica |
| `age` | Edad en años a `reference_date` |
| `matches_played`, `minutes_played`, `goals`, `assists`, `yellow_cards`, `red_cards` | Rendimiento de la temporada |
| `goals_per_90`, `assists_per_90`, `yellow_per_90` | Rendimiento normalizado por 90 minutos |
| `valuation_date`, `market_value_in_eur` | Última valoración ≤ `reference_date` y su fecha |
| `valuation_next_date`, `market_value_next_year_eur` | **Solo para backtesting** (valoración un año después). Nunca debe usarse como variable de entrada |

**Controles de calidad (el Gold no se guarda si alguno falla):** clave única; sin nulos en campos
obligatorios; valor de mercado > 0; edad plausible; minutos ≥ umbral; goles/asistencias ≥ 0;
partidos > 0; posiciones dentro del alcance; temporadas válidas; valoración fechada ≤ fecha de
referencia; fecha de referencia coherente con la temporada; ratios por 90 finitos. El informe de
cada ejecución queda en `data/gold/gold_build_report.json`.

---

## 5. Riesgos y limitaciones

- **Valor de mercado ≠ precio de traspaso:** es una estimación colectiva de Transfermarkt, que
  además puede lastrar la evaluación del modelo.
- **Rendimiento pobre:** solo goles, asistencias y tarjetas. Por eso se excluyen porteros y defensas, y
  los mediocentros defensivos quedarán mal medidos. Faltan métricas de eventos (xG, duelos).
- **Valores mínimos:** muchos jugadores tienen el valor mínimo de Transfermarkt (25.000 €), lo que
  distorsiona cualquier ratio rendimiento/valor; por eso en la entrega 3 se modela el valor en escala logarítmica.
- **Cobertura desigual por liga:** las ligas con pocos datos se agrupan o se excluyen del producto.
- **Fuente congelada:** la actualización está pausada desde julio de 2026. Para producción haría
  falta una fuente activa o un proceso propio de actualización.
