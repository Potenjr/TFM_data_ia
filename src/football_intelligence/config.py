"""Central configuration and path resolution for Football Intelligence.

All paths are resolved from the repository root so that scripts behave the same
when executed from the repository root, from ``scripts/`` or from an installed
wheel. Environment variables can override the main locations, which is what the
Docker image and the CI smoke test use.
"""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_NAME = "football-intelligence"
__version__ = "1.0.0"


def _looks_like_project(path: Path) -> bool:
    """True when *path* contains the artifacts this project needs at runtime."""
    return (path / "data").is_dir() or (path / "models").is_dir() or (path / "pyproject.toml").is_file()


def _root() -> Path:
    env = os.getenv("FI_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    # Editable install: src/football_intelligence/config.py -> repository root.
    package_root = Path(__file__).resolve().parents[2]
    if _looks_like_project(package_root):
        return package_root
    # Installed wheel (Docker, PyPI): resolve from the working directory.
    return Path.cwd().resolve()


ROOT = _root()
DATA_DIR = Path(os.getenv("FI_DATA_DIR", ROOT / "data"))
GOLD_PATH = Path(os.getenv("FI_GOLD_PATH", DATA_DIR / "gold" / "gold_player_seasons.csv"))
BRONZE_DIR = Path(os.getenv("FI_BRONZE_DIR", DATA_DIR / "bronze"))
DATA_VERSION_MANIFEST = Path(os.getenv("FI_DATA_MANIFEST", DATA_DIR / "versions" / "manifest.json"))

RESULTS_DIR = Path(os.getenv("FI_RESULTS_DIR", ROOT / "results"))
EXPERIMENTS_DIR = Path(os.getenv("FI_EXPERIMENTS_DIR", ROOT / "experiments"))
MODELS_DIR = Path(os.getenv("FI_MODELS_DIR", ROOT / "models"))
REGISTRY_DIR = Path(os.getenv("FI_REGISTRY_DIR", MODELS_DIR / "registry"))
CANDIDATES_DIR = Path(os.getenv("FI_CANDIDATES_DIR", MODELS_DIR / "candidates"))
LOGS_DIR = Path(os.getenv("FI_LOGS_DIR", ROOT / "logs"))
REPORTS_DIR = Path(os.getenv("FI_REPORTS_DIR", ROOT / "reports"))
RANKING_PATH = Path(os.getenv("FI_RANKING_PATH", RESULTS_DIR / "ranking_infravalorados_2025_26.csv"))

# Model / training constants
SEED = 42
TRAIN_SEASONS = [2021, 2022, 2023]
TEST_SEASON = 2024
SCORING_SEASON = 2025
MIN_LEAGUE_ROWS = 100
MODEL_ALIASES = ("baseline", "champion", "challenger")
DEFAULT_MODEL_ALIAS = os.getenv("FI_MODEL_ALIAS", "champion")

# Inference / API
API_HOST = os.getenv("FI_API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("FI_API_PORT", "8000"))
LATENCY_BUDGET_MS = float(os.getenv("FI_LATENCY_BUDGET_MS", "1500"))

# Observability
DRIFT_PSI_THRESHOLD = float(os.getenv("FI_DRIFT_PSI_THRESHOLD", "0.20"))
DRIFT_KS_ALPHA = float(os.getenv("FI_DRIFT_KS_ALPHA", "0.05"))
ALERT_LATENCY_P95_MS = float(os.getenv("FI_ALERT_LATENCY_P95_MS", "1000"))
ALERT_ERROR_RATE = float(os.getenv("FI_ALERT_ERROR_RATE", "0.05"))

def ensure_directories() -> None:
    """Create writable runtime directories on demand (no import-time side effects)."""
    for directory in (RESULTS_DIR, EXPERIMENTS_DIR, MODELS_DIR, REGISTRY_DIR, LOGS_DIR, REPORTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
