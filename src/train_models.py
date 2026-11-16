"""
Football Intelligence - Entrega 3: Machine Learning

Problema: estimar el valor de mercado que "corresponde" a un jugador según su rendimiento,
edad, posición y liga. Si el valor estimado supera al valor actual de mercado, el jugador es
candidato a "infravalorado".

Entrada : data/gold/gold_player_seasons.csv   (Gold de la entrega 2, v2)
Salida  : results/  (métricas, comparación con baseline, errores, backtest, ranking del producto)

Validación (separación TEMPORAL, sin fugas):
    entrenamiento : temporadas 2021/22, 2022/23, 2023/24
    test          : temporada 2024/25
    puntuación    : temporada 2025/26 (modelo final reentrenado con 2021/22-2024/25)
La selección de hiperparámetros usa solo el entrenamiento (GroupKFold por jugador).

Uso:
    python src/train_models.py
"""
import json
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

SEED = 42
GOLD = Path("data/gold/gold_player_seasons.csv")
OUT = Path("results")
TRAIN_SEASONS, TEST_SEASON, SCORING_SEASON = [2021, 2022, 2023], 2024, 2025
MIN_LEAGUE_ROWS = 100          # ligas con menos filas en train -> "OTHER"

NUM = ["age", "age_sq", "minutes_played", "matches_played", "goals", "assists",
       "goals_per_90", "assists_per_90", "yellow_per_90", "red_cards"]
CAT = ["position", "sub_position", "league_group"]
FEATURES = NUM + CAT
FORBIDDEN = {"market_value_in_eur", "market_value_next_year_eur", "valuation_date", "valuation_next_date"}
assert not FORBIDDEN & set(FEATURES), "Data leakage: variable prohibida entre las features"


# ----------------------------------------------------------------------------- datos
def prepare(df: pd.DataFrame, league_keep: set) -> pd.DataFrame:
    d = df.copy()
    d["age_sq"] = d["age"] ** 2
    d["league_group"] = np.where(d["competition_id"].isin(league_keep), d["competition_id"], "OTHER")
    d["y"] = np.log(d["market_value_in_eur"])
    return d


# ----------------------------------------------------------------------------- modelos
class GroupMeanBaseline:
    """Baseline: media del log-valor por grupo (p. ej. posición x liga) en entrenamiento."""
    def __init__(self, keys):
        self.keys = keys

    def fit(self, X, y):
        d = X[self.keys].copy(); d["y"] = np.asarray(y)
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


def make_hgb(leaves, iters):
    pre = ColumnTransformer([("num", "passthrough", NUM),
                             ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT)])
    m = HistGradientBoostingRegressor(learning_rate=0.05, max_iter=iters, max_leaf_nodes=leaves,
                                      min_samples_leaf=30, l2_regularization=1.0, random_state=SEED)
    return Pipeline([("pre", pre), ("m", m)])


def cv_mae(factory, X, y, groups, k=5):
    errs = []
    for tr, va in GroupKFold(n_splits=k).split(X, y, groups):
        mdl = factory().fit(X.iloc[tr], y.iloc[tr])
        errs.append(mean_absolute_error(y.iloc[va], mdl.predict(X.iloc[va])))
    return float(np.mean(errs))


def metrics(y_true_log, y_pred_log):
    err = y_pred_log - y_true_log
    actual, pred = np.exp(y_true_log), np.exp(y_pred_log)
    return {
        "MAE_log": float(mean_absolute_error(y_true_log, y_pred_log)),
        "RMSE_log": float(np.sqrt(mean_squared_error(y_true_log, y_pred_log))),
        "R2_log": float(r2_score(y_true_log, y_pred_log)),
        "MdAPE_eur": float(np.median(np.abs(pred - actual) / actual)),
        "dentro_de_x1.5": float(np.mean(np.abs(err) < np.log(1.5))),
        "Spearman": float(spearmanr(y_true_log, y_pred_log)[0]) if np.std(y_pred_log) > 0 else float("nan"),
    }


