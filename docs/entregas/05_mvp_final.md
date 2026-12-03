# Proyecto final - MVP funcional

**Football Intelligence** — herramienta de cribado que, dada una posición y un presupuesto, propone
una lista corta de jugadores a los que merece la pena ir a ver.

![Aplicación en funcionamiento](../img/app_mvp.png)

## 1. Qué es y cómo ejecutarlo

```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py        # abre la aplicación en el navegador
pytest -q                                 # 5 pruebas del ranking y de los filtros
```

La aplicación lee `results/ranking_infravalorados_2025_26.csv` (ya incluido en el repositorio), por lo que
funciona sin descargar los datos originales.

## 2. Arquitectura de extremo a extremo

```
Transfermarkt (CSV)          src/build_gold_dataset.py        src/train_models.py          app/streamlit_app.py
 players, appearances,  -->  Bronze -> Silver -> Gold   -->   modelo HGB + backtest  -->   filtros, lista, detalle,
 player_valuations           (12 controles de calidad)        ranking 2025/26 (CSV)        exportación a CSV
                                                                                           (usa src/recommend.py)
```

Cada fase usa como entrada la salida de la anterior, y todas se pueden reproducir con los comandos de
[`README.md`](../../README.md). El modelo no se despliega en línea: se calcula el ranking una vez y la
aplicación lo consulta, lo que la hace rápida y sin servidor propio.

## 3. Del diseño (entrega 4) al MVP

| Prometido en la entrega 4 | Estado |
|---|---|
| Filtros de posición, presupuesto, minutos, edad y liga | Implementado |
| Lista de candidatos con barra de valor y señal | Implementado |
| Panel de detalle con comprobaciones (minutos, aportación) y cautelas | Implementado, con avisos de pocos minutos (< 900) y de veteranos (≥ 33 años) |
| Mensajes de "sin resultados" y "pocos resultados" | Implementado: indica qué filtro relajar y cuántos jugadores recuperaría |
| Exportación a CSV | Implementado |
| Ver jugadores parecidos, lista de seguimiento, club, búsqueda con IA generativa | Fuera del MVP (mejoras futuras) |

**Dos cambios respecto al mockup, decididos al probar con datos reales:**

- **Escala logarítmica en la barra de valor.** El mockup usaba una escala lineal de 0 a 10 M€, pero con
  datos reales los valores estimados van de 0,7 a 21 M€ dentro de una misma lista, y los jugadores baratos
  quedaban reducidos a una raya. En escala logarítmica todas las filas se leen y la banda de ±45 % mide
  siempre lo mismo, que es lo que expresa un error relativo.
- **Control "candidatos a mostrar" (3 a 10).** Permite ver más allá de los 5 primeros sin saturar la pantalla.

## 4. Qué demuestran los resultados (y qué no)

- **Mejora real sobre la referencia:** el modelo reduce un 37 % el error frente al mejor baseline sin ML
  (MAE log 0,927 → 0,587 en test, temporada 2024/25 nunca vista).
- **Señal con utilidad comprobada, pero moderada:** los jugadores que marcó como infravalorados en 2024/25
  evolucionaron mejor un año después que el resto (diferencia ≈ +0,13 en escala logarítmica, intervalo de confianza
  95 % de 0,07 a 0,21 dentro de cada tramo de valor).
- **Límites que condicionan el uso:** el error típico ronda el 45 %; el score no ordena con finura entre
  posiciones cercanas (correlación de 0,09 con la variación posterior); el modelo solo ve goles, asistencias y
  tarjetas; y sobrestima a los jugadores baratos. Por eso la herramienta se presenta como **cribado** y la
  interfaz muestra siempre el rango de incertidumbre, los minutos y las cautelas.

## 5. Calidad y reproducibilidad

- **12 controles de calidad** del Gold: el pipeline no guarda el dataset si alguno falla.
- **Sin fuga de información:** el valor de mercado no entra como variable del modelo (comprobado con un `assert`),
  la validación es temporal y la selección del modelo se hizo solo con el entrenamiento.
- **5 pruebas automáticas** del ranking y de los filtros (`tests/test_recommend.py`).
- Semilla fija y dependencias en `requirements.txt`. Los resultados se reprodujeron con los mismos números
  en una segunda máquina.

## 6. Mejoras futuras

Métricas de eventos (StatsBomb/FBref), modelos para defensas y porteros, nombre del club en el Gold,
jugadores parecidos, seguimiento persistente, búsqueda en lenguaje natural con IA generativa (planteada en la
entrega 1) y actualización periódica de los datos con una fuente activa.
