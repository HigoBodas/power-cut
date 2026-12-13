import pytest

from hypecut.scoring.engine_c import composition_score, EngineC


def test_composition_score_is_highest_at_rule_of_thirds_intersection():
    on_thirds = composition_score(1 / 3, 1 / 3)
    dead_center = composition_score(0.5, 0.5)

    assert on_thirds > dead_center


def test_composition_score_is_bounded_between_zero_and_one():
    assert 0.0 <= composition_score(0.0, 0.0) <= 1.0
    assert 0.0 <= composition_score(1.0, 1.0) <= 1.0


def test_engine_c_name_is_in_portuguese():
    assert EngineC.name == "Motor C — Avançado"
