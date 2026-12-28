# Unit tests for the Elo model, on a small league stored in the in-memory database.
import numpy as np
import pytest

from app.prediction.elo_model import EloModel
from tests.test_elo_ratings import add_league_and_teams, add_match


def add_season_dominated_by_team_1(db_session):
    """Team 1 wins 8 of 10 matches, so both decisive outcomes and draws exist."""
    add_league_and_teams(db_session)
    for day in range(1, 9):
        add_match(db_session, day, 1, 2, home_goals=3, away_goals=0, day=day)
    add_match(db_session, 9, 1, 2, home_goals=1, away_goals=1, day=9)
    add_match(db_session, 10, 1, 2, home_goals=0, away_goals=1, day=10)
    db_session.commit()


def test_probabilities_sum_to_one_and_favour_the_stronger_team(db_session):
    """The better team is the favourite at home and away."""
    add_season_dominated_by_team_1(db_session)
    model = EloModel(db_session, 39, 2024)

    home_win, draw, away_win = model.probabilities(1, 2)
    assert home_win + draw + away_win == pytest.approx(1.0)
    assert home_win > away_win

    home_win, _, away_win = model.probabilities(2, 1)
    assert away_win > home_win


def test_sample_draws_a_score_that_really_happened(db_session):
    """Scores come from past matches, seen from either side."""
    add_season_dominated_by_team_1(db_session)
    model = EloModel(db_session, 39, 2024)
    rng = np.random.default_rng(1)

    for _ in range(50):
        assert model.sample(1, 2, rng) in {(3, 0), (0, 3), (1, 1), (0, 1), (1, 0)}


def test_sample_many_follows_the_probabilities(db_session):
    """Over many seasons the drawn results match 1/X/2."""
    add_season_dominated_by_team_1(db_session)
    model = EloModel(db_session, 39, 2024)

    results = model.sample_many([(1, 2), (2, 1)], np.random.default_rng(1), 20000)

    assert results.shape == (20000, 2, 2)
    for match, (home_id, away_id) in enumerate([(1, 2), (2, 1)]):
        difference = results[:, match, 0] - results[:, match, 1]
        drawn = (
            (difference > 0).mean(),
            (difference == 0).mean(),
            (difference < 0).mean(),
        )
        expected = model.probabilities(home_id, away_id)
        assert drawn == pytest.approx(expected, abs=0.02)


def test_same_seed_gives_the_same_results(db_session):
    """The model uses only the generator it is given."""
    add_season_dominated_by_team_1(db_session)
    model = EloModel(db_session, 39, 2024)

    first = model.sample_many([(1, 2)], np.random.default_rng(7), 100)
    second = model.sample_many([(1, 2)], np.random.default_rng(7), 100)

    assert (first == second).all()


def test_too_little_history_raises(db_session):
    """No matches at all, then matches without a single draw."""
    add_league_and_teams(db_session)
    db_session.commit()
    with pytest.raises(ValueError):
        EloModel(db_session, 39, 2024)

    add_match(db_session, 1, 1, 2, home_goals=2, away_goals=0)
    db_session.commit()
    with pytest.raises(ValueError):
        EloModel(db_session, 39, 2024)
