#!/usr/bin/env python
"""Build Bronze -> Silver -> Gold and refresh the data version manifest."""
from __future__ import annotations

import argparse
import json

from football_intelligence.data import build_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Gold dataset from Transfermarkt CSV files")
    parser.add_argument("--bronze", default="data/bronze")
    parser.add_argument("--out", default="data")
    args = parser.parse_args()
    print(json.dumps(build_dataset(args.bronze, args.out), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
