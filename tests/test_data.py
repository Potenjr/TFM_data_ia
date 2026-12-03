"""Data contract tests: schema, ranges, integrity and versioning."""
from __future__ import annotations

import json

import pandas as pd
import pytest

from football_intelligence.config import GOLD_PATH
from football_intelligence.data import validate_gold
from football_intelligence.data_version import (
    DataIntegrityError,
    load_manifest,
    sha256_file,
    verify_dataset,
)

REQUIRED_COLUMNS = {
    "player_id", "name", "season", "reference_date", "position", "sub_position",
    "competition_id", "age", "matches_played", "minutes_played", "goals", "assists",
    "yellow_cards", "red_cards", "goals_per_90", "assists_per_90", "yellow_per_90",
    "valuation_date", "market_value_in_eur", "valuation_next_date", "market_value_next_year_eur",
}


@pytest.fixture(scope="module")
def gold() -> pd.DataFrame:
    return pd.read_csv(GOLD_PATH, parse_dates=["reference_date", "valuation_date", "valuation_next_date"])


def test_gold_schema_and_shape(gold):
    assert REQUIRED_COLUMNS <= set(gold.columns)
    assert len(gold) > 10_000
    assert set(gold["season"]) == {2021, 2022, 2023, 2024, 2025}


def test_gold_quality_checks_pass(gold):
    checks = validate_gold(gold)
    assert all(checks.values())
    assert len(checks) == 12


def test_gold_ranges_and_integrity(gold):
    assert gold["player_id"].notna().all()
    assert not gold.duplicated(["player_id", "season"]).any()
    assert gold["age"].between(15, 45).all()
    assert (gold["minutes_played"] >= 450).all()
    assert (gold["market_value_in_eur"] > 0).all()
    assert (gold["goals"] >= 0).all() and (gold["assists"] >= 0).all()
    assert set(gold["position"]) <= {"Attack", "Midfield"}


def test_manifest_matches_file_hash():
    manifest = load_manifest()
    assert manifest["version"].startswith("gold-")
    file_info = manifest["files"][0]
    assert file_info["sha256"] == sha256_file(GOLD_PATH)
    assert file_info["rows"] == sum(1 for _ in GOLD_PATH.open(encoding="utf-8")) - 1


def test_verify_dataset_returns_version():
    info = verify_dataset(GOLD_PATH)
    assert info["verified"] is True
    assert info["version"] == load_manifest()["version"]


def test_manifest_detects_tampering(tmp_path):
    fake_gold = tmp_path / "gold.csv"
    fake_gold.write_text("player_id,season\n1,2021\n", encoding="utf-8")
    manifest = {
        "version": "gold-test",
        "files": [{"path": "gold.csv", "sha256": "0" * 64}],
    }
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(DataIntegrityError):
        verify_dataset(fake_gold, manifest_path)
