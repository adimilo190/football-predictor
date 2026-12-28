# app/prediction/elo_ratings.py
# Builds every team's Elo rating by replaying the stored matches in date order.
# Finished ratings stay in memory until the next import, never in the database.

from sqlalchemy.orm import Session

from app.constants import (
    DOMESTIC_LEAGUE_IDS,
    ELO_EUROPEAN_ROUND_PREFIXES,
    ELO_HOME_ADVANTAGE,
    ELO_K,
    ELO_K_NEW_TEAM,
    ELO_LATE_ROUNDS,
    ELO_LATE_ROUNDS_ONLY_IDS,
    ELO_LEAGUE_START_RATINGS,
    ELO_MAX_SAVED_SEASONS,
    ELO_NEW_TEAM_MATCHES,
    ELO_OTHER_START_RATING,
    EUROPEAN_COMPETITION_IDS,
    FINISHED_STATUSES,
    TARGET_LEAGUE_IDS,
)
from app.database import tables
from app.prediction.elo_math import (
    actual_home_score,
    expected_home_score,
    k_factor,
    rating_change,
)


def counts_for_elo(league_id: int, round_name: str) -> bool:
    """Whether a match counts for Elo, judged by its competition and round."""
    if league_id in DOMESTIC_LEAGUE_IDS:
        # Leaves out relegation play-offs.
        return round_name.startswith("Regular Season")
    if league_id in ELO_LATE_ROUNDS_ONLY_IDS:
        return round_name in ELO_LATE_ROUNDS
    if league_id in EUROPEAN_COMPETITION_IDS:
        return round_name.startswith(ELO_EUROPEAN_ROUND_PREFIXES)
    return False


class EloRatings:
    """Ratings of all teams after the given season (or after its latest match)."""

    def __init__(self, db: Session, season: int):
        self.ratings = {}
        self.matches_played = {}
        # Domestic league of each team; teams from outside our leagues are missing.
        self.team_leagues = {}
        # (expected score, own goals, opponent's goals), one entry per side of a match.
        self.matches_history = []

        # Only the needed columns: loading whole Fixture objects is much slower.
        fixtures = (
            db.query(
                tables.Fixture.league_id,
                tables.Fixture.round,
                tables.Fixture.home_team_id,
                tables.Fixture.away_team_id,
                tables.Fixture.home_goals,
                tables.Fixture.away_goals,
            )
            .filter(
                tables.Fixture.league_id.in_(TARGET_LEAGUE_IDS),
                tables.Fixture.season <= season,
                tables.Fixture.status.in_(FINISHED_STATUSES),
            )
            .order_by(tables.Fixture.date, tables.Fixture.id)
            .all()
        )

        # A separate loop, because some teams play a cup match before a league one.
        for fixture in fixtures:
            if fixture.league_id not in DOMESTIC_LEAGUE_IDS:
                continue
            # A play-off can include a second-division team.
            if not counts_for_elo(fixture.league_id, fixture.round):
                continue
            self.team_leagues[fixture.home_team_id] = fixture.league_id
            self.team_leagues[fixture.away_team_id] = fixture.league_id

        for fixture in fixtures:
            if not counts_for_elo(fixture.league_id, fixture.round):
                continue

            # Ratings from before the match - the prediction must not know the result.
            home_team_rating = self.get_rating(fixture.home_team_id)
            away_team_rating = self.get_rating(fixture.away_team_id)
            home_team_matches_played = self.matches_played.get(fixture.home_team_id, 0)
            away_team_matches_played = self.matches_played.get(fixture.away_team_id, 0)

            home_e = expected_home_score(
                home_team_rating, away_team_rating, ELO_HOME_ADVANTAGE
            )
            away_e = 1 - home_e

            home_k = k_factor(
                home_team_matches_played, ELO_NEW_TEAM_MATCHES, ELO_K_NEW_TEAM, ELO_K
            )
            away_k = k_factor(
                away_team_matches_played, ELO_NEW_TEAM_MATCHES, ELO_K_NEW_TEAM, ELO_K
            )

            home_team_rating += rating_change(
                home_e,
                actual_home_score(fixture.home_goals, fixture.away_goals),
                home_k,
            )
            away_team_rating += rating_change(
                away_e,
                1 - actual_home_score(fixture.home_goals, fixture.away_goals),
                away_k,
            )
            home_team_matches_played += 1
            away_team_matches_played += 1

            self.ratings[fixture.home_team_id] = home_team_rating
            self.ratings[fixture.away_team_id] = away_team_rating
            self.matches_played[fixture.home_team_id] = home_team_matches_played
            self.matches_played[fixture.away_team_id] = away_team_matches_played

            # The same match seen from both sides.
            self.matches_history.append(
                (home_e, fixture.home_goals, fixture.away_goals)
            )
            self.matches_history.append(
                (away_e, fixture.away_goals, fixture.home_goals)
            )

    def start_rating(self, team_id: int) -> int:
        """The rating a team starts from, set by its league."""
        league_id = self.team_leagues.get(team_id)
        return ELO_LEAGUE_START_RATINGS.get(league_id, ELO_OTHER_START_RATING)

    def get_rating(self, team_id: int) -> float:
        """A team's rating; the starting one when it has no counted match."""
        return self.ratings.get(team_id, self.start_rating(team_id))

    def get_matches_played(self, team_id: int) -> int:
        """How many matches the rating was built from."""
        return self.matches_played.get(team_id, 0)


# Ratings already computed, by season. Other files go through the two functions below.
saved_ratings = {}


def get_elo_ratings(db: Session, season: int) -> EloRatings:
    """Ratings for a season, computed only on the first call after an import."""
    # If an import clears the ratings while these are being computed, they land in
    # the old dictionary and are not reused.
    saved = saved_ratings
    ratings = saved.get(season)

    if ratings is None:
        ratings = EloRatings(db, season)
        # The season comes from the URL, so keep only a few in memory.
        if len(saved) < ELO_MAX_SAVED_SEASONS:
            saved[season] = ratings

    return ratings


def clear_elo_ratings() -> None:
    """Forget the saved ratings. Called after an import of matches."""
    global saved_ratings
    saved_ratings = {}
