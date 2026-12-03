#!/usr/bin/env python
"""CI smoke test: run a tiny, end-to-end training in a temporary directory.

It proves that data loading, feature preparation, model selection, evaluation,
artifact writing and the ranking export work without touching repository files.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from football_intelligence.train import main as train_main


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="fi-smoke-") as tmp:
        root = Path(tmp)
        result = train_main(
            [
                "--smoke",
                "--model", "hgb",
                "--hgb-leaves", "8",
                "--hgb-iters", "200",
                "--run-name", "ci-smoke",
                "--results-dir", str(root / "results"),
                "--experiments-dir", str(root / "experiments"),
            ]
        )
        metrics = result["metrics"]
        required = {"mae_log", "rmse_log", "mdape_eur", "spearman"}
        if not required <= set(metrics):
            raise SystemExit(f"Smoke training did not produce {required - set(metrics)}")
        run_dir = root / "experiments" / "runs" / result["run_id"]
        for filename in ("model.joblib", "signature.json", "metadata.json", "baseline_stats.json"):
            if not (run_dir / filename).exists():
                raise SystemExit(f"Missing smoke artifact: {filename}")
        print(json.dumps({"status": "ok", "run_id": result["run_id"], "metrics": metrics}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
