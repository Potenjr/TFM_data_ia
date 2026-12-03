"""Local model registry with versions, signatures and aliases.

Layout::

    models/registry/
      registry.json          # versions, aliases and promotion history
      v1/ model.joblib, metadata.json, signature.json, metrics.json ...
      v2/ ...

The first registered version is permanently aliased as ``baseline`` and starts
as ``champion``. New candidates are registered under ``challenger`` and only
replace the champion when ``promote`` proves a better primary metric.
"""
from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .config import REGISTRY_DIR, REPORTS_DIR
from .schemas import signature_document

REGISTRY_FILE = "registry.json"
LOWER_IS_BETTER = {"mae_log", "rmse_log", "mdape_eur"}
HIGHER_IS_BETTER = {"r2_log", "spearman"}


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def _registry_path(root: str | Path | None = None) -> Path:
    return Path(root or REGISTRY_DIR) / REGISTRY_FILE


def load_registry(root: str | Path | None = None) -> dict[str, Any]:
    path = _registry_path(root)
    if not path.exists():
        return {
            "schema_version": 1,
            "project": "football-intelligence",
            "created_at": utc_now(),
            "versions": [],
            "aliases": {},
            "history": [],
        }
    return json.loads(path.read_text(encoding="utf-8"))


def save_registry(registry: dict[str, Any], root: str | Path | None = None) -> Path:
    path = _registry_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def _next_version(registry: dict[str, Any]) -> int:
    versions = [int(item["version"]) for item in registry.get("versions", [])]
    return max(versions, default=0) + 1


