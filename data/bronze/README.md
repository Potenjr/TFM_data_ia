# Bronze (datos originales, no versionados)

Esta carpeta debe contener los tres CSV originales de Transfermarkt:

| Fichero | Contenido |
|---|---|
| `players.csv` | Perfil de jugadores |
| `appearances.csv` | Rendimiento por partido |
| `player_valuations.csv` | Histórico de valores de mercado |

Descarga (CC0-1.0): <https://github.com/dcaribou/transfermarkt-datasets> o
<https://www.kaggle.com/datasets/davidcariboo/player-scores>.

No se versionan porque ocupan ~190 MB. Una muestra de 100 filas de cada fichero
está en `data/samples/` y el Gold ya generado está en `data/gold/`, así que la
app y el entrenamiento funcionan sin descargar Bronze.

Ver `data/README.md` para el flujo completo y `docs/reproducibility.md` para
reconstruir el entorno desde cero.
