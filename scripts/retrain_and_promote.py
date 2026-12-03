#!/usr/bin/env python
"""Scheduled retraining: train, register as challenger and promote if better.

Used by the weekly Kubernetes CronJob. Promotion is metric-driven; a rejected
candidate is a successful job (nothing changes), a training error is not.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from football_intelligence import registry
from football_intelligence.config import EXPERIMENTS_DIR
from football_intelligence.train import main as train_main


def main() -> int:
    parser = argparse.ArgumentParser(description="Retrain, register and promote")
    parser.add_argument("--run-name", default="scheduled-retrain")
    parser.add_argument("--metric", default="mdape_eur")
    parser.add_argument("--min-improvement", type=float, default=0.01)
    parser.add_argument("--model", default="auto", choices=["auto", "ridge", "hgb"])
    args = parser.parse_args()

    result = train_main(["--run-name", args.run_name, "--model", args.model])
    run_dir = Path(EXPERIMENTS_DIR) / "runs" / result["run_id"]
    entry = registry.register_run(run_dir, alias="challenger")
    report = registry.promote(
        "challenger",
        metric=args.metric,
        min_improvement=args.min_improvement,
    )
    print(
        json.dumps(
            {
                "run_id": result["run_id"],
                "registered_version": entry["version"],
                "promotion": report,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
