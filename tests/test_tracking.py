"""Experiment tracking tests: recoverable runs, comparable metrics and artifacts."""
from __future__ import annotations

from football_intelligence.tracking import load_index, start_run


def test_run_writes_metrics_artifacts_and_index(tmp_path):
    run = start_run({"seed": 42, "data_version": "gold-test"}, name="unit", root=tmp_path)
    run.log_metrics({"mae_log": 0.5, "rmse_log": 0.7})
    run.write_artifact("note.md", "# result\n")
    run.finish("completed")
    assert (run.dir / "metrics.json").exists()
    assert (run.dir / "metadata.json").exists()
    assert (run.dir / "artifacts" / "note.md").exists()
    index = load_index(tmp_path)
    assert len(index) == 1
    assert index[0]["run_id"] == run.run_id
    assert float(index[0]["mae_log"]) == 0.5


def test_two_runs_are_comparable(tmp_path):
    for mae in (0.6, 0.4):
        run = start_run({"seed": 42}, name="compare", root=tmp_path)
        run.log_metrics({"mae_log": mae})
        run.finish("completed")
    index = load_index(tmp_path)
    assert len(index) == 2
    assert {float(row["mae_log"]) for row in index} == {0.4, 0.6}
