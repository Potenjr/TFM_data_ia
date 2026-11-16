"""
Capa de consumo del producto (lo que usará el frontal): filtra el ranking de infravalorados
por posición, presupuesto y otros criterios.

Uso:
    python src/recommend.py --position Attack --budget 3000000 --min-minutes 1500 --max-age 30 --top 5
"""
import argparse
from pathlib import Path

import pandas as pd

RANKING = Path("results/ranking_infravalorados_2025_26.csv")


def recommend(position, max_budget_eur, top_n=10, min_minutes=900, max_age=None, leagues=None,
              ranking: pd.DataFrame = None) -> pd.DataFrame:
    r = pd.read_csv(RANKING) if ranking is None else ranking
    m = (r["position"] == position) & (r["market_value_in_eur"] <= max_budget_eur) & (r["minutes_played"] >= min_minutes)
    if max_age is not None:
        m &= r["age"] <= max_age
    if leagues:
        m &= r["competition_id"].isin(leagues)
    out = r[m].sort_values("undervaluation_score", ascending=False).head(top_n)
    return out[["name", "sub_position", "competition_id", "age", "minutes_played", "goals", "assists",
                "market_value_in_eur", "predicted_value_eur", "undervaluation_score", "signal_strength"]]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--position", required=True, choices=["Attack", "Midfield"])
    ap.add_argument("--budget", type=float, required=True, help="valor de mercado máximo en euros")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--min-minutes", type=int, default=900)
    ap.add_argument("--max-age", type=float, default=None)
    a = ap.parse_args()
    pd.set_option("display.width", 200); pd.set_option("display.max_columns", 20)
    print(recommend(a.position, a.budget, a.top, a.min_minutes, a.max_age).to_string(index=False))
