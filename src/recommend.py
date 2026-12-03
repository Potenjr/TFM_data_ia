"""Backwards-compatible entry point.

Prefer ``football_intelligence.recommend`` or ``python -m football_intelligence.cli recommend``.
"""
from __future__ import annotations

import argparse

import pandas as pd

from football_intelligence.config import RANKING_PATH
from football_intelligence.recommend import recommend

RANKING = RANKING_PATH

__all__ = ["RANKING", "recommend"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--position", required=True, choices=["Attack", "Midfield"])
    parser.add_argument("--budget", type=float, required=True, help="valor de mercado máximo en euros")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--min-minutes", type=int, default=900)
    parser.add_argument("--max-age", type=float, default=None)
    args = parser.parse_args()
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)
    print(recommend(args.position, args.budget, args.top, args.min_minutes, args.max_age).to_string(index=False))
