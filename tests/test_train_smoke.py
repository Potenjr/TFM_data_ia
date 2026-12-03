"""End-to-end smoke test of the training pipeline (also run by CI)."""
from __future__ import annotations

import json

import pytest

from football_intelligence.cli import build_parser
from football_intelligence.train import main as train_main


@pytest.mark.integration
def test_training_smoke_produces_recoverable_run(tmp_path):
    results = tmp_path / "results"
    experiments = tmp_path / "experiments"
    result = train_main(
        [
            "--smoke",
            "--model", "hgb",
            "--hgb-leaves", "8",
            "--hgb-iters", "200",
            "--run-name", "pytest-smoke",
            "--results-dir", str(results),
            "--experiments-dir", str(experiments),
        ]
    )
    run_dir = tmp_path / "experiments" / "runs" / result["run_id"]
    assert run_dir.exists()
    for filename in ("metadata.json", "metrics.json", "params.json", "signature.json", "model.joblib", "data_version.json"):
        assert (run_dir / filename).exists(), filename
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert {"mae_log", "rmse_log", "mdape_eur"} <= set(metrics)
    assert (results / "ranking_infravalorados_2025_26.csv").exists()
    assert (results / "model_comparison.csv").exists()
    assert len((experiments / "index.csv").read_text(encoding="utf-8").splitlines()) == 2


def test_cli_parser_exposes_entry_points():
    parser = build_parser()
    args = parser.parse_args(["recommend", "--position", "Attack", "--budget", "3000000"])
    assert args.command == "recommend"
    assert args.func is not None
    assert parser.parse_args(["train", "--smoke"]).smoke is True
