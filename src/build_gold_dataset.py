"""
Football Intelligence - Pipeline de datos Bronze -> Silver -> Gold (v2)

Entrada (Bronze): players.csv, appearances.csv, player_valuations.csv
                  (Transfermarkt - David Cariboo, licencia CC0-1.0)
Salida  (Gold):   data/gold/gold_player_seasons.csv
                  1 fila = 1 jugador en 1 temporada (clave: player_id + season).

Decisiones de diseño (revisión tras el feedback de la entrega 2):
  * Fecha de referencia común por temporada: 30 de junio del año de cierre.
    La edad y la valoración se calculan SIEMPRE a esa fecha (no depende del día
    de ejecución). La valoración se fecha en `valuation_date`.
  * Alcance de posiciones: solo Attack y Midfield. Con goles/asistencias/tarjetas
    no hay información suficiente para valorar el rendimiento de porteros ni defensas.
  * Varias temporadas (2021/22 a 2025/26) para poder validar con separación temporal.
  * Controles de calidad (claves, valores, nulos, fechas) ANTES de guardar el Gold.

Uso:
    python src/build_gold_dataset.py --bronze data/bronze
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

SEASONS = [2021, 2022, 2023, 2024, 2025]      # año de inicio (2025 = 2025/26)
POSITIONS_IN_SCOPE = ["Attack", "Midfield"]
MIN_MINUTES = 450                             # ~5 partidos completos
MAX_VALUATION_AGE_DAYS = 365                  # valoración "vigente" a la fecha de referencia
AGE_RANGE = (15, 45)


def reference_date(season: int) -> pd.Timestamp:
    return pd.Timestamp(f"{season + 1}-06-30")


def build_silver(bronze: Path, report: dict):
    players = pd.read_csv(bronze / "players.csv", parse_dates=["date_of_birth"])
    appearances = pd.read_csv(bronze / "appearances.csv", parse_dates=["date"])
    valuations = pd.read_csv(bronze / "player_valuations.csv", parse_dates=["date"])

    # --- players_silver: perfil estático de jugadores dentro del alcance
    assert players["player_id"].is_unique, "players.csv tiene player_id duplicados"
    report["players_bronze"] = len(players)
    ps = players[players["position"].isin(POSITIONS_IN_SCOPE)].copy()
    ps = ps[ps["date_of_birth"].notna()]
    ps = ps[["player_id", "name", "position", "sub_position", "date_of_birth"]]
    report["players_silver"] = len(ps)

    # Ligas nacionales de primera división (para distinguir liga doméstica de copas/Europa)
    domestic = set(players["current_club_domestic_competition_id"].dropna().unique())
    report["domestic_league_codes"] = sorted(domestic)

    # --- rendimiento por jugador-temporada
    appearances["season"] = appearances["date"].dt.year - (appearances["date"].dt.month < 7)
    ap = appearances[appearances["season"].isin(SEASONS)]
    perf = ap.groupby(["player_id", "season"]).agg(
        matches_played=("appearance_id", "count"),
        minutes_played=("minutes_played", "sum"),
        goals=("goals", "sum"),
        assists=("assists", "sum"),
        yellow_cards=("yellow_cards", "sum"),
        red_cards=("red_cards", "sum"),
    ).reset_index()

    # Liga doméstica principal de la temporada = la más frecuente entre sus partidos de liga
    league = (ap[ap["competition_id"].isin(domestic)]
              .groupby(["player_id", "season", "competition_id"]).size().rename("n").reset_index()
              .sort_values(["player_id", "season", "n", "competition_id"], ascending=[True, True, False, True])
              .drop_duplicates(["player_id", "season"])[["player_id", "season", "competition_id"]])
    perf = perf.merge(league, on=["player_id", "season"], how="left")
    report["player_seasons_silver"] = len(perf)

    valuations = valuations.sort_values("date")[
        ["player_id", "date", "market_value_in_eur", "player_club_domestic_competition_id"]]
    return ps, perf, valuations


def asof_valuation(left: pd.DataFrame, valuations: pd.DataFrame, ref_col: str, prefix: str):
    """Última valoración disponible en o antes de ref_col, con antigüedad máxima."""
    l = left[["player_id", "season", ref_col]].sort_values(ref_col)
    r = valuations.rename(columns={"date": f"{prefix}date", "market_value_in_eur": f"{prefix}value",
                                   "player_club_domestic_competition_id": f"{prefix}league"})
    m = pd.merge_asof(l, r.sort_values(f"{prefix}date"), left_on=ref_col, right_on=f"{prefix}date",
                      by="player_id", direction="backward",
                      tolerance=pd.Timedelta(days=MAX_VALUATION_AGE_DAYS))
    return m.drop(columns=[ref_col])


def build_gold(ps, perf, valuations, report: dict) -> pd.DataFrame:
    funnel = {"player_seasons_silver": len(perf)}
    df = perf.merge(ps, on="player_id", how="inner")
    funnel["en_alcance_posicion"] = len(df)

    df["reference_date"] = df["season"].map(reference_date)
    df["next_reference_date"] = df["season"].map(
        lambda s: reference_date(s + 1) if (s + 1) in SEASONS else pd.NaT)

    # Valoración a la fecha de referencia (y, solo para backtesting, un año después)
    cur = asof_valuation(df, valuations, "reference_date", "valuation_")
    df = df.merge(cur, on=["player_id", "season"], how="left")
    sub = df.dropna(subset=["next_reference_date"])
    nxt = asof_valuation(sub, valuations, "next_reference_date", "valuation_next_")
    df = df.merge(nxt, on=["player_id", "season"], how="left")

    df["competition_id"] = df["competition_id"].fillna(df["valuation_league"])
    df = df[df["competition_id"].notna()];                         funnel["con_liga_domestica"] = len(df)
    df = df[df["minutes_played"] >= MIN_MINUTES];                  funnel["minutos>=450"] = len(df)
    df = df[df["valuation_value"].notna()];                        funnel["con_valoracion_vigente"] = len(df)
    df = df[df["valuation_value"] > 0];                            funnel["valor>0"] = len(df)

    df["age"] = ((df["reference_date"] - df["date_of_birth"]).dt.days / 365.25).round(2)
    df = df[df["age"].between(*AGE_RANGE)];                        funnel["edad_plausible"] = len(df)

    n90 = df["minutes_played"] / 90
    df["goals_per_90"] = (df["goals"] / n90).round(4)
    df["assists_per_90"] = (df["assists"] / n90).round(4)
    df["yellow_per_90"] = (df["yellow_cards"] / n90).round(4)

    df = df.rename(columns={"valuation_value": "market_value_in_eur",
                            "valuation_next_value": "market_value_next_year_eur"})
    cols = ["player_id", "name", "season", "reference_date", "position", "sub_position",
            "competition_id", "age", "matches_played", "minutes_played", "goals", "assists",
            "yellow_cards", "red_cards", "goals_per_90", "assists_per_90", "yellow_per_90",
            "valuation_date", "market_value_in_eur",
            # SOLO para backtesting, nunca usar como variable de entrada del modelo:
            "valuation_next_date", "market_value_next_year_eur"]
    df = df[cols].sort_values(["season", "player_id"]).reset_index(drop=True)
    report["funnel_gold"] = funnel
    return df


def validate_gold(df: pd.DataFrame) -> dict:
    """Controles de calidad. Si alguno falla se aborta SIN guardar el Gold."""
    required = ["player_id", "name", "season", "reference_date", "position", "sub_position",
                "competition_id", "age", "matches_played", "minutes_played", "goals", "assists",
                "goals_per_90", "assists_per_90", "valuation_date", "market_value_in_eur"]
    expected_ref = pd.to_datetime((df["season"] + 1).astype(str) + "-06-30")
    checks = {
        "clave (player_id, season) única": not df.duplicated(["player_id", "season"]).any(),
        "sin nulos en campos obligatorios": not df[required].isna().any().any(),
        "valor de mercado > 0": bool((df["market_value_in_eur"] > 0).all()),
        "edad plausible": bool(df["age"].between(*AGE_RANGE).all()),
        "minutos >= umbral": bool((df["minutes_played"] >= MIN_MINUTES).all()),
        "goles/asistencias >= 0": bool(((df["goals"] >= 0) & (df["assists"] >= 0)).all()),
        "partidos > 0": bool((df["matches_played"] > 0).all()),
        "posiciones dentro del alcance": set(df["position"]) <= set(POSITIONS_IN_SCOPE),
        "temporadas válidas": set(df["season"]) <= set(SEASONS),
        "valoración fechada <= fecha de referencia": bool((df["valuation_date"] <= df["reference_date"]).all()),
        "fecha de referencia coherente con la temporada": bool((df["reference_date"] == expected_ref).all()),
        "ratios por 90 finitos": bool(np.isfinite(df[["goals_per_90", "assists_per_90"]]).all().all()),
    }
    failed = [k for k, ok in checks.items() if not ok]
    if failed:
        raise AssertionError(f"El Gold NO supera los controles de calidad: {failed}")
    return checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bronze", default="data/bronze")
    ap.add_argument("--out", default="data")
    a = ap.parse_args()
    out = Path(a.out)
    (out / "silver").mkdir(parents=True, exist_ok=True)
    (out / "gold").mkdir(parents=True, exist_ok=True)

    report = {"seasons": SEASONS, "positions_in_scope": POSITIONS_IN_SCOPE,
              "min_minutes": MIN_MINUTES, "max_valuation_age_days": MAX_VALUATION_AGE_DAYS}
    ps, perf, valuations = build_silver(Path(a.bronze), report)
    gold = build_gold(ps, perf, valuations, report)
    report["quality_checks"] = validate_gold(gold)        # aborta si falla

    ps.to_csv(out / "silver" / "players_silver.csv", index=False)
    perf.to_csv(out / "silver" / "player_season_performance_silver.csv", index=False)
    gold.to_csv(out / "gold" / "gold_player_seasons.csv", index=False)
    report["gold_rows"] = len(gold)
    report["gold_rows_by_season"] = {int(k): int(v) for k, v in gold["season"].value_counts().sort_index().items()}
    (out / "gold" / "gold_build_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps({"funnel": report["funnel_gold"], "filas_por_temporada": report["gold_rows_by_season"],
                      "controles_ok": all(report["quality_checks"].values())}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
