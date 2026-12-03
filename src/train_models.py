"""Backwards-compatible training entry point.

Prefer ``python -m football_intelligence.cli train`` or the ``fi-train`` command.
"""
from __future__ import annotations

from football_intelligence.train import main

__all__ = ["main"]

if __name__ == "__main__":
    main()
