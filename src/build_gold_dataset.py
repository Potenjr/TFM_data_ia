"""Backwards-compatible data pipeline entry point.

Prefer ``python -m football_intelligence.cli data --bronze data/bronze``.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from football_intelligence.data import build_dataset

__all__ = ["build_dataset"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--bronze", default="data/bronze")
    parser.add_argument("--out", default="data")
    args = parser.parse_args()
    print(json.dumps(build_dataset(Path(args.bronze), Path(args.out)), indent=2, ensure_ascii=False))
