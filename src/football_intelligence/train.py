"""Train, evaluate, backtest and package the market-value model.

The workflow is intentionally explicit:

1. Verify the versioned Gold dataset (SHA-256 manifest).
2. Select hyperparameters with GroupKFold on training seasons only.
3. Evaluate on the unseen 2024/25 season and run the utility backtest.
4. Fit the final model on 2021/22-2024/25 and score 2025/26 for the product.
5. Persist a reproducible run: model, signature, metrics, charts and metadata.

Use ``scripts/train.py`` for the CLI. The first model registered from a run is
the baseline; later runs can be promoted with ``scripts/promote_model.py``.
"""
from __future__ import annotations

import argparse
import json
import platform
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from scipy.stats import spearmanr
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .config import (
    EXPERIMENTS_DIR,
    GOLD_PATH,
    MIN_LEAGUE_ROWS,
    RESULTS_DIR,
    SCORING_SEASON,
    SEED,
    TEST_SEASON,
    TRAIN_SEASONS,
)
from .data_version import verify_dataset
from .schemas import signature_document
from .tracking import start_run

NUM = ["age", "age_sq", "minutes_played", "matches_played", "goals", "assists",
       "goals_per_90", "assists_per_90", "yellow_per_90", "red_cards"]
CAT = ["position", "sub_position", "league_group"]
FEATURES = NUM + CAT
FORBIDDEN = {"market_value_in_eur", "market_value_next_year_eur", "valuation_date", "valuation_next_date"}
assert not FORBIDDEN & set(FEATURES), "Data leakage: forbidden variable among features"


def _portable_path(path: Path) -> str:
    """Prefer a repository-relative path so metadata works inside Docker/CI."""
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix()


# --------------------------------------------------------------------------- data
def prepare(df: pd.DataFrame, league_keep: set[str]) -> pd.DataFrame:
    d = df.copy()
    d["age_sq"] = d["age"] ** 2
    d["league_group"] = np.where(d["competition_id"].isin(league_keep), d["competition_id"], "OTHER")
    d["y"] = np.log(d["market_value_in_eur"])
    return d


# --------------------------------------------------------------------------- models
class GroupMeanBaseline:
    """Baseline: mean log-value per group (e.g. position x league) in training."""

    def __init__(self, keys):
        self.keys = keys

    def fit(self, X, y):
        d = X[self.keys].copy()
        d["y"] = np.asarray(y)
        self.global_ = d["y"].mean()
        self.means_ = d.groupby(self.keys)["y"].mean() if self.keys else None
        return self

    def predict(self, X):
        if not self.keys:
            return np.full(len(X), self.global_)
        idx = pd.MultiIndex.from_frame(X[self.keys]) if len(self.keys) > 1 else X[self.keys[0]]
        return self.means_.reindex(idx).fillna(self.global_).values


def make_ridge(alpha):
    pre = ColumnTransformer([("num", StandardScaler(), NUM),
                             ("cat", OneHotEncoder(handle_unknown="ignore"), CAT)])
    return Pipeline([("pre", pre), ("m", Ridge(alpha=alpha))])


def make_hgb(leaves, iters, seed: int = SEED):
    pre = ColumnTransformer([("num", "passthrough", NUM),
                             ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT)])
    model = HistGradientBoostingRegressor(
        learning_rate=0.05,
        max_iter=iters,
        max_leaf_nodes=leaves,
        min_samples_leaf=30,
        l2_regularization=1.0,
        random_state=seed,
    )
    return Pipeline([("pre", pre), ("m", model)])


