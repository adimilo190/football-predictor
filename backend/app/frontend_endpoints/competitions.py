# app/frontend_endpoints/competitions.py
# Read endpoints that serve our own database to the frontend: league list,
# standings tables, fixtures and cup brackets. They live in their own APIRouter
# and get attached to the app in main.py via include_router().

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app import response_schemas
from app.database import tables
from app.constants import DEFAULT_SEASON
from app.constants import KNOCKOUT_ROUNDS
from app.database.connection import get_db
from app.frontend_endpoints.team_elo import team_elo
from app.prediction.elo_ratings import get_elo_ratings

# tags=[...] groups these endpoints under one heading in the Swagger UI (/docs).
router = APIRouter(tags=["competitions"])


def query_fixtures(db: Session, league_id: int, season: int) -> list[tables.Fixture]:
    """Shared read helper for the fixtures and bracket endpoints.

    Guards that the league exists (404 if not), then returns its fixtures for the
    given season — date-sorted, with both teams eagerly loaded (one JOIN instead
    of N+1 per-team lookups). Both endpoints below build on this, so the query
    lives in exactly one place (DRY).
    """
    league = db.query(tables.League).filter(tables.League.id == league_id).first()
    if league is None:
        raise HTTPException(
            status_code=404,
            detail=f"League {league_id} not found in database.",
        )

    return (
        db.query(tables.Fixture)
        .options(
            joinedload(tables.Fixture.home_team),
            joinedload(tables.Fixture.away_team),
        )
        .filter(tables.Fixture.league_id == league_id, tables.Fixture.season == season)
        .order_by(tables.Fixture.date)
        .all()
    )


@router.get("/leagues", response_model=list[response_schemas.LeagueResponse])
def get_leagues(db: Session = Depends(get_db)):
    # Plain Python query; SQLAlchemy translates it into: SELECT * FROM leagues;
    leagues = db.query(tables.League).all()
    return leagues


@router.get(
    "/leagues/{league_id}/standings",
    response_model=list[response_schemas.StandingResponse],
)
def get_league_standings(
    league_id: int, season: int = DEFAULT_SEASON, db: Session = Depends(get_db)
):
    # Check if the league exists first; if not, return 404.
    league = db.query(tables.League).filter(tables.League.id == league_id).first()
    if league is None:
        raise HTTPException(
            status_code=404,
            detail=f"League {league_id} not found in database.",
        )

    # Fetch all standings for this league, ordered by rank.
    standings = (
        db.query(tables.Standing)
        .options(joinedload(tables.Standing.team))
        .filter(
            tables.Standing.league_id == league_id, tables.Standing.season == season
        )
        .order_by(tables.Standing.rank)
        .all()
    )
    # The season comes from the URL: no table means no ratings to compute.
    if not standings:
        return []

    # Ratings as they were after that season, not today's.
    elo_ratings = get_elo_ratings(db, season)
    rows = []
    for standing in standings:
        rows.append(
            response_schemas.StandingResponse(
                rank=standing.rank,
                team=standing.team,
                played=standing.played,
                wins=standing.wins,
                draws=standing.draws,
                losses=standing.losses,
                goals_for=standing.goals_for,
                goals_against=standing.goals_against,
                points=standing.points,
                form=standing.form,
                elo=team_elo(elo_ratings, standing.team_id),
            )
        )
    return rows


@router.get("/leagues/{league_id}/seasons", response_model=list[int])
def get_league_seasons(league_id: int, db: Session = Depends(get_db)):
    # 1. Seasons that exist in the league table (STANDINGS) for this competition.
    standings_seasons = db.query(tables.Standing.season).filter(
        tables.Standing.league_id == league_id
    )

    # 2. Seasons that exist among matches (FIXTURES) for this competition.
    fixtures_seasons = db.query(tables.Fixture.season).filter(
        tables.Fixture.league_id == league_id
    )

    # 3. UNION merges both result sets and drops duplicates.
    rows = standings_seasons.union(fixtures_seasons).all()

    # 4. Unwrap the one-column tuples into a plain list of ints (same trick as
    #    before: row[0]), then sort newest-first.
    seasons = []
    for row in rows:
        seasons.append(row[0])
    seasons.sort(reverse=True)
    return seasons


@router.get(
    "/leagues/{league_id}/fixtures",
    response_model=list[response_schemas.FixtureResponse],
)
def get_league_fixtures(
    league_id: int, season: int = DEFAULT_SEASON, db: Session = Depends(get_db)
):
    # The whole job (guard + query) is shared with the bracket endpoint below.
    return query_fixtures(db, league_id, season)


@router.get(
    "/leagues/{league_id}/bracket", response_model=list[response_schemas.BracketRound]
)
def get_league_bracket(
    league_id: int,
    season: int = DEFAULT_SEASON,
    knockout_only: bool = False,
    db: Session = Depends(get_db),
):
    fixtures = query_fixtures(db, league_id, season)

    # Group matches by round. Fixtures are already date-sorted, so the FIRST time
    # a round appears fixes its position — and a Python dict preserves insertion
    # order, so rounds come out chronologically (qualifiers -> final).
    rounds: dict[str, list] = {}
    for fx in fixtures:
        if fx.round not in rounds:
            rounds[fx.round] = []
        rounds[fx.round].append(fx)

    result = []
    for round_name, matches in rounds.items():
        if knockout_only and round_name not in KNOCKOUT_ROUNDS:
            continue
        result.append(response_schemas.BracketRound(round=round_name, fixtures=matches))
    return result
