"""Command line interface exposed as the ``football-intelligence`` entry point."""
from __future__ import annotations

import argparse
import json
import sys

import pandas as pd

from . import __version__, registry
from .config import DEFAULT_MODEL_ALIAS, EXPERIMENTS_DIR, GOLD_PATH, RANKING_PATH, RESULTS_DIR


def _cmd_train(args) -> int:
    from .train import main as train_main

    result = train_main(
        [
            "--gold", str(args.gold),
            "--results-dir", str(args.results_dir),
            "--experiments-dir", str(args.experiments_dir),
            "--run-name", args.run_name,
            "--model", args.model,
            *(["--smoke"] if args.smoke else []),
            *(["--hgb-leaves", str(args.hgb_leaves)] if args.hgb_leaves is not None else []),
            *(["--hgb-iters", str(args.hgb_iters)] if args.hgb_iters is not None else []),
            *(["--seed", str(args.seed)] if args.seed is not None else []),
        ]
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def _cmd_predict(args) -> int:
    from .model import predict_dataframe

    frame = pd.read_csv(args.input)
    result = predict_dataframe(frame, alias=args.alias)
    result.to_csv(args.output, index=False)
    print(f"Wrote {len(result)} predictions to {args.output}")
    print(result.head().to_string(index=False))
    return 0


def _cmd_recommend(args) -> int:
    from .recommend import recommend

    ranking = pd.read_csv(args.ranking) if args.ranking else None
    result = recommend(
        args.position,
        args.budget,
        top_n=args.top,
        min_minutes=args.min_minutes,
        max_age=args.max_age,
        leagues=args.league or None,
        ranking=ranking,
    )
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)
    print(result.to_string(index=False))
    return 0


def _cmd_register(args) -> int:
    entry = registry.register_run(args.run_dir, alias=args.alias, baseline=args.baseline)
    print(json.dumps(entry, indent=2, ensure_ascii=False))
    return 0


def _cmd_promote(args) -> int:
    report = registry.promote(
        args.candidate,
        metric=args.metric,
        min_improvement=args.min_improvement,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["improved"] else 2


def _cmd_serve(args) -> int:
    import uvicorn

    from .config import API_HOST, API_PORT

    uvicorn.run("football_intelligence.api:app", host=args.host or API_HOST, port=args.port or API_PORT)
    return 0


def _cmd_data(args) -> int:
    from .data import build_dataset

    result = build_dataset(args.bronze, args.out)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="football-intelligence", description="Football Intelligence MLOps CLI")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    train = sub.add_parser("train", help="Train, evaluate and register artifacts")
    train.add_argument("--gold", default=str(GOLD_PATH))
    train.add_argument("--results-dir", default=str(RESULTS_DIR))
    train.add_argument("--experiments-dir", default=str(EXPERIMENTS_DIR))
    train.add_argument("--run-name", default="train")
    train.add_argument("--model", choices=["auto", "ridge", "hgb"], default="auto")
    train.add_argument("--hgb-leaves", type=int, default=None)
    train.add_argument("--hgb-iters", type=int, default=None)
    train.add_argument("--seed", type=int, default=None)
    train.add_argument("--smoke", action="store_true")
    train.set_defaults(func=_cmd_train)

    predict = sub.add_parser("predict", help="Batch inference from a CSV")
    predict.add_argument("--input", required=True)
    predict.add_argument("--output", required=True)
    predict.add_argument("--alias", default=DEFAULT_MODEL_ALIAS)
    predict.set_defaults(func=_cmd_predict)

    recommend = sub.add_parser("recommend", help="Filter the product ranking")
    recommend.add_argument("--position", required=True, choices=["Attack", "Midfield"])
    recommend.add_argument("--budget", type=float, required=True, help="maximum market value in euros")
    recommend.add_argument("--top", type=int, default=10)
    recommend.add_argument("--min-minutes", type=int, default=900)
    recommend.add_argument("--max-age", type=float, default=None)
    recommend.add_argument("--league", action="append", default=[])
    recommend.add_argument("--ranking", default=str(RANKING_PATH))
    recommend.set_defaults(func=_cmd_recommend)

    register = sub.add_parser("register", help="Register an experiment run")
    register.add_argument("--run-dir", required=True)
    register.add_argument("--alias", default=None)
    register.add_argument("--baseline", action="store_true")
    register.set_defaults(func=_cmd_register)

    promote = sub.add_parser("promote", help="Compare challenger vs champion")
    promote.add_argument("--candidate", default="challenger")
    promote.add_argument("--metric", default="mae_log")
    promote.add_argument("--min-improvement", type=float, default=0.0)
    promote.set_defaults(func=_cmd_promote)

    serve = sub.add_parser("serve", help="Run the inference API")
    serve.add_argument("--host", default=None)
    serve.add_argument("--port", type=int, default=None)
    serve.set_defaults(func=_cmd_serve)

    data = sub.add_parser("data", help="Build Bronze -> Silver -> Gold")
    data.add_argument("--bronze", default="data/bronze")
    data.add_argument("--out", default="data")
    data.set_defaults(func=_cmd_data)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args) or 0)


# Console-script wrappers: ``fi-train --smoke`` is equivalent to
# ``football-intelligence train --smoke``. They share one parser and one code path.
def train_main() -> int:
    return main(["train", *sys.argv[1:]])


def predict_main() -> int:
    return main(["predict", *sys.argv[1:]])


def data_main() -> int:
    return main(["data", *sys.argv[1:]])


def recommend_main() -> int:
    return main(["recommend", *sys.argv[1:]])


if __name__ == "__main__":
    sys.exit(main())