def _copy_file(source: Path, target: Path) -> None:
    if source.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def register_run(
    run_dir: str | Path,
    *,
    alias: str | None = None,
    baseline: bool = False,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Register an experiment run as a new immutable model version."""
    run = Path(run_dir)
    metadata_path = run / "metadata.json"
    if not metadata_path.exists():
        raise FileNotFoundError(f"Run without metadata.json: {run}")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metrics = json.loads((run / "metrics.json").read_text(encoding="utf-8")) if (run / "metrics.json").exists() else {}
    params = json.loads((run / "params.json").read_text(encoding="utf-8")) if (run / "params.json").exists() else {}
    signature_path = run / "signature.json"
    signature = (
        json.loads(signature_path.read_text(encoding="utf-8"))
        if signature_path.exists()
        else signature_document()
    )

    registry_root = Path(root or REGISTRY_DIR)
    registry = load_registry(registry_root)
    version = _next_version(registry)
    version_dir = registry_root / f"v{version}"
    version_dir.mkdir(parents=True, exist_ok=True)
    for filename in (
        "model.joblib", "metrics.json", "params.json", "metadata.json", "signature.json",
        "data_version.json", "baseline_stats.json", "model_card_snippet.md",
    ):
        _copy_file(run / filename, version_dir / filename)
    (version_dir / "signature.json").write_text(
        json.dumps(signature, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    aliases: list[str] = []
    if baseline and not registry.get("versions"):
        aliases = ["baseline", "champion"]
    elif alias:
        aliases = [alias]
        if registry.get("aliases", {}).get("baseline") is None:
            # A first run registered explicitly as challenger is still the baseline.
            aliases.append("baseline")

    entry = {
        "version": version,
        # Relative to the registry root: registry.json is portable across hosts.
        "path": f"v{version}",
        "run_id": metadata.get("run_id"),
        "registered_at": utc_now(),
        "model": metadata.get("model") or params.get("model"),
        "data_version": metadata.get("data_version") or params.get("data_version"),
        "metrics": metrics,
        "aliases": aliases,
    }
    registry.setdefault("versions", []).append(entry)
    for item_alias in aliases:
        registry.setdefault("aliases", {})[item_alias] = version
    registry.setdefault("history", []).append(
        {
            "at": utc_now(),
            "event": "register",
            "version": version,
            "aliases": aliases,
            "run_id": entry["run_id"],
        }
    )
    save_registry(registry, registry_root)
    return entry


def _version_number(alias_or_version: str | int) -> int:
    text = str(alias_or_version)
    return int(text[1:]) if text.lower().startswith("v") else int(text)


def resolve(alias_or_version: str | int | None = None, root: str | Path | None = None) -> dict[str, Any]:
    """Resolve an alias (champion/challenger/baseline) or a version number."""
    registry = load_registry(root)
    versions = registry.get("versions", [])
    if not versions:
        raise LookupError("Model registry is empty; run scripts/train.py and scripts/promote_model.py first")
    if alias_or_version is None:
        alias_or_version = "champion"
    if isinstance(alias_or_version, int) or str(alias_or_version).isdigit() or str(alias_or_version).lower().startswith("v"):
        number = _version_number(alias_or_version)
    else:
        number = registry.get("aliases", {}).get(str(alias_or_version))
        if number is None:
            raise KeyError(f"Alias not found in registry: {alias_or_version}")
    for entry in versions:
        if int(entry["version"]) == int(number):
            return entry
    raise KeyError(f"Version not found in registry: {number}")


def version_dir(alias_or_version: str | int | None = None, root: str | Path | None = None) -> Path:
    entry = resolve(alias_or_version, root)
    registry_root = Path(root or REGISTRY_DIR)
    stored = Path(entry.get("path") or f"v{entry['version']}")
    if stored.is_absolute():
        # Older registries stored a host-specific absolute path. Fall back to
        # the version directory when that path no longer exists (Docker, CI).
        return stored if stored.exists() else registry_root / f"v{entry['version']}"
    return registry_root / stored


def load_metadata(alias_or_version: str | int | None = None, root: str | Path | None = None) -> dict[str, Any]:
    directory = version_dir(alias_or_version, root)
    path = directory / "metadata.json"
    metadata = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return {**resolve(alias_or_version, root), **metadata}


def load_model(alias_or_version: str | int | None = None, root: str | Path | None = None):
    import joblib

    directory = version_dir(alias_or_version, root)
    return joblib.load(directory / "model.joblib")


def assign_alias(alias: str, version: int, root: str | Path | None = None) -> dict[str, Any]:
    registry = load_registry(root)
    registry.setdefault("aliases", {})[alias] = int(version)
    for entry in registry.get("versions", []):
        if int(entry["version"]) == int(version) and alias not in entry.setdefault("aliases", []):
            entry["aliases"].append(alias)
    registry.setdefault("history", []).append(
        {"at": utc_now(), "event": "assign_alias", "alias": alias, "version": int(version)}
    )
    save_registry(registry, root)
    return registry


def _is_better(candidate: float, champion: float, metric: str, min_improvement: float) -> bool:
    if metric in LOWER_IS_BETTER:
        return candidate < champion * (1 - min_improvement)
    if metric in HIGHER_IS_BETTER:
        return candidate > champion * (1 + min_improvement)
    raise ValueError(f"Unsupported promotion metric: {metric}")


def promote(
    candidate: str | int = "challenger",
    *,
    metric: str = "mae_log",
    min_improvement: float = 0.0,
    root: str | Path | None = None,
    report_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Compare challenger vs champion and promote only if the metric improves."""
    registry = load_registry(root)
    if not registry.get("versions"):
        raise LookupError("Model registry is empty")
    candidate_entry = resolve(candidate, root)
    try:
        champion_entry = resolve("champion", root)
    except KeyError:
        champion_entry = None

    candidate_metrics = candidate_entry.get("metrics", {})
    champion_metrics = champion_entry.get("metrics", {}) if champion_entry else {}
    if metric not in candidate_metrics:
        raise KeyError(f"Candidate v{candidate_entry['version']} has no metric '{metric}'")

    if champion_entry is None:
        improved = True
        reason = "No champion registered yet"
        champion_value = None
    else:
        if metric not in champion_metrics:
            improved = True
            reason = "Champion has no comparable metric"
            champion_value = None
        else:
            champion_value = float(champion_metrics[metric])
            candidate_value = float(candidate_metrics[metric])
            improved = _is_better(candidate_value, champion_value, metric, min_improvement)
            reason = (
                f"{metric}: challenger={candidate_value:.4f} vs champion={champion_value:.4f}; "
                f"threshold={min_improvement:.0%}"
            )

    report = {
        "at": utc_now(),
        "candidate_version": candidate_entry["version"],
        "champion_version": champion_entry["version"] if champion_entry else None,
        "metric": metric,
        "min_improvement": min_improvement,
        "candidate_metrics": candidate_metrics,
        "champion_metrics": champion_metrics,
        "champion_value": champion_value,
        "improved": bool(improved),
        "decision": "promoted" if improved else "rejected",
        "reason": reason,
    }

    # Always make the candidate the current challenger.
    assign_alias("challenger", candidate_entry["version"], root)
    if improved:
        assign_alias("champion", candidate_entry["version"], root)
        # The first version keeps the baseline alias forever.
        baseline = registry.get("aliases", {}).get("baseline")
        if baseline is None:
            assign_alias("baseline", candidate_entry["version"], root)
        registry = load_registry(root)
        registry.setdefault("history", []).append(
            {
                "at": utc_now(),
                "event": "promote",
                "from_version": champion_entry["version"] if champion_entry else None,
                "to_version": candidate_entry["version"],
                "metric": metric,
                "reason": reason,
            }
        )
        save_registry(registry, root)

    target_dir = Path(report_dir or REPORTS_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)
    report_path = target_dir / f"promotion_v{candidate_entry['version']}_{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report["report_path"] = report_path.as_posix()
    return report
