# Entrega 4 - Diseño del frontal y experiencia de usuario

**Producto:** Football Intelligence — motor de jugadores infravalorados
**Mockup:** [`docs/img/mockup_frontal.png`](../img/mockup_frontal.png) · fuente editable: [`docs/mockup/frontal_mvp.html`](../mockup/frontal_mvp.html)

---

## 1. Utilidad y valor del producto

**Usuario:** director deportivo u ojeador de un club con presupuesto limitado, que no puede ver jugar
a miles de futbolistas.

**Problema:** decidir **a quién ir a ver** antes de dedicar horas de scouting. El modelo de la
entrega 3 estima el valor que corresponde a un jugador según su rendimiento, edad, posición y liga;
si supera su valor actual, es candidato a revisar.

**Qué es y qué no es:** una lista de cribado, no una valoración ni una recomendación de fichaje. El
error típico del modelo ronda el 45 %, y el diseño parte de esa idea.

**Funcionalidades esenciales del MVP**

1. Filtrar por posición, presupuesto, minutos mínimos, edad y liga.
2. Ver una lista corta de candidatos con su valor actual, su valor estimado y la fuerza de la señal.
3. Abrir el detalle de un jugador con comprobaciones antes de decidir.
4. Exportar la lista para llevarla a la reunión de scouting.

**Qué podrá decidir:** a qué 3–5 jugadores de su presupuesto dedicar una sesión de visionado.

---

## 2. Flujo de usuario

1. **Entra y elige lo que necesita:** posición (obligatoria) y presupuesto máximo (obligatorio).
   Minutos, edad y liga llevan valores por defecto razonables (900 minutos, hasta 35 años, todas
   las ligas) y se pueden ajustar.
2. **Pulsa "Buscar candidatos".**
3. **Recibe la lista:** los 5 jugadores con señal más fuerte dentro de esos filtros, con el
   número total de jugadores que los cumplen.
4. **Selecciona uno:** el panel lateral muestra sus minutos, su aportación y qué cautelas aplican.
5. **Actúa:** exportar la lista (única acción incluida en el MVP) o, en versiones futuras, añadirlo a un seguimiento y pedir jugadores parecidos.
6. **Ajusta y repite:** cambia presupuesto o posición y la lista se actualiza.

Tras dos decisiones (posición y presupuesto) y un clic se obtiene un resultado útil.

---

## 3. Diseño del frontal

![Mockup de la pantalla principal](../img/mockup_frontal.png)

La pantalla principal tiene tres zonas, de izquierda a derecha en el orden del flujo:

| Zona | Contenido |
|---|---|
| **Qué necesitas** (izquierda) | Posición, presupuesto, minutos, edad y liga, y el botón de búsqueda |
| **Candidatos** (centro) | Aviso de uso, y por jugador: perfil, minutos y aportación, **barra de valor** y señal |
| **Detalle** (derecha) | Comprobaciones del jugador seleccionado y acciones |

Los datos del mockup no son inventados: son los 5 primeros resultados reales de
`python src/recommend.py --position Attack --budget 3000000 --min-minutes 1500 --max-age 30`
sobre el ranking de la entrega 3 (154 jugadores cumplen esos filtros).

---

## 4. Experiencia de usuario

**Claridad.** La pantalla responde una sola pregunta, "¿a quién voy a ver?". Los filtros están a la
izquierda, el resultado en el centro y el detalle a la derecha. Solo la posición y el presupuesto
son obligatorios.

**La barra de valor.** Es el elemento central. En vez de mostrar el score del modelo (un
logaritmo difícil de interpretar) o una tabla de cifras, cada fila dibuja en una **misma escala de 0
a 10 M€** el valor actual (punto), el valor estimado (marca verde) y un **rango orientativo de
±45 %** (banda). Así se comparan jugadores de un vistazo y, además, la incertidumbre queda a la
vista en lugar de esconderse en una nota. Si la banda queda lejos del punto, la diferencia supera el
error típico del modelo.