def cv_mae(factory, X, y, groups, k=5):
    errors = []
    n_splits = min(k, max(2, len(pd.unique(groups)) // 2))
    for train_idx, valid_idx in GroupKFold(n_splits=n_splits).split(X, y, groups):
        model = factory().fit(X.iloc[train_idx], y.iloc[train_idx])
        errors.append(mean_absolute_error(y.iloc[valid_idx], model.predict(X.iloc[valid_idx])))
    return float(np.mean(errors))


def metrics(y_true_log, y_pred_log):
    error = y_pred_log - y_true_log
    actual, pred = np.exp(y_true_log), np.exp(y_pred_log)
    return {
        "MAE_log": float(mean_absolute_error(y_true_log, y_pred_log)),
        "RMSE_log": float(np.sqrt(mean_squared_error(y_true_log, y_pred_log))),
        "R2_log": float(r2_score(y_true_log, y_pred_log)),
        "MdAPE_eur": float(np.median(np.abs(pred - actual) / actual)),
        "dentro_de_x1.5": float(np.mean(np.abs(error) < np.log(1.5))),
        "Spearman": (
            float(spearmanr(y_true_log, y_pred_log)[0])
            if np.std(y_true_log) > 0 and np.std(y_pred_log) > 0
            else float("nan")
        ),
    }


# --------------------------------------------------------------------------- backtest
def boot_diff(delta, flag, players, n=2000, seed=SEED):
    """Difference of means (flagged - rest) with a 95% CI, resampling players."""
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({"d": np.asarray(delta, float), "f": np.asarray(flag, bool), "p": np.asarray(players)})
    df["d_f"] = np.where(df["f"], df["d"], 0.0)
    df["n_f"] = df["f"].astype(int)
    df["d_r"] = np.where(~df["f"], df["d"], 0.0)
    df["n_r"] = (~df["f"]).astype(int)
    grouped = df.groupby("p")[["d_f", "n_f", "d_r", "n_r"]].sum().to_numpy()
    idx = rng.integers(0, len(grouped), size=(n, len(grouped)))
    sums = grouped[idx].sum(axis=1)
    ok = (sums[:, 1] > 0) & (sums[:, 3] > 0)
    diffs = sums[ok, 0] / sums[ok, 1] - sums[ok, 2] / sums[ok, 3]
    return float(diffs.mean()), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def backtest(test: pd.DataFrame, gap: pd.Series, label: str, top_share: float, stratify: bool = False):
    t = test.assign(gap=gap.values).dropna(subset=["market_value_next_year_eur"]).copy()
    t["delta"] = np.log(t["market_value_next_year_eur"]) - t["y"]
    band = pd.cut(t["age"], [0, 21, 24, 27, 30, 99], right=False)
    t["delta_adj"] = t["delta"] - t.groupby(band, observed=True)["delta"].transform("mean")
    if stratify:
        q = pd.qcut(t["market_value_in_eur"], 4, labels=False)
        t["flag"] = t["gap"] >= t.groupby(q)["gap"].transform(lambda x: x.quantile(1 - top_share))
    else:
        t["flag"] = t["gap"] >= t["gap"].quantile(1 - top_share)
    row = {
        "modelo": label,
        "dentro_de_tramo_valor": stratify,
        "top_share": top_share,
        "n_total": len(t),
        "n_marcados": int(t["flag"].sum()),
        "delta_medio_marcados": t.loc[t.flag, "delta"].mean(),
        "delta_medio_resto": t.loc[~t.flag, "delta"].mean(),
        "%suben_marcados": (t.loc[t.flag, "delta"] > 0).mean(),
        "%suben_resto": (t.loc[~t.flag, "delta"] > 0).mean(),
        "Spearman_gap_vs_delta": spearmanr(t["gap"], t["delta"])[0],
    }
    mean, low, high = boot_diff(t["delta"].values, t["flag"].values, t["player_id"].values)
    row.update({"dif_delta": mean, "IC95_inf": low, "IC95_sup": high})
    mean_adj, low_adj, high_adj = boot_diff(t["delta_adj"].values, t["flag"].values, t["player_id"].values)
    row.update({"dif_delta_ajust_edad": mean_adj, "IC95_inf_ajust": low_adj, "IC95_sup_ajust": high_adj})
    return row, t


# --------------------------------------------------------------------------- stats
def baseline_statistics(frame: pd.DataFrame) -> dict:
    """Distribution snapshot used by drift monitoring against the training data."""
    numeric = ["age", "minutes_played", "matches_played", "goals", "assists",
               "goals_per_90", "assists_per_90", "yellow_per_90", "red_cards", "market_value_in_eur"]
    stats: dict = {
        "n": len(frame),
        "generated_at": pd.Timestamp.now(tz="UTC").isoformat(),
        "numeric": {},
        "categorical": {},
    }
    for column in numeric:
        series = pd.to_numeric(frame[column], errors="coerce").dropna()
        if series.empty:
            continue
        stats["numeric"][column] = {
            "mean": float(series.mean()),
            "std": float(series.std(ddof=0)),
            "min": float(series.min()),
            "p25": float(series.quantile(0.25)),
            "median": float(series.median()),
            "p75": float(series.quantile(0.75)),
            "max": float(series.max()),
            "histogram": np.histogram(series, bins=10)[0].tolist(),
            "histogram_edges": np.histogram(series, bins=10)[1].tolist(),
        }
    for column in ("position", "sub_position", "competition_id"):
        if column in frame:
            counts = frame[column].astype(str).value_counts(normalize=True)
            stats["categorical"][column] = {str(k): float(v) for k, v in counts.items()}
    return stats


def _smoke_filter(frame: pd.DataFrame, per_season: int = 180) -> pd.DataFrame:
    parts = [group.head(per_season) for _, group in frame.groupby("season")]
    return pd.concat(parts, ignore_index=True)


# --------------------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description="Train and evaluate Football Intelligence")
    parser.add_argument("--gold", type=Path, default=GOLD_PATH)
    parser.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    parser.add_argument("--experiments-dir", type=Path, default=EXPERIMENTS_DIR)
    parser.add_argument("--run-name", default="train")
    parser.add_argument("--model", choices=["auto", "ridge", "hgb"], default="auto")
    parser.add_argument("--hgb-leaves", type=int, default=None, help="Override the HGB leaf grid (challenger runs)")
    parser.add_argument("--hgb-iters", type=int, default=None, help="Override the HGB iteration grid (challenger runs)")
    parser.add_argument("--smoke", action="store_true", help="Fast run with a subset (used by CI)")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)

    results_dir = Path(args.results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    data_info = verify_dataset(args.gold)
    data_version = str(data_info.get("version", "unversioned"))
    gold = pd.read_csv(args.gold, parse_dates=["reference_date", "valuation_date", "valuation_next_date"])
    if args.smoke:
        gold = _smoke_filter(gold)

    train_seasons = TRAIN_SEASONS
    tr_raw, te_raw = gold[gold.season.isin(train_seasons)], gold[gold.season == TEST_SEASON]
    if tr_raw.empty or te_raw.empty:
        raise SystemExit("The Gold dataset must contain training and test seasons")
    keep = set(tr_raw["competition_id"].value_counts().loc[lambda s: s >= MIN_LEAGUE_ROWS].index)
    if not keep:
        keep = set(tr_raw["competition_id"].dropna().unique())
    train, test = prepare(tr_raw, keep), prepare(te_raw, keep)
    Xtr, ytr, Xte, yte = train[FEATURES], train["y"], test[FEATURES], test["y"]

    params = {
        "model_family": args.model,
        "hgb_leaves": args.hgb_leaves,
        "hgb_iters": args.hgb_iters,
        "seed": args.seed,
        "data_version": data_version,
        "data_verified": bool(data_info.get("verified", False)),
        "gold_path": args.gold.as_posix(),
        "train_seasons": train_seasons,
        "test_season": TEST_SEASON,
        "scoring_season": SCORING_SEASON,
        "min_league_rows": MIN_LEAGUE_ROWS,
        "smoke": args.smoke,
        "n_train": len(train),
        "n_test": len(test),
        "sklearn": sklearn.__version__,
        "python": platform.python_version(),
    }
    run = start_run(params, name=args.run_name, root=args.experiments_dir)
    run.data_version = data_version
    print(f"run={run.run_id} train={len(train)} test={len(test)} leagues={sorted(keep)}")

    candidates: dict[str, object] = {
        "Baseline global": lambda: GroupMeanBaseline([]),
        "Baseline posicion x liga": lambda: GroupMeanBaseline(["position", "league_group"]),
    }
    for alpha in (1, 10, 100):
        candidates[f"Ridge(alpha={alpha})"] = (lambda a=alpha: make_ridge(a))
    if args.hgb_leaves is not None or args.hgb_iters is not None:
        leaves = args.hgb_leaves or 16
        iters = args.hgb_iters or 400
        candidates[f"HGB(leaves={leaves},iter={iters})"] = (
            lambda leaf=leaves, it=iters, seed=args.seed: make_hgb(leaf, it, seed)
        )
    else:
        for leaves in (8, 16):
            for iters in (200, 400):
                candidates[f"HGB(leaves={leaves},iter={iters})"] = (
                    lambda leaf=leaves, it=iters, seed=args.seed: make_hgb(leaf, it, seed)
                )

    if args.model == "ridge":
        candidates = {k: v for k, v in candidates.items() if not k.startswith("HGB")}
    elif args.model == "hgb":
        candidates = {k: v for k, v in candidates.items() if not k.startswith("Ridge")}

    cv = {name: cv_mae(factory, Xtr, ytr, train["player_id"]) for name, factory in candidates.items()}
    best_ridge = min((k for k in cv if k.startswith("Ridge")), key=cv.get, default=None)
    best_hgb = min((k for k in cv if k.startswith("HGB")), key=cv.get, default=None)
    print("CV MAE(log):", {k: round(v, 3) for k, v in cv.items()})

    finals = [name for name in ["Baseline global", "Baseline posicion x liga", best_ridge, best_hgb] if name]
    rows, preds = [], {}
    for name in finals:
        model = candidates[name]().fit(Xtr, ytr)
        preds[name] = model.predict(Xte)
        rows.append({"modelo": name, "CV_MAE_log_train": cv[name], **metrics(yte.values, preds[name])})
    comparison = pd.DataFrame(rows)
    comparison.to_csv(results_dir / "model_comparison.csv", index=False)
    run.log_artifact(results_dir / "model_comparison.csv")
    print(comparison.round(3).to_string(index=False))

    selectable = [name for name in (best_ridge, best_hgb) if name]
    if not selectable:
        selectable = ["Baseline posicion x liga"]
    chosen = min(selectable, key=cv.get)
    baseline_name = "Baseline posicion x liga"

    # Error analysis on the unseen test season.
    te = test.assign(pred_log=preds[chosen])
    te["err"] = te["pred_log"] - te["y"]
    te["abs_err"] = te["err"].abs()
    te["tier_valor"] = pd.qcut(te["market_value_in_eur"], 4, labels=["Q1 (más bajo)", "Q2", "Q3", "Q4 (más alto)"])
    te["tramo_edad"] = pd.cut(te["age"], [0, 21, 24, 27, 30, 99], right=False)
    parts = []
    for column in ["position", "league_group", "tier_valor", "tramo_edad"]:
        grouped = te.groupby(column, observed=True).agg(
            n=("err", "size"), MAE_log=("abs_err", "mean"), sesgo_medio_log=("err", "mean")
        )
        grouped.insert(0, "grupo", column)
        parts.append(grouped.reset_index().rename(columns={column: "valor"}))
    error_by_group = pd.concat(parts)
    error_by_group.to_csv(results_dir / "error_by_group.csv", index=False)
    run.log_artifact(results_dir / "error_by_group.csv")

    top_errors = te.loc[
        te.abs_err.nlargest(20).index,
        ["name", "position", "league_group", "age", "minutes_played", "goals", "assists",
         "market_value_in_eur", "pred_log", "err"],
    ].assign(valor_predicho_eur=lambda d: np.exp(d["pred_log"]).round(-3)).drop(columns="pred_log")
    top_errors.to_csv(results_dir / "top_errors.csv", index=False)
    run.log_artifact(results_dir / "top_errors.csv")

    # Utility backtest.
    bt_rows, bt_chosen = [], None
    for label, prediction in [(chosen, preds[chosen]), (baseline_name, preds[baseline_name])]:
        for stratify in (False, True):
            for share in (0.10, 0.20):
                row, flagged = backtest(test, pd.Series(prediction - yte.values), label, share, stratify)
                bt_rows.append(row)
                if label == chosen and share == 0.10 and not stratify:
                    bt_chosen = flagged
    backtest_df = pd.DataFrame(bt_rows)
    backtest_df.to_csv(results_dir / "backtest_infravalorados.csv", index=False)
    run.log_artifact(results_dir / "backtest_infravalorados.csv")
    print(backtest_df.round(3).to_string(index=False))

    bt_chosen["decil_gap"] = pd.qcut(bt_chosen["gap"], 10, labels=False, duplicates="drop") + 1
    deciles = bt_chosen.groupby("decil_gap").agg(
        n=("delta", "size"), delta_medio=("delta", "mean"), pct_suben=("delta", lambda s: (s > 0).mean())
    )
    deciles.to_csv(results_dir / "backtest_por_decil.csv")
    run.log_artifact(results_dir / "backtest_por_decil.csv")

    # Evaluation chart.
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    axes[0].scatter(np.exp(yte) / 1e6, np.exp(te["pred_log"]) / 1e6, s=6, alpha=.4)
    limit = [0.02, 250]
    axes[0].plot(limit, limit, "r--", lw=1)
    axes[0].set_xscale("log")
    axes[0].set_yscale("log")
    axes[0].set_xlabel("Valor real (M€)")
    axes[0].set_ylabel("Valor predicho (M€)")
    axes[0].set_title(f"{chosen} - test 2024/25")
    axes[1].bar(deciles.index, deciles["delta_medio"], color="#7a1f2b")
    axes[1].axhline(0, color="k", lw=.8)
    axes[1].set_xlabel("Decil de infravaloración (10 = más infravalorados)")
    axes[1].set_ylabel("Variación media log-valor a 1 año")
    axes[1].set_title("Backtest: de 2024/25 a 2025/26")
    plt.tight_layout()
    chart_path = results_dir / "evaluacion.png"
    plt.savefig(chart_path, dpi=130)
    plt.close()
    run.log_artifact(chart_path)

    # Final model and product ranking.
    full_raw = gold[gold.season.isin(train_seasons + [TEST_SEASON])]
    keep_final = set(full_raw["competition_id"].value_counts().loc[lambda s: s >= MIN_LEAGUE_ROWS].index)
    if not keep_final:
        keep_final = set(full_raw["competition_id"].dropna().unique())
    full = prepare(full_raw, keep_final)
    score_all = gold[gold.season == SCORING_SEASON]
    score = prepare(score_all[score_all["competition_id"].isin(keep_final)], keep_final)
    final = candidates[chosen]().fit(full[FEATURES], full["y"])
    rmse = float(comparison.loc[comparison.modelo == chosen, "RMSE_log"].iloc[0])
    scored = score.assign(pred_log=final.predict(score[FEATURES]))
    scored["predicted_value_eur"] = np.exp(scored["pred_log"]).round(-3)
    scored["undervaluation_score"] = (scored["pred_log"] - scored["y"]).round(3)
    scored["gap_eur"] = (scored["predicted_value_eur"] - scored["market_value_in_eur"]).round(-3)
    scored["signal_strength"] = pd.cut(
        scored["undervaluation_score"] / rmse, [-np.inf, 0.5, 1.0, np.inf], labels=["baja", "media", "alta"]
    )
    scored["rank_overall"] = scored["undervaluation_score"].rank(ascending=False, method="first").astype(int)
    scored["rank_in_position"] = scored.groupby("position")["undervaluation_score"].rank(
        ascending=False, method="first"
    ).astype(int)
    cols = [
        "player_id", "name", "season", "position", "sub_position", "competition_id", "age", "minutes_played",
        "goals", "assists", "market_value_in_eur", "predicted_value_eur", "gap_eur", "undervaluation_score",
        "signal_strength", "rank_overall", "rank_in_position",
    ]
    ranking = scored.sort_values("rank_overall")[cols]
    ranking.to_csv(results_dir / "ranking_infravalorados_2025_26.csv", index=False)
    run.log_artifact(results_dir / "ranking_infravalorados_2025_26.csv")

    top100 = scored.nlargest(100, "undervaluation_score")
    summary = {
        "sklearn": sklearn.__version__,
        "seed": args.seed,
        "run_id": run.run_id,
        "data_version": data_version,
        "data_verified": bool(data_info.get("verified", False)),
        "n_train": len(train),
        "n_test": len(test),
        "n_scoring": len(score),
        "n_scoring_excluidos_otras_ligas": int(len(score_all) - len(score)),
        "ligas_soportadas": sorted(keep_final),
        "modelo_elegido": chosen,
        "best_ridge": best_ridge,
        "best_hgb": best_hgb,
        "rmse_log_test_modelo_elegido": rmse,
        "valor_mediano_poblacion_eur": float(scored["market_value_in_eur"].median()),
        "valor_mediano_top100_eur": float(top100["market_value_in_eur"].median()),
        "top100_por_posicion": top100["position"].value_counts().to_dict(),
        "top100_senal": top100["signal_strength"].astype(str).value_counts().to_dict(),
    }
    (results_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    run.log_artifact(results_dir / "summary.json")

    chosen_metrics = metrics(yte.values, preds[chosen])
    run.model_name = chosen
    run.log_metrics({
        "cv_mae_log": cv[chosen],
        "mae_log": chosen_metrics["MAE_log"],
        "rmse_log": chosen_metrics["RMSE_log"],
        "r2_log": chosen_metrics["R2_log"],
        "mdape_eur": chosen_metrics["MdAPE_eur"],
        "spearman": chosen_metrics["Spearman"],
        "dentro_de_x1.5": chosen_metrics["dentro_de_x1.5"],
    })

    # Artifacts required by the registry and monitoring.
    run.save_model(final)
    required = {
        "signature.json": signature_document(),
        "data_version.json": data_info,
        "baseline_stats.json": baseline_statistics(train),
        "model_card_snippet.md": (
            f"# Model card (generada automáticamente)\n\n"
            f"- Ejecución: `{run.run_id}`\n- Modelo: `{chosen}`\n- Versión de datos: `{data_version}`\n"
            f"- Temporada de test: {TEST_SEASON}\n- MAE log: {chosen_metrics['MAE_log']:.4f}\n"
            f"- RMSE log: {chosen_metrics['RMSE_log']:.4f}\n"
            f"- MdAPE: {chosen_metrics['MdAPE_eur']:.1%}\n"
            f"- Uso previsto: solo cribado, no es una valoración de traspaso.\n"
        ),
    }
    for name, payload in required.items():
        run._write_json(name, payload) if name.endswith(".json") else run.write_artifact(name, payload)
    run.write_artifact("model_card_snippet.md", required["model_card_snippet.md"])

    print(json.dumps({**summary, "metrics": run.metrics}, indent=2, ensure_ascii=False))
    run.finish(
        "completed",
        model=chosen,
        data_version=data_version,
        signature=signature_document(),
        metrics=run.metrics,
        results_dir=_portable_path(results_dir),
    )
    return {"run_id": run.run_id, "run_dir": run.dir.as_posix(), "summary": summary, "metrics": run.metrics}


if __name__ == "__main__":
    main()
