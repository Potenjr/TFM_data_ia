#!/usr/bin/env python
"""Compare challenger vs champion and promote only on a better metric.

Exit code 0 = promoted, 2 = rejected (useful for CI / scheduled jobs).
"""
from __future__ import annotations

import argparse
import json

from football_intelligence import registry


def main() -> int:
    parser = argparse.ArgumentParser(description="Promote a challenger if it beats the champion")
    parser.add_argument("--candidate", default="challenger")
    parser.add_argument("--metric", default="mae_log", choices=["mae_log", "rmse_log", "mdape_eur", "r2_log", "spearman"])
    parser.add_argument("--min-improvement", type=float, default=0.0, help="Relative improvement required, e.g. 0.02")
    args = parser.parse_args()
    report = registry.promote(args.candidate, metric=args.metric, min_improvement=args.min_improvement)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["improved"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
