# app/prediction/elo_ratings.py
# Builds every team's Elo rating by replaying the stored matches in date order.
# Nothing is saved, so newly imported matches count the next time it runs.

from sqlalchemy.orm import Session

from app.constants import (
    DOMESTIC_LEAGUE_IDS,
    ELO_EUROPEAN_ROUND_PREFIXES,
    ELO_HOME_ADVANTAGE,
    ELO_K,
    ELO_K_NEW_TEAM,
    ELO_LATE_ROUNDS,
    ELO_LATE_ROUNDS_ONLY_IDS,
    ELO_NEW_TEAM_MATCHES,
    ELO_START_RATING,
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
        # (expected score, own goals, opponent's goals), one entry per side of a match.
        self.matches_history = []

        fixtures = (
            db.query(tables.Fixture)
            .filter(
                tables.Fixture.league_id.in_(TARGET_LEAGUE_IDS),
                tables.Fixture.season <= season,
                tables.Fixture.status.in_(FINISHED_STATUSES),
            )
            .order_by(tables.Fixture.date, tables.Fixture.id)
            .all()
        )

        for fixture in fixtures:
            if not counts_for_elo(fixture.league_id, fixture.round):
                continue

            # Ratings from before the match - the prediction must not know the result.
            home_team_rating = self.ratings.get(fixture.home_team_id, ELO_START_RATING)
            away_team_rating = self.ratings.get(fixture.away_team_id, ELO_START_RATING)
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

    def get_rating(self, team_id: int) -> float:
        """A team's rating; the starting one when it has no counted match."""
        return self.ratings.get(team_id, ELO_START_RATING)

    def get_matches_played(self, team_id: int) -> int:
        """How many matches the rating was built from."""
        return self.matches_played.get(team_id, 0)
