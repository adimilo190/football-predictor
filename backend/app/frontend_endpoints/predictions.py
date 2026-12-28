# app/frontend_endpoints/predictions.py
# Prediction endpoints. /predict answers "how will this match go" with 1/X/2
# probabilities and the most likely scorelines; /leagues/{id}/simulate runs the
# Monte Carlo season simulation and reports each team's odds of every final
# place; /models lists the prediction models the project offers, so the frontend
# can let the user choose one. All three only read stored data and compute —
# nothing is written, so all three are GETs.

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import response_schemas
from app.database import tables
from app.database.connection import get_db
from app.prediction import model_registry
from app.prediction.season_simulation import TeamStart, simulate_season

router = APIRouter(tags=["predictions"])


@router.get("/predict", response_model=response_schemas.PredictionResponse)
def predict_match(
    home_id: int,
    away_id: int,
    league_id: int,
    season: int,
    model: str = model_registry.DEFAULT_MODEL,
    db: Session = Depends(get_db),
):
    """1/X/2 probabilities and the most likely scorelines for a single match."""
    try:
        model_class = model_registry.get_model_class(model)
    except model_registry.UnknownModelError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Both teams need a standings row in this season. Unless the model can compare
    # leagues, it has to be in league_id - otherwise there is no strength to use.
    for team_id in (home_id, away_id):
        standings = db.query(tables.Standing).filter(
            tables.Standing.team_id == team_id,
            tables.Standing.season == season,
        )
        where = f"season {season}"
        if not model_class.supports_cross_league:
            standings = standings.filter(tables.Standing.league_id == league_id)
            where = f"league {league_id}, season {season}"

        if standings.first() is None:
            raise HTTPException(
                status_code=404, detail=f"Team {team_id} not in {where}."
            )

    try:
        prediction_model = model_registry.build_model(model, db, league_id, season)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    home_win, draw, away_win = prediction_model.probabilities(home_id, away_id)
    scorelines = prediction_model.top_scorelines(home_id, away_id)

    top_scores = []
    for home_goals, away_goals, probability in scorelines:
        top_scores.append(
            response_schemas.ScoreLine(
                home_goals=home_goals,
                away_goals=away_goals,
                probability=probability,
            )
        )

    return response_schemas.PredictionResponse(
        home_win=home_win,
        draw=draw,
        away_win=away_win,
        top_scores=top_scores,
    )


@router.get(
    "/leagues/{league_id}/simulate", response_model=response_schemas.SimulationResponse
)
def simulate_league(
    league_id: int,
    season: int,
    model: str = model_registry.DEFAULT_MODEL,
    iterations: int = Query(1000, ge=1, le=10000),
    strength_season: int | None = None,
    seed: int | None = None,
    db: Session = Depends(get_db),
):
    """Play the league's remaining fixtures many times and count the outcomes.

    The bounds on iterations are what let simulate_season assume a sane number:
    ge=1 rules out the division by zero, le=10000 rules out a request that would
    hold the server for half a minute.
    """
    rows = (
        db.query(tables.Standing)
        .filter(
            tables.Standing.league_id == league_id,
            tables.Standing.season == season,
        )
        .order_by(tables.Standing.rank)
        .all()
    )
    if not rows:
        raise HTTPException(
            status_code=404,
            detail=f"No standings for league {league_id}, season {season}.",
        )

    start = []
    team_by_id = {}
    for row in rows:
        start.append(
            TeamStart(
                team_id=row.team_id,
                points=row.points,
                goals_for=row.goals_for,
                goals_against=row.goals_against,
            )
        )
        # Standing.team is already a relationship, so the names and logos the
        # response needs cost no extra query.
        team_by_id[row.team_id] = row.team

    # ORDER BY is not cosmetic here. A match's position in this list decides
    # which lambda draws its goals, and PostgreSQL promises no order without it.
    # An order that shifts between runs would make the same seed return
    # different tables, which would make seed meaningless.
    fixtures = (
        db.query(tables.Fixture)
        .filter(
            tables.Fixture.league_id == league_id,
            tables.Fixture.season == season,
            tables.Fixture.status == "NS",
        )
        .order_by(tables.Fixture.date, tables.Fixture.id)
        .all()
    )
    pairs = []
    for fixture in fixtures:
        pairs.append((fixture.home_team_id, fixture.away_team_id))

    try:
        # Poisson measures strength in the previous, completed season: two rounds
        # into a new one, a team that has not scored yet would never score in the
        # simulation. Elo replays every match so far, so it takes the current one.
        if strength_season is None:
            if model_registry.get_model_class(model).uses_current_season:
                strength_season = season
            else:
                strength_season = season - 1

        prediction_model = model_registry.build_model(
            model, db, league_id, strength_season
        )
    except model_registry.UnknownModelError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    # Deliberately outside the try above: simulate_season raises ValueError when
    # a fixture names a team the table does not hold, which is broken data on
    # our side rather than a bad request. That belongs in the logs as a 500, not
    # dressed up as a 404 blaming the caller.
    outcomes = simulate_season(
        prediction_model, pairs, start, np.random.default_rng(seed), iterations
    )

    teams = []
    for outcome in outcomes:
        teams.append(
            response_schemas.TeamSimulationOutcome(
                team=team_by_id[outcome.team_id],
                average_points=outcome.average_points,
                position_probabilities=outcome.position_probabilities,
            )
        )

    return response_schemas.SimulationResponse(
        model=prediction_model.name,
        iterations=iterations,
        matches_simulated=len(pairs),
        teams=teams,
    )


@router.get("/models", response_model=list[response_schemas.ModelInfo])
def list_prediction_models():
    """Every prediction model the project offers, for the model picker."""
    return model_registry.list_models()
