# app/frontend_endpoints/teams.py
# Read endpoints about a single team: the team itself with its Elo, its latest
# results, its upcoming matches and the name search that powers the frontend's team lookup. Attached to the app in
# main.py via include_router().
#
# Matches here are deliberately CROSS-COMPETITION (league, domestic cup and Europe
# mixed together, sorted by date): a team's form is its form regardless of which
# trophy the match belonged to. That is the difference from competitions.py, which
# always answers "within this one competition".

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_

from app import response_schemas
from app.database import tables
from app.database.connection import get_db
from app.constants import FINISHED_STATUSES
from app.frontend_endpoints.team_elo import latest_season, team_with_elo
from app.prediction.elo_ratings import get_elo_ratings

router = APIRouter(tags=["teams"])


# GET /teams/{team_id} returns the team itself with its current Elo.
@router.get("/teams/{team_id}", response_model=response_schemas.TeamWithEloResponse)
def get_team(team_id: int, db: Session = Depends(get_db)):
    """Return one team with its rank and rating."""
    team = db.query(tables.Team).filter(tables.Team.id == team_id).first()
    if team is None:
        raise HTTPException(
            status_code=404,
            detail=f"Team {team_id} not found in database.",
        )

    return team_with_elo(get_elo_ratings(db, latest_season(db)), team)


# GET /teams/{team_id}/past-matches returns the last N finished matches for a team.
@router.get(
    "/teams/{team_id}/past-matches",
    response_model=list[response_schemas.FixtureResponse],
)
def get_team_past_matches(team_id: int, last: int = 5, db: Session = Depends(get_db)):
    """Return a team's last N finished matches, newest first."""
    # 1. Guard: does the team exist? 404 if not (same pattern as standings).
    team = db.query(tables.Team).filter(tables.Team.id == team_id).first()
    if team is None:
        raise HTTPException(
            status_code=404,
            detail=f"Team {team_id} not found in database.",
        )

    # 2. The team's finished matches, newest first, capped at `last`.
    results = (
        db.query(tables.Fixture)
        .options(
            joinedload(tables.Fixture.home_team),
            joinedload(tables.Fixture.away_team),
        )
        .filter(
            or_(
                tables.Fixture.home_team_id == team_id,
                tables.Fixture.away_team_id == team_id,
            ),
            tables.Fixture.status.in_(FINISHED_STATUSES),
        )
        .order_by(tables.Fixture.date.desc())
        .limit(last)
        .all()
    )
    return results


# GET /teams/{team_id}/future-matches returns the next N scheduled matches for a team.
@router.get(
    "/teams/{team_id}/future-matches",
    response_model=list[response_schemas.FixtureResponse],
)
def get_team_future_matches(team_id: int, next: int = 5, db: Session = Depends(get_db)):
    """Return a team's next N scheduled matches, soonest first."""
    # 1. Guard: does the team exist? 404 if not (same pattern as standings).
    team = db.query(tables.Team).filter(tables.Team.id == team_id).first()
    if team is None:
        raise HTTPException(
            status_code=404,
            detail=f"Team {team_id} not found in database.",
        )

    # 2. The team's upcoming matches, soonest first, capped at `next`.
    matches = (
        db.query(tables.Fixture)
        .options(
            joinedload(tables.Fixture.home_team),
            joinedload(tables.Fixture.away_team),
        )
        .filter(
            or_(
                tables.Fixture.home_team_id == team_id,
                tables.Fixture.away_team_id == team_id,
            ),
            tables.Fixture.status == "NS",  # Not Started
        )
        .order_by(tables.Fixture.date.asc())
        .limit(next)
        .all()
    )
    return matches


# GET /teams?search=... returns teams whose name contains the search phrase.
@router.get("/teams", response_model=list[response_schemas.TeamWithEloResponse])
def search_teams(search: str, db: Session = Depends(get_db)):
    """Return teams whose name contains the search phrase (case-insensitive)."""
    teams = (
        db.query(tables.Team)
        .filter(tables.Team.name.ilike(f"%{search}%"))
        .order_by(tables.Team.name)
        .limit(20)
        .all()
    )

    elo_ratings = get_elo_ratings(db, latest_season(db))
    results = []
    for team in teams:
        results.append(team_with_elo(elo_ratings, team))
    return results
