"""Typed contract tests for request validation and feature derivation."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from football_intelligence.schemas import (
    MODEL_FEATURES,
    PlayerFeatures,
    features_from,
    signature_document,
)


def test_features_from_derives_ratios(sample_player):
    features = features_from(sample_player)
    assert set(features) == set(MODEL_FEATURES)
    assert features["age_sq"] == pytest.approx(sample_player.age**2)
    assert features["goals_per_90"] == pytest.approx(16 / (1992 / 90), rel=1e-3)
    assert features["league_group"] == "DK1"


def test_rejects_out_of_range_age():
    with pytest.raises(ValidationError):
        PlayerFeatures(
            position="Attack", sub_position="Centre-Forward", competition_id="ES1",
            age=99, matches_played=10, minutes_played=900, goals=1, assists=0,
            yellow_cards=0, red_cards=0,
        )


def test_rejects_extra_fields():
    with pytest.raises(ValidationError):
        PlayerFeatures(
            position="Attack", sub_position="Centre-Forward", competition_id="ES1",
            age=24, matches_played=10, minutes_played=900, goals=1, assists=0,
            yellow_cards=0, red_cards=0, secret_leak="x",
        )


def test_rejects_impossible_minutes():
    with pytest.raises(ValidationError):
        PlayerFeatures(
            position="Attack", sub_position="Centre-Forward", competition_id="ES1",
            age=24, matches_played=1, minutes_played=900, goals=1, assists=0,
            yellow_cards=0, red_cards=0,
        )


def test_signature_documents_input_and_output():
    signature = signature_document()
    assert "input" in signature and "output" in signature
    assert "market_value_in_eur" in signature["input"]["properties"]
    assert signature["model_features"] == MODEL_FEATURES
