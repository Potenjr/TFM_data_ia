"""Dataset versioning and integrity checks.

The Gold dataset is versioned in Git and its content hash is recorded in
``data/versions/manifest.json``. Training reads the manifest, verifies the hash
before fitting and stores the dataset version in every experiment and model
registration. This is the reproducible, dependency-free equivalent of a DVC
snapshot.
"""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .config import DATA_VERSION_MANIFEST, GOLD_PATH, ROOT


class DataIntegrityError(RuntimeError):
    """Raised when the dataset does not match the versioned manifest."""


def sha256_file(path: str | Path, chunk_size: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: str | Path | None = None) -> dict[str, Any]:
    manifest_path = Path(path or DATA_VERSION_MANIFEST)
    if not manifest_path.exists():
        return {"version": "unversioned", "files": []}
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def build_manifest(gold_path: str | Path = GOLD_PATH, version: str | None = None) -> dict[str, Any]:
    """Create (but do not write) a manifest for the current Gold file."""
    gold = Path(gold_path)
    digest = sha256_file(gold)
    rows = sum(1 for _ in gold.open(encoding="utf-8")) - 1
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return {
        "dataset": "gold_player_seasons",
        "version": version or f"gold-{digest[:12]}",
        "created_at": stamp,
        "source": "Transfermarkt (David Cariboo), CC0-1.0, Bronze -> Silver -> Gold pipeline",
        "files": [
            {
                "path": gold.relative_to(ROOT).as_posix() if gold.is_relative_to(ROOT) else gold.name,
                "sha256": digest,
                "rows": rows,
                "bytes": gold.stat().st_size,
            }
        ],
    }


def write_manifest(manifest: dict[str, Any], path: str | Path | None = None) -> Path:
    target = Path(path or DATA_VERSION_MANIFEST)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return target


def verify_dataset(gold_path: str | Path = GOLD_PATH, manifest_path: str | Path | None = None) -> dict[str, Any]:
    """Verify the Gold hash against the manifest; return the manifest on success."""
    manifest = load_manifest(manifest_path)
    gold = Path(gold_path)
    if not gold.exists():
        raise DataIntegrityError(f"Gold dataset not found: {gold}")
    files = manifest.get("files") or []
    if not files:
        # Unversioned datasets are allowed for ad-hoc experiments, but flagged.
        return {**manifest, "verified": False, "version": manifest.get("version", "unversioned")}
    expected = files[0]["sha256"]
    actual = sha256_file(gold)
    if actual != expected:
        raise DataIntegrityError(
            f"Gold dataset hash mismatch: expected {expected[:12]}..., got {actual[:12]}.... "
            "Regenerate the manifest only if the data change is intentional."
        )
    return {**manifest, "verified": True}


def data_version(gold_path: str | Path = GOLD_PATH) -> str:
    manifest = load_manifest()
    if not manifest.get("files"):
        return f"gold-{sha256_file(gold_path)[:12]}"
    return str(manifest.get("version", "unversioned"))
