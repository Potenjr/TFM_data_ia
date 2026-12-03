"""Lightweight, dependency-free experiment tracking.

Each training execution creates ``experiments/runs/<run_id>/`` with parameters,
comparable metrics, a model, a signature and extra artifacts (charts, CSVs,
markdown). ``experiments/index.csv`` is the append-only, sortable log used to
compare runs. This is intentionally simpler than MLflow and works offline, but
it is recoverable, versioned in Git and machine-readable.
"""
from __future__ import annotations

import csv
import json
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .config import EXPERIMENTS_DIR

INDEX_FIELDS = [
    "run_id", "started_at", "finished_at", "status", "model", "data_version", "seed",
    "cv_mae_log", "mae_log", "rmse_log", "r2_log", "mdape_eur", "spearman",
    "artifact_dir",
]


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def new_run_id(name: str = "run") -> str:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    slug = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in name.lower()).strip("-")
    return f"{stamp}-{slug or 'run'}-{uuid.uuid4().hex[:6]}"


class Run:
    """A single experiment run on disk."""

    def __init__(self, run_id: str, params: dict[str, Any], root: str | Path = EXPERIMENTS_DIR):
        self.run_id = run_id
        self.params = params
        self.root = Path(root)
        self.dir = self.root / "runs" / run_id
        self.artifacts_dir = self.dir / "artifacts"
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        self.started_at = utc_now()
        self.metrics: dict[str, float] = {}
        self.model_name: str = str(params.get("model", "unknown"))
        self.data_version: str = str(params.get("data_version", "unversioned"))
        self.status = "running"
        self._write_json("params.json", params)
        self._write_json("run.json", {
            "run_id": run_id,
            "started_at": self.started_at,
            "status": self.status,
            "artifact_dir": self.relative_dir,
            "params": params,
        })

    @property
    def relative_dir(self) -> str:
        """Repository-relative path when possible, so runs are portable."""
        try:
            return self.dir.resolve().relative_to(Path.cwd().resolve()).as_posix()
        except ValueError:
            return self.dir.as_posix()

    def _write_json(self, name: str, payload: dict[str, Any]) -> None:
        (self.dir / name).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def log_metrics(self, metrics: dict[str, float]) -> None:
        self.metrics.update({key: float(value) for key, value in metrics.items() if value is not None})
        self._write_json("metrics.json", self.metrics)

    def log_artifact(self, path: str | Path, name: str | None = None) -> Path:
        """Copy an artifact into the run (or keep it if already there)."""
        source = Path(path)
        target = self.artifacts_dir / (name or source.name)
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.resolve() != target.resolve():
            shutil.copy2(source, target)
        return target

    def write_artifact(self, name: str, content: str | bytes) -> Path:
        target = self.artifacts_dir / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")
        return target

    def save_model(self, model: Any, filename: str = "model.joblib") -> Path:
        import joblib

        target = self.dir / filename
        joblib.dump(model, target)
        return target

    def finish(self, status: str = "completed", **extra: Any) -> Path:
        self.status = status
        finished = utc_now()
        metadata = {
            "run_id": self.run_id,
            "started_at": self.started_at,
            "finished_at": finished,
            "status": status,
            "model": self.model_name,
            "data_version": self.data_version,
            "metrics": self.metrics,
            "artifact_dir": self.relative_dir,
            **extra,
        }
        self._write_json("metadata.json", metadata)
        index = self.root / "index.csv"
        index.parent.mkdir(parents=True, exist_ok=True)
        is_new = not index.exists()
        with index.open("a", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=INDEX_FIELDS)
            if is_new:
                writer.writeheader()
            writer.writerow({
                "run_id": self.run_id,
                "started_at": self.started_at,
                "finished_at": finished,
                "status": status,
                "model": self.model_name,
                "data_version": self.data_version,
                "seed": self.params.get("seed", ""),
                "cv_mae_log": self.metrics.get("cv_mae_log", ""),
                "mae_log": self.metrics.get("mae_log", ""),
                "rmse_log": self.metrics.get("rmse_log", ""),
                "r2_log": self.metrics.get("r2_log", ""),
                "mdape_eur": self.metrics.get("mdape_eur", ""),
                "spearman": self.metrics.get("spearman", ""),
                "artifact_dir": self.relative_dir,
            })
        return self.dir


def start_run(params: dict[str, Any], name: str = "train", root: str | Path = EXPERIMENTS_DIR) -> Run:
    run_id = params.get("run_id") or new_run_id(name)
    return Run(str(run_id), params, root)


def load_index(root: str | Path = EXPERIMENTS_DIR) -> list[dict[str, str]]:
    index = Path(root) / "index.csv"
    if not index.exists():
        return []
    with index.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))