# ----------------------------------------------------------------------------- backtest
def boot_diff(delta, flag, players, n=2000, seed=SEED):
    """Diferencia de medias (marcados - resto) con IC 95%, remuestreando JUGADORES (vectorizado)."""
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({"d": np.asarray(delta, float), "f": np.asarray(flag, bool), "p": np.asarray(players)})
    df["d_f"] = np.where(df["f"], df["d"], 0.0); df["n_f"] = df["f"].astype(int)
    df["d_r"] = np.where(~df["f"], df["d"], 0.0); df["n_r"] = (~df["f"]).astype(int)
    g = df.groupby("p")[["d_f", "n_f", "d_r", "n_r"]].sum().to_numpy()
    idx = rng.integers(0, len(g), size=(n, len(g)))
    sums = g[idx].sum(axis=1)                       # (n, 4)
    ok = (sums[:, 1] > 0) & (sums[:, 3] > 0)
    diffs = sums[ok, 0] / sums[ok, 1] - sums[ok, 2] / sums[ok, 3]
    return float(diffs.mean()), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def backtest(test: pd.DataFrame, gap: pd.Series, label: str, top_share: float, stratify: bool = False):
    t = test.assign(gap=gap.values).dropna(subset=["market_value_next_year_eur"]).copy()
    t["delta"] = np.log(t["market_value_next_year_eur"]) - t["y"]
    band = pd.cut(t["age"], [0, 21, 24, 27, 30, 99], right=False)
    t["delta_adj"] = t["delta"] - t.groupby(band, observed=True)["delta"].transform("mean")
    if stratify:   # top X% DENTRO de cada cuartil de valor de mercado (equivale a filtrar por presupuesto)
        q = pd.qcut(t["market_value_in_eur"], 4, labels=False)
        t["flag"] = t["gap"] >= t.groupby(q)["gap"].transform(lambda x: x.quantile(1 - top_share))
    else:
        t["flag"] = t["gap"] >= t["gap"].quantile(1 - top_share)
    row = {"modelo": label, "dentro_de_tramo_valor": stratify, "top_share": top_share, "n_total": len(t), "n_marcados": int(t["flag"].sum()),
           "delta_medio_marcados": t.loc[t.flag, "delta"].mean(), "delta_medio_resto": t.loc[~t.flag, "delta"].mean(),
           "%suben_marcados": (t.loc[t.flag, "delta"] > 0).mean(), "%suben_resto": (t.loc[~t.flag, "delta"] > 0).mean(),
           "Spearman_gap_vs_delta": spearmanr(t["gap"], t["delta"])[0]}
    m, lo, hi = boot_diff(t["delta"].values, t["flag"].values, t["player_id"].values)
    row.update({"dif_delta": m, "IC95_inf": lo, "IC95_sup": hi})
    m2, lo2, hi2 = boot_diff(t["delta_adj"].values, t["flag"].values, t["player_id"].values)
    row.update({"dif_delta_ajust_edad": m2, "IC95_inf_ajust": lo2, "IC95_sup_ajust": hi2})
    return row, t


