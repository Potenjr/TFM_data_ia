"""Shared fixtures for the test suite."""
from __future__ import annotations

import pytest

from football_intelligence.schemas import PlayerFeatures


@pytest.fixture
def sample_player() -> PlayerFeatures:
    return PlayerFeatures(
        name="Júnior Brumado",
        position="Attack",
        sub_position="Centre-Forward",
        competition_id="DK1",
        age=27.13,
        matches_played=30,
        minutes_played=1992,
        goals=16,
        assists=2,
        yellow_cards=3,
        red_cards=0,
        market_value_in_eur=800_000,
    )


@pytest.fixture
def sample_payload(sample_player) -> dict:
    return sample_player.model_dump()
