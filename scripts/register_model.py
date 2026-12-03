#!/usr/bin/env python
"""Register a finished experiment run as a new immutable model version."""
from __future__ import annotations

import argparse
import json

from football_intelligence import registry


def main() -> None:
    parser = argparse.ArgumentParser(description="Register a run in the local model registry")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--alias", default=None, help="challenger, champion or a custom alias")
    parser.add_argument("--baseline", action="store_true", help="Mark the first version as baseline")
    args = parser.parse_args()
    print(json.dumps(registry.register_run(args.run_dir, alias=args.alias, baseline=args.baseline), indent=2))


if __name__ == "__main__":
    main()
