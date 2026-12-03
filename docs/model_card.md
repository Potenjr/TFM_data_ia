# Model card — Football Intelligence market-value model

| Field | Value |
|---|---|
| Model name | `football-intelligence-market-value` |
| Registry champion | `v2` — `HGB(leaves=16,iter=800)` |
| Registry baseline | `v1` — `HGB(leaves=16,iter=400)` |
| Owner | Adrián Potenciano (TFM) |
| License | MIT (code); data source CC0-1.0 |
| Last updated | 2026-12-03 |
| Task | Supervised regression: `log(market_value_in_eur)` |
| Inference type | Batch (ranking) + online (FastAPI) |

## Intended use

Football Intelligence is a **screening tool for scouting**. Given a position and
a budget, it produces a shortlist of players whose estimated market value is
higher than their current Transfermarkt value. It helps a sporting director or
scout decide **who to watch**, not how much to pay.

**Users:** sporting directors, scouts and analysts at clubs with limited scouting
budgets. **Decision supported:** prioritise which players deserve live
observation.

## Out-of-scope use

- Not a transfer valuation, contract offer or salary recommendation.
- Not a prediction of future performance, injuries or potential.
- Not valid for goalkeepers or defenders (they are excluded from the data).
- Not valid for leagues outside the 14 supported domestic leagues.
- Not a replacement for watching the player or for medical/background checks.

## Training data

| Item | Detail |
|---|---|
| Source | [Transfermarkt datasets](https://github.com/dcaribou/transfermarkt-datasets) (David Cariboo), CC0-1.0 |
| Unit | One player-season (`player_id` + `season`) |
| Coverage | 2021/22–2025/26, Attack and Midfield, 14 domestic leagues |
| Rows | 13,946 player-seasons (Gold v1) |
| Training seasons | 2021/22, 2022/23, 2023/24 — 8,235 rows |
| Test season (never seen) | 2024/25 — 2,747 rows |
| Product scoring season | 2025/26 — 2,833 rows |
| Data version | `gold-2025-26-v1`, SHA-256 `74a10d8c…36d35` in `data/versions/manifest.json` |
| Target | `log(market_value_in_eur)` at 30 June of the season |
| Features | age, age², minutes, matches, goals, assists, goals/90, assists/90, yellows/90, reds, position, sub-position, league group |
| Forbidden features | current and next-year market value, valuation dates (leakage guard in `train.py`) |

## Model and validation

Model family: `HistGradientBoostingRegressor` (learning rate 0.05, 16 leaves,
800 iterations, min 30 samples per leaf, L2 1.0, seed 42). It is wrapped in a
scikit-learn pipeline with one-hot encoding for categorical features.

Hyperparameters were selected with `GroupKFold` by player on the **training
seasons only**. The test season 2024/25 was never used for selection.

### Champion (v2) metrics on the unseen 2024/25 season

| Metric | Value |
|---|---:|
| MAE (log) | 0.589 |
| RMSE (log) | 0.761 |
| R² (log) | 0.758 |
| Median absolute percentage error (MdAPE) | 44.98 % |
| Predictions within ×1.5 of real value | 44.2 % |
| Spearman correlation | 0.859 |
| Baseline MAE (position × league) | 0.927 |
| Improvement over baseline | 36.4 % lower MAE |

### Utility backtest (2024/25 → 2025/26)

Players flagged in the top 10 % of undervaluation inside each value quartile
changed their market value by **+0.043 log points** on average versus **−0.094**
for the rest; difference **+0.137** (95 % CI 0.066–0.214). The signal is real
but moderate; it is strongest at the extremes, not between adjacent players.

## Limitations and risks

1. **High absolute error.** The typical error is around 45 %. Use it to shortlist,
   not to value.
2. **Shrinkage toward the mean.** Low-value players are overestimated and
   high-value players underestimated. Always filter by budget and compare inside
   a value band.
3. **Narrow feature set.** Only goals, assists, cards, minutes, age, position and
   league are observed. Defensive work, build-up play, potential, injuries and
   contract situation are invisible.
4. **League coverage.** Only leagues with at least 100 training rows are scored;
   the `OTHER` group is estimated badly and is excluded from the product.
5. **Market label.** The target is Transfermarkt's collective estimate, not a
   real transfer fee.
6. **No individual fairness guarantee.** The model may reproduce market biases
   by league, age or nationality proxies; it must not be used to rank people
   outside the scouting context.

## Monitoring and maintenance

- Structured inference logs are written as JSON lines (`logs/inference.jsonl`).
- Request volume, error rate and p50/p95 latency are derived from logs and
  exposed at `GET /metrics`.
- Feature drift is measured with PSI and KS against the training baseline
  (`scripts/check_drift.py`, `reports/drift_report.json`).
- Retraining and promotion are defined in `docs/retraining.md` and
  `docs/model_management.md`. A challenger only becomes champion if it improves
  the chosen metric (MdAPE for the product).

## Ethical and legal notes

The dataset is CC0-1.0. The model is a decision-support tool; a human must review
every shortlist before any sporting or financial decision. Do not use it to
make automated decisions about individuals or to infer sensitive attributes.

## Signature

The machine-readable input/output contract is stored with every version at
`models/registry/<v>/signature.json` and served at `GET /model`. It requires
typed player-season fields (`position`, `sub_position`, `competition_id`, `age`,
`matches_played`, `minutes_played`, `goals`, `assists`, `yellow_cards`,
`red_cards`) and optionally `market_value_in_eur` to compute the signal.
