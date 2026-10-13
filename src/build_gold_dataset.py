"""
Football Intelligence - Motor de jugadores infravalorados
Pipeline de datos: Bronze -> Silver -> Gold

Entrada (Bronze): players.csv, appearances.csv, player_valuations.csv
                   (dataset público Transfermarkt - David Cariboo, Kaggle, licencia CC0-1.0)
Salida (Gold):     gold_players.csv
                    1 fila = 1 jugador activo, con su rendimiento de la última
                    temporada completa y su relación rendimiento/valor de mercado.

Uso:
    python src/build_gold_dataset.py
"""

import pandas as pd
from pathlib import Path
from datetime import datetime

BRONZE_DIR = Path("data/bronze")
SILVER_DIR = Path("data/silver")
GOLD_DIR = Path("data/gold")

# Última temporada completa a considerar para el rendimiento reciente.
# Se define como el rango de fechas de la temporada 2024/2025 europea.
SEASON_START = "2024-07-01"
SEASON_END = "2025-06-30"

# Pesos simples para construir un score de rendimiento comparable entre posiciones.
# Un portero prácticamente no suma goles/asistencias, por lo que su score
# se basa casi por completo en la participación (minutos jugados).
POSITION_WEIGHTS = {
    "Attack":     {"goals": 1.0, "assists": 0.7},
    "Midfield":   {"goals": 0.8, "assists": 1.0},
    "Defender":   {"goals": 0.6, "assists": 0.6},
    "Goalkeeper": {"goals": 0.0, "assists": 0.0},
}


def load_bronze():
    players = pd.read_csv(BRONZE_DIR / "players.csv")
    appearances = pd.read_csv(BRONZE_DIR / "appearances.csv")
    valuations = pd.read_csv(BRONZE_DIR / "player_valuations.csv")
    return players, appearances, valuations


def build_silver_players(players: pd.DataFrame) -> pd.DataFrame:
    """Limpieza de la tabla de jugadores: tipos, nulos, columnas relevantes."""
    df = players.copy()

    # Tipos
    df["date_of_birth"] = pd.to_datetime(df["date_of_birth"], errors="coerce")

    # Nos quedamos solo con jugadores "activos" recientemente: última temporada
    # registrada en Transfermarkt es 2024 o 2025 (evita arrastrar retirados).
    df = df[df["last_season"] >= 2024]

    # Descartamos la categoría de posición inválida 'Missing'
    df = df[df["position"] != "Missing"]

    # Descartamos jugadores sin valor de mercado: sin esta variable no se
    # puede calcular la métrica de infravaloración, que es el objetivo del producto.
    df = df[df["market_value_in_eur"].notna()]

    # Calculamos edad a partir de la fecha de nacimiento
    today = pd.Timestamp(datetime.now().date())
    df["age"] = ((today - df["date_of_birth"]).dt.days / 365.25).round(1)

    cols = [
        "player_id", "name", "position", "sub_position", "age",
        "current_club_name", "current_club_domestic_competition_id",
        "market_value_in_eur", "highest_market_value_in_eur",
    ]
    df = df[cols].rename(columns={
        "current_club_domestic_competition_id": "competition_id"
    })

    return df.reset_index(drop=True)


def build_silver_appearances(appearances: pd.DataFrame) -> pd.DataFrame:
    """Filtra a la última temporada y agrega el rendimiento por jugador."""
    df = appearances.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    mask = (df["date"] >= SEASON_START) & (df["date"] <= SEASON_END)
    df = df.loc[mask]

    agg = df.groupby("player_id").agg(
        matches_played=("appearance_id", "count"),
        minutes_played=("minutes_played", "sum"),
        goals=("goals", "sum"),
        assists=("assists", "sum"),
        yellow_cards=("yellow_cards", "sum"),
        red_cards=("red_cards", "sum"),
    ).reset_index()

    return agg


def build_gold(players_silver: pd.DataFrame, appearances_silver: pd.DataFrame) -> pd.DataFrame:
    """Une jugadores + rendimiento y calcula las métricas del producto."""
    df = players_silver.merge(appearances_silver, on="player_id", how="inner")

    # Filtramos jugadores con muy poca muestra (ruido estadístico en el ratio /90)
    df = df[df["minutes_played"] >= 450]  # al menos ~5 partidos completos

    df["goals_per_90"] = df["goals"] / (df["minutes_played"] / 90)
    df["assists_per_90"] = df["assists"] / (df["minutes_played"] / 90)

    def performance_score(row):
        weights = POSITION_WEIGHTS.get(row["position"], {"goals": 0.5, "assists": 0.5})
        base = row["goals_per_90"] * weights["goals"] + row["assists_per_90"] * weights["assists"]
        # Pequeño componente de participación: recompensa a quienes juegan más minutos,
        # para no premiar en exceso a jugadores con muy pocos partidos pero muy buena racha.
        participation = min(row["minutes_played"] / 2500, 1.0)
        return round(base * 0.8 + participation * 0.2, 4)

    df["performance_score"] = df.apply(performance_score, axis=1)

    # Evitamos score 0 para no dividir por cero en el ratio
    df["performance_score"] = df["performance_score"].clip(lower=0.01)

    # Métrica clave del producto: cuanto más BAJO, mejor relación rendimiento/precio
    # (expresado en millones de euros por punto de rendimiento).
    df["value_per_performance_m"] = (df["market_value_in_eur"] / 1_000_000) / df["performance_score"]

    cols = [
        "player_id", "name", "position", "sub_position", "age",
        "current_club_name", "competition_id",
        "matches_played", "minutes_played", "goals", "assists",
        "goals_per_90", "assists_per_90",
        "market_value_in_eur", "performance_score", "value_per_performance_m",
    ]
    df = df[cols].sort_values("value_per_performance_m").reset_index(drop=True)
    return df


def main():
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    GOLD_DIR.mkdir(parents=True, exist_ok=True)

    print("Cargando datos Bronze...")
    players, appearances, valuations = load_bronze()

    print("Construyendo Silver...")
    players_silver = build_silver_players(players)
    appearances_silver = build_silver_appearances(appearances)

    players_silver.to_csv(SILVER_DIR / "players_silver.csv", index=False)
    appearances_silver.to_csv(SILVER_DIR / "appearances_silver.csv", index=False)
    print(f"  players_silver:     {len(players_silver):,} filas")
    print(f"  appearances_silver: {len(appearances_silver):,} filas")

    print("Construyendo Gold...")
    gold = build_gold(players_silver, appearances_silver)
    gold.to_csv(GOLD_DIR / "gold_players.csv", index=False)
    print(f"  gold_players: {len(gold):,} filas")

    print("\nTop 10 jugadores con mejor relación rendimiento/precio:")
    print(gold.head(10)[["name", "position", "current_club_name", "market_value_in_eur", "performance_score", "value_per_performance_m"]])


if __name__ == "__main__":
    main()
