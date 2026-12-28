# Unit tests for building Elo ratings from stored matches.
from datetime import datetime

import pytest

from app.database import tables
from app.config import settings
from app.constants import (
    ELO_LEAGUE_START_RATINGS,
    ELO_MAX_SAVED_SEASONS,
    ELO_OTHER_START_RATING,
    TARGET_LEAGUE_IDS,
)
from app.football_api_import import import_endpoints
from app.prediction import elo_ratings
from app.prediction.elo_ratings import (
    EloRatings,
    clear_elo_ratings,
    counts_for_elo,
    get_elo_ratings,
)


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
    league_id=39,
):
    """One match, by default of league 39, played in August of the given season."""
    db_session.add(
        tables.Fixture(
            id=fixture_id,
            league_id=league_id,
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

    # Both start from 1080, the Premier League rating.
    assert elo.get_rating(1) == pytest.approx(1057.4, abs=0.1)
    assert elo.get_rating(2) == pytest.approx(1102.6, abs=0.1)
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

    assert elo.get_rating(1) == ELO_OTHER_START_RATING
    assert elo.get_matches_played(1) == 0


def test_team_starting_with_a_cup_match_gets_its_league_rating(db_session):
    """Team 1 plays in Europe first, its league match comes a week later."""
    add_league_and_teams(db_session)
    db_session.add(tables.League(id=2, name="Champions League", country="World"))
    db_session.add(tables.Team(id=3, name="Team 3", country="Netherlands"))
    add_match(
        db_session, 1, 1, 3, 1, 0, day=1, round_name="League Stage - 1", league_id=2
    )
    add_match(db_session, 2, 1, 2, 1, 0, day=8)
    db_session.commit()

    elo = EloRatings(db_session, 2024)

    # Expected score of the cup match: 1080 at home against 920.
    assert elo.matches_history[0] == (pytest.approx(0.7649, abs=1e-3), 1, 0)


def test_play_off_does_not_give_a_league_rating(db_session):
    """Team 3, from the second division, only met a league team in a play-off."""
    add_league_and_teams(db_session)
    db_session.add(tables.Team(id=3, name="Team 3", country="England"))
    add_match(db_session, 1, 1, 2, 1, 0)
    add_match(db_session, 2, 1, 3, 1, 0, day=8, round_name="Relegation Round")
    db_session.commit()

    elo = EloRatings(db_session, 2024)

    assert elo.start_rating(1) == ELO_LEAGUE_START_RATINGS[39]
    assert elo.start_rating(3) == ELO_OTHER_START_RATING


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


def test_ratings_are_computed_once_per_season(db_session):
    """The second call reuses the first result, another season does not."""
    first = get_elo_ratings(db_session, 2024)

    assert get_elo_ratings(db_session, 2024) is first
    assert get_elo_ratings(db_session, 2023) is not first


def test_importing_matches_refreshes_the_ratings(client, db_session, monkeypatch):
    """A new match counts right after the import, not before."""

    async def fake_fetch_fixtures(client, league_id, season):
        return []

    monkeypatch.setattr(import_endpoints, "fetch_fixtures", fake_fetch_fixtures)
    add_league_and_teams(db_session)
    # An import needs every tracked competition in the database.
    for league_id, name in TARGET_LEAGUE_IDS.items():
        if league_id != 39:
            db_session.add(tables.League(id=league_id, name=name, country="World"))
    add_match(db_session, 1, 1, 2, 2, 0)
    db_session.commit()
    assert get_elo_ratings(db_session, 2024).get_matches_played(1) == 1

    add_match(db_session, 2, 1, 2, 2, 0, day=2)
    db_session.commit()
    assert get_elo_ratings(db_session, 2024).get_matches_played(1) == 1

    response = client.post(
        "/import-fixtures", headers={"X-Import-Token": settings.IMPORT_TOKEN}
    )
    assert response.status_code == 200
    assert get_elo_ratings(db_session, 2024).get_matches_played(1) == 2


def test_import_during_the_computation_is_not_lost(db_session, monkeypatch):
    """Ratings started before an import must not be reused after it."""

    class RatingsInterruptedByImport:
        def __init__(self, db, season):
            clear_elo_ratings()

    monkeypatch.setattr(elo_ratings, "EloRatings", RatingsInterruptedByImport)
    old = get_elo_ratings(db_session, 2024)
    monkeypatch.undo()

    assert get_elo_ratings(db_session, 2024) is not old


def test_only_a_few_seasons_are_kept_in_memory(db_session):
    """Asking for made-up seasons must not fill the memory."""
    for season in range(3000, 3000 + ELO_MAX_SAVED_SEASONS + 5):
        get_elo_ratings(db_session, season)

    assert len(elo_ratings._saved_ratings) == ELO_MAX_SAVED_SEASONS
