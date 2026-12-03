# Contributing

Thanks for improving Football Intelligence. This is a small, reproducible MLOps
project; the contribution rules are deliberately simple.

## Development setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
ruff check .
```

## Branching and pull requests

1. Branch from `main`: `git switch -c feat/<short-description>`.
2. Keep changes focused and add tests for new behaviour.
3. Run the same gates as CI before opening a PR:

```bash
ruff check .
pytest -q                    # enforces the coverage threshold in pyproject.toml
pip-audit -r requirements.txt
detect-secrets scan --baseline .secrets.baseline
python scripts/smoke_train.py
```

4. Open a PR. The `CI` workflow must be green; it is configured as a required
   check on `main` (see `docs/git_workflow.md`).

## Data and model changes

- Never commit raw `data/bronze/` files (they are large and reproducible from
  the public source).
- If `data/gold/` changes intentionally, regenerate the manifest:
  `python -c "from football_intelligence.data_version import build_manifest, write_manifest; from football_intelligence.config import GOLD_PATH; write_manifest(build_manifest(GOLD_PATH))"`
  and include the new `data/versions/manifest.json`.
- New models are registered as a **challenger**, never edited in place. Promotion
  is metric-driven through `scripts/promote_model.py` (see `docs/model_management.md`).
- Do not commit secrets, tokens or credentials. `detect-secrets` runs in CI.

## Style

- Python 3.12, type hints where they add clarity.
- Ruff is the linter/formatter gate (`ruff check .`).
- Public functions get a short docstring; complex decisions get a comment
  explaining the trade-off, not the syntax.