**Lenguaje.** Se usa "señal alta/media/baja" y "candidatos para ir a ver", no "infravalorado" ni
"recomendado". El texto evita prometer más de lo que el modelo ofrece.

**Controles.** Selector de dos opciones para la posición, deslizadores con el valor visible para las
cifras y etiquetas para la liga. Son pocos controles y se entienden sin explicación.

**Resultados inciertos y cautelas** (los principales aprendizajes de la entrega 3, convertidos en
diseño):

| Situación | Cómo se gestiona |
|---|---|
| **Siempre** | Aviso ámbar fijo sobre la lista: es para decidir a quién ver jugar, no una valoración |
| **Pocos minutos** | Comprobación visible en el detalle (minutos y partidos equivalentes). Por debajo de 900 min aparece una advertencia de muestra pequeña |
| **Qué aporta el jugador** | Goles, asistencias y ratio por 90 minutos junto al nombre, para no fiarse solo de la señal |
| **Jugador veterano (33 o más años)** | Advertencia: aparecen veteranos con valor mínimo y conviene revisar su rendimiento reciente |
| **Lo que el modelo no ve** | Cautela fija en el detalle: juego sin balón, potencial y lesiones. Solo usa goles, asistencias y tarjetas |
| **Error del modelo según liga** | Cautela en el detalle: el modelo ya tiene en cuenta posición y liga, pero su error cambia de una a otra (subestima la liga belga y sobrestima la turca, por ejemplo) |
| **Ningún resultado** | Mensaje que indica qué filtro relajar ("Ningún delantero cumple estos filtros. Prueba a subir el presupuesto o a bajar los minutos mínimos") |
| **Menos de 5 resultados** | Se muestran todos y se dice cuántos hay, sin rellenar la lista |
| **Posiciones no cubiertas** | Porteros y defensas no se ofrecen en el selector, y la cabecera indica que solo hay delanteros y centrocampistas |

**Accesibilidad básica.** La señal se expresa con texto ("Alta") y no solo con color; los valores
numéricos acompañan a cada marca de la barra.

---

## 5. Continuidad hacia el MVP final

**Se implementará para el 9 de diciembre**

- Filtros de posición, presupuesto, minutos, edad y liga.
- Lista de candidatos con barra de valor y señal.
- Panel de detalle con las comprobaciones de minutos y aportación, y las cautelas.
- Exportación de la lista a CSV.

**Mejoras futuras**

- "Ver jugadores parecidos" y lista de seguimiento persistente (aparecen en el mockup para
  mostrar el flujo completo, pero no entran en el MVP).
- Búsqueda en lenguaje natural con IA generativa, planteada en la entrega 1.
- Comparador visual entre jugadores y modelos para defensas y porteros.
- Nombre del club: el ranking actual solo incluye la liga, y habría que añadir el club al Gold.

**Conexión con los datos y el modelo.** El frontal consumirá directamente la salida de la entrega 3,
`results/ranking_infravalorados_2025_26.csv`, ya calculada (el modelo no se despliega en línea) y
filtrada con la lógica de `src/recommend.py`.

| Elemento de la interfaz | Origen |
|---|---|
| Filtros posición, presupuesto, minutos, edad, liga | `position`, `market_value_in_eur`, `minutes_played`, `age`, `competition_id` |
| Nombre y perfil | `name`, `sub_position`, `age` |
| Minutos y aportación | `minutes_played`, `goals`, `assists` (el ratio por 90 se calcula en la interfaz) |
| Barra de valor | `market_value_in_eur` (punto), `predicted_value_eur` (marca) y la banda ±45 % (constante derivada del error porcentual mediano de la entrega 3, 45,4 %) |
| Señal | `signal_strength` |
| Orden de la lista | `undervaluation_score` (no se muestra al usuario) |

**Tecnología propuesta:** una aplicación en Streamlit, a confirmar. Es Python, lee el CSV sin
necesidad de un servidor propio y permite reutilizar `recommend()` tal cual, lo que reduce el
riesgo para el plazo de entrega.
