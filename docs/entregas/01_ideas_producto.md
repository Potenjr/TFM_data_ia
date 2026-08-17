# Entrega 1 - Propuesta inicial de ideas de producto

## Idea 1 - Football Intelligence: plataforma de scouting inteligente

### Nombre provisional del proyecto
Football Intelligence — plataforma de apoyo al scouting futbolístico basada en Data Science, Machine Learning e IA Generativa.

### Problema que resuelve
- Identificar jugadores adecuados para las necesidades de un club (posición, edad, presupuesto, estilo de juego) es hoy un proceso mayormente manual de scouting.
- No existe una forma sencilla de comparar de forma objetiva el rendimiento de un jugador frente a su valor de mercado.
- Los clubes con menos recursos no tienen departamentos de análisis capaces de rastrear todas las ligas en busca de talento.
- No es un simple ejercicio técnico: soluciona un problema real de toma de decisiones deportivas y económicas (fichajes).

### Motivación para realizar el proyecto
- Relevancia profesional y técnica: combina ML predictivo, sistemas de recomendación e IA Generativa, cubriendo varias competencias del máster.
- Interés personal en el mundo del fútbol.
- Utilidad potencial clara para un colectivo concreto: directores deportivos y ojeadores de clubes con recursos limitados.
- Existen datos públicos suficientes (estadísticas de rendimiento y valor de mercado vía Transfermarkt/FBref/Kaggle) para abordar una primera versión del proyecto.

### A quién impacta
Directores deportivos y ojeadores (scouts) de clubes pequeños/medianos que no cuentan con departamento analítico propio, y que necesitan identificar fichajes con buena relación rendimiento/precio. De forma secundaria, también aficionados de fantasy football o Football Manager interesados en descubrir talento.

### Por qué tiene valor
- Ahorra tiempo de scouting manual al automatizar una primera criba de candidatos.
- Detecta jugadores infravalorados respecto a su rendimiento real, ampliando el radar a ligas menos seguidas.
- Mejora la toma de decisiones de fichaje con criterios objetivos y explicables.
- Democratiza el acceso a herramientas de análisis avanzado para clubes sin grandes recursos.

*(Nota: la arquitectura completa, el motor de IA Generativa y el desarrollo de la interfaz se detallarán en fases posteriores del proyecto; en esta entrega se plantea como idea inicial centrada en el problema y su valor.)*

---

## Idea 2 - Predicción de riesgo de lesión en futbolistas

### Nombre provisional del proyecto
Predicción de riesgo de lesión muscular/articular en jugadores de fútbol profesional.

### Problema que resuelve
- Los cuerpos técnicos deciden minutos de juego, rotaciones y cargas de entrenamiento en gran parte a criterio del preparador físico/fisioterapeuta, sin un indicador cuantitativo de riesgo por jugador.
- La acumulación de carga física (partidos seguidos sin descanso, minutos totales, edad, historial previo de lesiones) es un factor de riesgo conocido, pero rara vez se traduce en un score objetivo y accesible.
- No es un ejercicio puramente técnico: tiene impacto económico y deportivo directo (bajas de jugadores clave en momentos críticos de temporada).

### Motivación para realizar el proyecto
- Alto interés profesional: la "sports science" y el análisis de carga física son un área en auge dentro del fútbol de élite.
- Relevancia también sanitaria (prevención), conectando con el ámbito de salud.
- Existen datos públicos parciales para aproximar el problema: calendario de partidos y minutos jugados (Transfermarkt, FBref), aunque el histórico específico de lesiones es más limitado y habrá que evaluar su viabilidad exacta en la Entrega 2.
- Buen ejercicio de clasificación binaria (riesgo alto/bajo) con variables de carga acumulada, un enfoque distinto al de resultados o scouting.

### A quién impacta
Cuerpos técnicos y preparadores físicos que gestionan la planificación de minutos y rotaciones; indirectamente, los propios jugadores (que evitan sobrecarga) y los clubes, que reducen pérdidas económicas y deportivas asociadas a bajas prolongadas.

### Por qué tiene valor
- Apoya decisiones de rotación y descanso con un indicador objetivo, no solo intuición del cuerpo técnico.
- Contribuye a la prevención de lesiones, alargando la disponibilidad de jugadores clave.
- Reduce el impacto económico de bajas prolongadas (salarios "perdidos", rendimiento del equipo).
- Complementa bien la idea de Football Intelligence: ambas podrían integrarse a futuro como módulos de una misma plataforma de análisis de jugadores.

---

## Idea 3 - Predicción de resultados de partidos (1X2)

### Nombre provisional del proyecto
Predicción de resultados de partidos de fútbol (victoria/empate/derrota).

### Problema que resuelve
- Estimar la probabilidad de resultado de un partido a partir del historial de ambos equipos (goles a favor/en contra, forma reciente, resultados directos), en lugar de basarse en intuición.
- Hoy ese tipo de estimaciones suelen quedar reservadas a las casas de apuestas o a análisis muy superficiales en medios.
- No es un ejercicio puramente técnico: sirve como base objetiva para previas deportivas y análisis de rendimiento de equipos.

### Motivación para realizar el proyecto
- Datos muy accesibles y ya estructurados en CSV: football-data.co.uk, con históricos completos de las principales ligas europeas, sin necesidad de scraping.
- Problema de clasificación multiclase (victoria local/empate/victoria visitante) muy documentado en la literatura de sports analytics — ideal como primer modelo predictivo "clásico" del máster.
- Complementa bien las otras dos ideas: comparte fuente de datos con la de Football Intelligence (estadísticas de equipos/jugadores).

### A quién impacta
Aficionados y analistas deportivos, medios que elaboran previas de partidos, peñas y quinielas.

### Por qué tiene valor
- Aporta una estimación objetiva y reproducible frente al criterio subjetivo.
- Sirve de base para contenido informativo (previas, análisis) o como punto de comparación frente a las cuotas del mercado de apuestas.
- Modelo relativamente rápido de construir y validar, con margen para iterar (añadir variables como lesiones, clima, etc.) en entregas posteriores.

---

## Conclusión

Las tres ideas propuestas giran en torno al fútbol, un ámbito de interés personal, pero cubren enfoques de Machine Learning distintos y complementarios:

1. **Football Intelligence** aborda un problema de recomendación/scouting apoyado en IA Generativa.
2. **Predicción de riesgo de lesión** aborda un problema de clasificación binaria centrado en la prevención y la carga física.
3. **Predicción de resultados de partidos** aborda un problema de clasificación multiclase clásico, con datos de acceso inmediato.

Las tres son razonablemente abordables dentro del contexto del curso, cuentan con fuentes de datos públicas identificadas (football-data.co.uk, Transfermarkt, FBref/Kaggle) y podrían, en conjunto, dar lugar a distintas líneas de desarrollo dentro de un mismo dominio de aplicación. De las tres, **Football Intelligence** es la que actualmente genera más interés como posible línea principal a desarrollar en las siguientes entregas, dado su mayor alcance como producto y su capacidad de integrar las otras dos ideas como módulos futuros.
