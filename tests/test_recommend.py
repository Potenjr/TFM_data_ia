"""Pruebas del ranking del producto y de los filtros. Ejecutar: pytest -q"""
import pandas as pd
import pytest

from football_intelligence.recommend import RANKING, recommend

rk = pd.read_csv(RANKING)


def test_ranking_sin_nulos_ni_duplicados():
    assert rk["player_id"].is_unique
    assert not rk[["name", "market_value_in_eur", "predicted_value_eur", "signal_strength"]].isna().any().any()
    assert (rk["market_value_in_eur"] > 0).all() and (rk["predicted_value_eur"] > 0).all()


def test_alcance_posiciones_y_senal():
    assert set(rk["position"]) <= {"Attack", "Midfield"}
    assert set(rk["signal_strength"]) <= {"alta", "media", "baja"}


@pytest.mark.parametrize("pos", ["Attack", "Midfield"])
def test_filtros_se_respetan_y_orden_descendente(pos):
    out = recommend(pos, 3e6, 20, 1500, 30, ranking=rk)
    assert len(out) > 0
    full = rk.loc[out.index]
    assert (full["position"] == pos).all() and (out["market_value_in_eur"] <= 3e6).all()
    assert (out["minutes_played"] >= 1500).all() and (out["age"] <= 30).all()
    assert out["undervaluation_score"].is_monotonic_decreasing


def test_filtros_imposibles_devuelven_vacio():
    assert recommend("Attack", 1, 5, 450, ranking=rk).empty
