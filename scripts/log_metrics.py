#!/usr/bin/env python
"""Derive volume, latency and distribution metrics from structured inference logs.

The report feeds dashboards and the threshold alerts in ``monitoring/``.
Exit code 1 means at least one alert is active.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from football_intelligence.config import LOGS_DIR, REPORTS_DIR
from football_intelligence.logging_utils import read_jsonl
from football_intelligence.monitoring import check_alerts, log_metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Metrics derived from JSONL inference logs")
    parser.add_argument("--logs", default=str(Path(LOGS_DIR) / "inference.jsonl"))
    parser.add_argument("--output", default=str(Path(REPORTS_DIR) / "log_metrics.json"))
    args = parser.parse_args()

    records = read_jsonl(args.logs)
    metrics = log_metrics(records)
    metrics["alerts_detail"] = check_alerts(metrics)
    metrics["source"] = args.logs
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    return 1 if metrics["alerting"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
