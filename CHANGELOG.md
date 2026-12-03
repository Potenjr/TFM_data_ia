# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-03

### Added

- Installable `football_intelligence` package with console entry points
  (`fi-train`, `fi-predict`, `fi-recommend`, `fi-serve`, `fi-data`).
- Bronze → Silver → Gold pipeline with schema checks, leakage guards and a
  SHA-256 data manifest (`data/versions/manifest.json`).
- Experiment tracking under `experiments/` and a local model registry with
  immutable versions, aliases and promotion gates.
- FastAPI inference service (`/health`, `/model`, `/predict`, `/predict/batch`,
  `/metrics`, `/version`) with JSON logs and Prometheus metrics.
- Streamlit product dashboard and monitoring dashboard.
- PSI/KS drift detection, log-derived metrics, alert rules and scheduled
  retraining scripts.
- Multi-container Docker Compose stack and Kubernetes manifests with probes and
  CronJobs.
- GitHub Actions CI (lint, tests, coverage, dependency audit, secret scan, smoke
  training, container health) and a tag-triggered release workflow.
- Documentation: architecture, model card, API, model management, deployment,
  observability, retraining, reproducibility, publishing and operation evidence.

### Changed

- The champion model is `v2` (HGB, 16 leaves, 800 iterations), promoted over
  `v1` by a lower MdAPE (0.4498 vs 0.4536).

### Fixed

- `.gitattributes` keeps the data CSVs byte-exact, so the Gold dataset hashes
  identically on Windows and Linux and the integrity test passes on CI.
- The recommendation tests import the installed `football_intelligence` package
  instead of the non-installable `src` directory.

[1.0.0]: https://github.com/Potenjr/TFM_data_ia/releases/tag/v1.0.0
