# Unit tests for the Elo maths, checked against values computed by hand.
import pytest

from app.prediction.elo_math import (
    expected_home_score,
    actual_home_score,
    k_factor,
    rating_change,
    outcome_probabilities,
)


def test_expected_home_score_matches_known_values():
    """Equal teams, a 400-point favourite, and equal teams with home advantage."""
    assert expected_home_score(1000, 1000, 0) == pytest.approx(0.5, abs=1e-3)
    assert expected_home_score(1400, 1000, 0) == pytest.approx(0.9091, abs=1e-3)
    assert expected_home_score(1000, 1000, 45) == pytest.approx(0.5644, abs=1e-3)


def test_actual_home_score_matches_known_values():
    """Home win, draw, away win."""
    assert actual_home_score(3, 1) == 1.0
    assert actual_home_score(3, 3) == 0.5
    assert actual_home_score(0, 2) == 0.0


def test_k_factor_matches_known_values():
    """The 30th match still uses the bigger K, the 31st does not."""
    assert k_factor(2, 30, 40, 20) == 40
    assert k_factor(29, 30, 40, 20) == 40
    assert k_factor(30, 30, 40, 20) == 20
    assert k_factor(2909, 30, 40, 10) == 10


def test_rating_change_matches_known_values():
    """A favourite gains little for a win and loses a lot for a defeat."""
    assert rating_change(0.8038, 1.0, 20) == pytest.approx(3.924, abs=1e-3)
    assert rating_change(0.8038, 0.0, 20) == pytest.approx(-16.076, abs=1e-3)


def test_outcome_probabilities_matches_known_values():
    """Equal teams, then a clear favourite."""
    assert outcome_probabilities(0.5, 1.2) == pytest.approx(
        (0.35, 0.30, 0.35), abs=1e-3
    )
    # Unequal teams, so swapping home win and away win would fail.
    assert outcome_probabilities(0.8, 1.2) == pytest.approx(
        (0.704, 0.192, 0.104), abs=1e-3
    )


def test_outcome_probabilities_sums_to_one():
    """One of the three outcomes always happens."""
    assert sum(outcome_probabilities(0.789, 1.5)) == pytest.approx(1.0)
