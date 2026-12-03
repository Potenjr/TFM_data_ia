#!/usr/bin/env python
"""Batch inference from a CSV using the registered champion."""
from __future__ import annotations

import argparse

import pandas as pd

from football_intelligence.model import predict_dataframe


def main() -> None:
    parser = argparse.ArgumentParser(description="Batch prediction with the registered champion")
    parser.add_argument("--input", required=True, help="CSV with the API contract columns")
    parser.add_argument("--output", default="results/predictions.csv")
    parser.add_argument("--alias", default="champion")
    args = parser.parse_args()
    frame = pd.read_csv(args.input)
    output = predict_dataframe(frame, alias=args.alias)
    output.to_csv(args.output, index=False)
    print(f"Wrote {len(output)} predictions to {args.output}")
    print(output[["name", "predicted_value_eur", "undervaluation_score", "signal_strength"]].head().to_string(index=False))


if __name__ == "__main__":
    main()
