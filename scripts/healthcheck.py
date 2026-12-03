#!/usr/bin/env python
"""Check that a running inference service is healthy (used by compose/K8s)."""
from __future__ import annotations

import argparse
import json
import urllib.request


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000/health")
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()
    try:
        with urllib.request.urlopen(args.url, timeout=args.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
            print(json.dumps(payload, indent=2))
            return 0 if response.status == 200 and payload.get("status") == "ok" else 1
    except Exception as exc:
        print(f"Health check failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