# ----------------------------------------------------------------------------- main
def main():
    OUT.mkdir(exist_ok=True)
    gold = pd.read_csv(GOLD, parse_dates=["reference_date", "valuation_date", "valuation_next_date"])
    tr_raw, te_raw = gold[gold.season.isin(TRAIN_SEASONS)], gold[gold.season == TEST_SEASON]
    keep = set(tr_raw["competition_id"].value_counts().loc[lambda s: s >= MIN_LEAGUE_ROWS].index)
    train, test = prepare(tr_raw, keep), prepare(te_raw, keep)
    Xtr, ytr, Xte, yte = train[FEATURES], train["y"], test[FEATURES], test["y"]
    print(f"train={len(train)} test={len(test)} ligas={sorted(keep)}")

    # ---- 1) selección de hiperparámetros SOLO con entrenamiento
    cands = {"Baseline global": lambda: GroupMeanBaseline([]),
             "Baseline posicion x liga": lambda: GroupMeanBaseline(["position", "league_group"])}
    for a in (1, 10, 100):
        cands[f"Ridge(alpha={a})"] = (lambda a=a: make_ridge(a))
    for leaves in (8, 16):
        for iters in (200, 400):
            cands[f"HGB(leaves={leaves},iter={iters})"] = (lambda l=leaves, i=iters: make_hgb(l, i))
    cv = {k: cv_mae(f, Xtr, ytr, train["player_id"]) for k, f in cands.items()}
    best_ridge = min((k for k in cv if k.startswith("Ridge")), key=cv.get)
    best_hgb = min((k for k in cv if k.startswith("HGB")), key=cv.get)
    print("CV MAE(log):", {k: round(v, 3) for k, v in cv.items()})

    # ---- 2) evaluación fuera de entrenamiento (test 2024/25)
    finals = ["Baseline global", "Baseline posicion x liga", best_ridge, best_hgb]
    rows, preds = [], {}
    for name in finals:
        mdl = cands[name]().fit(Xtr, ytr)
        preds[name] = mdl.predict(Xte)
        rows.append({"modelo": name, "CV_MAE_log_train": cv[name], **metrics(yte.values, preds[name])})
    comp = pd.DataFrame(rows)
    comp.to_csv(OUT / "model_comparison.csv", index=False)
    print(comp.round(3).to_string(index=False))

    # El modelo se elige SOLO con la validación cruzada del entrenamiento (nunca con el test)
    chosen = min([best_ridge, best_hgb], key=cv.get)
    base_name = "Baseline posicion x liga"

    # ---- 3) análisis de errores (modelo elegido, test)
    te = test.assign(pred_log=preds[chosen]); te["err"] = te["pred_log"] - te["y"]; te["abs_err"] = te["err"].abs()
    te["tier_valor"] = pd.qcut(te["market_value_in_eur"], 4, labels=["Q1 (más bajo)", "Q2", "Q3", "Q4 (más alto)"])
    te["tramo_edad"] = pd.cut(te["age"], [0, 21, 24, 27, 30, 99], right=False)
    parts = []
    for col in ["position", "league_group", "tier_valor", "tramo_edad"]:
        g = te.groupby(col, observed=True).agg(n=("err", "size"), MAE_log=("abs_err", "mean"), sesgo_medio_log=("err", "mean"))
        g.insert(0, "grupo", col); parts.append(g.reset_index().rename(columns={col: "valor"}))
    pd.concat(parts).to_csv(OUT / "error_by_group.csv", index=False)
    te.loc[te.abs_err.nlargest(20).index, ["name", "position", "league_group", "age", "minutes_played", "goals", "assists",
                                           "market_value_in_eur", "pred_log", "err"]] \
        .assign(valor_predicho_eur=lambda d: np.exp(d["pred_log"]).round(-3)).drop(columns="pred_log") \
        .to_csv(OUT / "top_errors.csv", index=False)

    # ---- 4) backtest de utilidad: ¿suben más de valor los marcados como infravalorados?
    bt_rows, bt_chosen = [], None
    for label, p in [(chosen, preds[chosen]), (base_name, preds[base_name])]:
        for strat in (False, True):
            for share in (0.10, 0.20):
                r, t = backtest(test, pd.Series(p - yte.values), label, share, strat)
                bt_rows.append(r)
                if label == chosen and share == 0.10 and not strat:
                    bt_chosen = t
    bt = pd.DataFrame(bt_rows); bt.to_csv(OUT / "backtest_infravalorados.csv", index=False)
    print(bt.round(3).to_string(index=False))
    bt_chosen["decil_gap"] = pd.qcut(bt_chosen["gap"], 10, labels=False, duplicates="drop") + 1
    dec = bt_chosen.groupby("decil_gap").agg(n=("delta", "size"), delta_medio=("delta", "mean"), pct_suben=("delta", lambda s: (s > 0).mean()))
    dec.to_csv(OUT / "backtest_por_decil.csv")

    # ---- 5) gráficos
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    ax[0].scatter(np.exp(yte) / 1e6, np.exp(te["pred_log"]) / 1e6, s=6, alpha=.4)
    lim = [0.02, 250]; ax[0].plot(lim, lim, "r--", lw=1); ax[0].set_xscale("log"); ax[0].set_yscale("log")
    ax[0].set_xlabel("Valor real (M€)"); ax[0].set_ylabel("Valor predicho (M€)"); ax[0].set_title(f"{chosen} - test 2024/25")
    ax[1].bar(dec.index, dec["delta_medio"], color="#7a1f2b"); ax[1].axhline(0, color="k", lw=.8)
    ax[1].set_xlabel("Decil de infravaloración (10 = más infravalorados)"); ax[1].set_ylabel("Variación media log-valor a 1 año")
    ax[1].set_title("Backtest: de 2024/25 a 2025/26")
    plt.tight_layout(); plt.savefig(OUT / "evaluacion.png", dpi=130); plt.close()

    # ---- 6) modelo final y salida para el producto (temporada 2025/26)
    full_raw = gold[gold.season.isin(TRAIN_SEASONS + [TEST_SEASON])]
    keep_f = set(full_raw["competition_id"].value_counts().loc[lambda s: s >= MIN_LEAGUE_ROWS].index)
    full = prepare(full_raw, keep_f)
    score_all = gold[gold.season == SCORING_SEASON]
    # El producto solo puntúa ligas con datos de entrenamiento suficientes (el grupo OTHER se estima mal)
    score = prepare(score_all[score_all["competition_id"].isin(keep_f)], keep_f)
    final = cands[chosen]().fit(full[FEATURES], full["y"])
    rmse = float(comp.loc[comp.modelo == chosen, "RMSE_log"].iloc[0])
    s = score.assign(pred_log=final.predict(score[FEATURES]))
    s["predicted_value_eur"] = np.exp(s["pred_log"]).round(-3)
    s["undervaluation_score"] = (s["pred_log"] - s["y"]).round(3)            # log(predicho/actual)
    s["gap_eur"] = (s["predicted_value_eur"] - s["market_value_in_eur"]).round(-3)
    s["signal_strength"] = pd.cut(s["undervaluation_score"] / rmse, [-np.inf, 0.5, 1.0, np.inf], labels=["baja", "media", "alta"])
    s["rank_overall"] = s["undervaluation_score"].rank(ascending=False, method="first").astype(int)
    s["rank_in_position"] = s.groupby("position")["undervaluation_score"].rank(ascending=False, method="first").astype(int)
    cols = ["player_id", "name", "season", "position", "sub_position", "competition_id", "age", "minutes_played",
            "goals", "assists", "market_value_in_eur", "predicted_value_eur", "gap_eur", "undervaluation_score",
            "signal_strength", "rank_overall", "rank_in_position"]
    s.sort_values("rank_overall")[cols].to_csv(OUT / "ranking_infravalorados_2025_26.csv", index=False)

    top100 = s.nlargest(100, "undervaluation_score")
    summary_extra = {"valor_mediano_poblacion_eur": float(s["market_value_in_eur"].median()),
                     "valor_mediano_top100_eur": float(top100["market_value_in_eur"].median()),
                     "top100_por_posicion": top100["position"].value_counts().to_dict(),
                     "top100_senal": top100["signal_strength"].astype(str).value_counts().to_dict()}
    summary = {"sklearn": sklearn.__version__, "seed": SEED, "n_train": len(train), "n_test": len(test),
               "n_scoring": len(score), "n_scoring_excluidos_otras_ligas": int(len(score_all) - len(score)), "ligas_soportadas": sorted(keep_f), "modelo_elegido": chosen, "best_ridge": best_ridge, "best_hgb": best_hgb,
               "rmse_log_test_modelo_elegido": rmse, **summary_extra}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
