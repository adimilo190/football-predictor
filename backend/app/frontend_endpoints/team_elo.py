# app/frontend_endpoints/team_elo.py
# The Elo part of a team, shared by the team page, the team search and the league tables.

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.constants import DEFAULT_SEASON
from app.database import tables
from app.prediction.elo_ranks import elo_rank
from app.prediction.elo_ratings import EloRatings
from app.response_schemas import TeamEloResponse, TeamWithEloResponse


def latest_season(db: Session) -> int:
    """The newest season we have matches from."""
    season = db.query(func.max(tables.Fixture.season)).scalar()
    if season is None:
        return DEFAULT_SEASON
    return season


def team_elo(elo_ratings: EloRatings, team_id: int) -> TeamEloResponse:
    """A team's rank, with the numbers behind it unless it is unranked."""
    rating = elo_ratings.get_rating(team_id)
    matches_played = elo_ratings.get_matches_played(team_id)
    rank = elo_rank(rating, matches_played)

    if rank == "Unranked":
        return TeamEloResponse(rank=rank)

    return TeamEloResponse(
        rank=rank, rating=round(rating), matches_played=matches_played
    )


def team_with_elo(elo_ratings: EloRatings, team: tables.Team) -> TeamWithEloResponse:
    """A team's own fields together with its Elo."""
    return TeamWithEloResponse(
        id=team.id,
        name=team.name,
        country=team.country,
        logo_url=team.logo_url,
        elo=team_elo(elo_ratings, team.id),
    )
