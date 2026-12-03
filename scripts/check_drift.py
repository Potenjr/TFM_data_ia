#!/usr/bin/env python
"""Measure feature drift of the current population against the training baseline.

This is the scheduled job used by the Kubernetes CronJob. Exit code 1 means
drift was detected and the retraining/alert path should be triggered.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from football_intelligence.config import GOLD_PATH, RANKING_PATH, REPORTS_DIR, TRAIN_SEASONS
from football_intelligence.monitoring import drift_report

FEATURES = ["age", "minutes_played", "matches_played", "goals", "assists"]


def main() -> int:
    parser = argparse.ArgumentParser(description="PSI/KS drift check against the training baseline")
    parser.add_argument("--baseline", default=str(GOLD_PATH), help="CSV with training rows")
    parser.add_argument("--current", default=str(RANKING_PATH), help="CSV with the current population")
    parser.add_argument("--output", default=str(Path(REPORTS_DIR) / "drift_report.json"))
    args = parser.parse_args()

    baseline = pd.read_csv(args.baseline)
    if "season" in baseline:
        baseline = baseline[baseline["season"].isin(TRAIN_SEASONS)]
    current = pd.read_csv(args.current)
    features = [feature for feature in FEATURES if feature in baseline.columns and feature in current.columns]
    if not features:
        raise SystemExit("No comparable numeric features between baseline and current data")

    report = drift_report(baseline, current, features)
    report["baseline_path"] = args.baseline
    report["current_path"] = args.current
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if report["drift_detected"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
