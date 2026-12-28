# Unit tests for building Elo ratings from stored matches.
from datetime import datetime

import pytest

from app.database import tables
from app.prediction.elo_ratings import EloRatings, counts_for_elo


def add_league_and_teams(db_session):
    """One league (id 39) with two teams (ids 1 and 2)."""
    db_session.add(tables.League(id=39, name="Premier League", country="England"))
    db_session.add(tables.Team(id=1, name="Team 1", country="England"))
    db_session.add(tables.Team(id=2, name="Team 2", country="England"))


def add_match(
    db_session,
    fixture_id,
    home_id,
    away_id,
    home_goals,
    away_goals,
    season=2024,
    day=1,
    round_name="Regular Season - 1",
    status="FT",
):
    """One match of league 39, played in August of the given season."""
    db_session.add(
        tables.Fixture(
            id=fixture_id,
            league_id=39,
            season=season,
            round=round_name,
            date=datetime(season, 8, day, 18, 0),
            home_team_id=home_id,
            away_team_id=away_id,
            status=status,
            home_goals=home_goals,
            away_goals=away_goals,
        )
    )


def test_counts_for_elo_by_competition_and_round():
    """Leagues, European cups, and competitions counted from the quarter-finals."""
    assert counts_for_elo(39, "Regular Season - 5") is True
    assert counts_for_elo(78, "Relegation Round") is False
    assert counts_for_elo(2, "League Stage - 3") is True
    assert counts_for_elo(2, "2nd Qualifying Round") is False
    assert counts_for_elo(848, "Round of 16") is False
    assert counts_for_elo(45, "Quarter-finals") is True


def test_one_match_moves_both_ratings(db_session):
    """Two new teams, home side loses 1:6."""
    add_league_and_teams(db_session)
    add_match(db_session, 1, home_id=1, away_id=2, home_goals=1, away_goals=6)
    db_session.commit()

    elo = EloRatings(db_session, 2024)

    assert elo.get_rating(1) == pytest.approx(977.4, abs=0.1)
    assert elo.get_rating(2) == pytest.approx(1022.6, abs=0.1)
    assert elo.get_matches_played(1) == 1
    assert elo.get_matches_played(2) == 1
    # Both sides of the match, each with its own goals first.
    assert elo.matches_history == [
        (pytest.approx(0.5644, abs=1e-3), 1, 6),
        (pytest.approx(0.4356, abs=1e-3), 6, 1),
    ]


def test_team_without_matches_gets_the_starting_rating(db_session):
    """An unknown team is not an error."""
    elo = EloRatings(db_session, 2024)

    assert elo.get_rating(1) == 1000
    assert elo.get_matches_played(1) == 0


def test_matches_are_replayed_in_date_order(db_session):
    """The later match has the lower id, so sorting by id would fail."""
    add_league_and_teams(db_session)
    add_match(db_session, 2, home_id=1, away_id=2, home_goals=1, away_goals=0, day=1)
    add_match(db_session, 1, home_id=2, away_id=1, home_goals=0, away_goals=0, day=8)
    db_session.commit()

    elo = EloRatings(db_session, 2024)

    # Ratings before the second match: 982.6 at home against 1017.4.
    assert elo.matches_history[2] == (pytest.approx(0.5146, abs=1e-3), 0, 0)


def test_only_played_matches_up_to_the_season_count(db_session):
    """Skips a later season, a play-off, an unplayed and an awarded match."""
    add_league_and_teams(db_session)
    add_match(db_session, 1, 1, 2, 2, 0, season=2023)
    add_match(db_session, 2, 1, 2, 2, 0, season=2024)
    add_match(db_session, 3, 1, 2, 2, 0, season=2025)
    add_match(db_session, 4, 1, 2, 2, 0, round_name="Relegation Round")
    add_match(db_session, 5, 1, 2, None, None, status="NS")
    add_match(db_session, 6, 1, 2, 0, 0, status="AWD")
    db_session.commit()

    elo = EloRatings(db_session, 2024)

    assert elo.get_matches_played(1) == 2
