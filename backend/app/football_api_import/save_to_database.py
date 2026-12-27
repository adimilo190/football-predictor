# app/football_api_import/save_to_database.py
# The Transform + Load steps of the import: take raw API-Football rows (dicts) and
# store them in our tables. It never calls the API itself - the rows come from
# fetch_from_api.py - and it never commits: the endpoint decides when a whole import
# is finished, so an import is saved completely or not at all.

from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.constants import TARGET_LEAGUE_IDS
from app.database import tables


def insert_new_leagues(db: Session, leagues: list[dict]) -> list[str]:
    """Add the tracked competitions we do not have yet; return their names.

    Existing rows are left alone. No db.commit() here - the caller decides when.
    """
    added = []

    for item in leagues:
        league_info = item["league"]
        country_info = item["country"]

        # Keep only the competitions this project tracks.
        if league_info["id"] not in TARGET_LEAGUE_IDS:
            continue

        # Skip leagues we already have (avoid duplicates) by checking the ID.
        existing_league = (
            db.query(tables.League)
            .filter(tables.League.id == league_info["id"])
            .first()
        )

        if not existing_league:
            # If it does not exist yet, build a new object from our model.
            new_league = tables.League(
                id=league_info["id"],
                name=league_info["name"],
                country=country_info["name"],
                logo_url=league_info["logo"],
            )
            db.add(new_league)  # Stage it for saving.
            added.append(f"{league_info['name']} ({country_info['name']})")

    return added


def upsert_league_standings(
    db: Session, league_id: int, season: int, rows: list[dict]
) -> dict[str, int]:
    """Save raw standing rows into teams/standings (the Transform + Load steps).

    "Upsert" = UPDATE the row if it already exists, INSERT it otherwise.
    Done row by row through the ORM: plenty fast for 6 leagues x ~20 teams
    and much easier to read than raw SQL (Postgres INSERT ... ON CONFLICT).
    """
    league = db.query(tables.League).filter(tables.League.id == league_id).first()
    if league is None:
        raise HTTPException(
            status_code=404,
            detail=f"League {league_id} not in database — run /import-leagues first",
        )

    stats = {"teams_added": 0, "standings_added": 0, "standings_updated": 0}

    for row in rows:
        team_info = row["team"]

        # -- Team upsert --
        team = db.query(tables.Team).filter(tables.Team.id == team_info["id"]).first()
        if team is None:
            team = tables.Team(
                id=team_info["id"],
                name=team_info["name"],
                # The standings payload has no team country, but every team
                # in a domestic league shares the league's country.
                country=league.country,
                logo_url=team_info["logo"],
            )
            db.add(team)
            stats["teams_added"] += 1
        else:
            # Refresh fields that can change over time (rebrands, new logo).
            team.name = team_info["name"]
            team.logo_url = team_info["logo"]

        # -- Standing upsert --
        standing = (
            db.query(tables.Standing)
            .filter(
                tables.Standing.league_id == league_id,
                tables.Standing.team_id == team_info["id"],
                tables.Standing.season == season,
            )
            .first()
        )
        if standing is None:
            standing = tables.Standing(
                league_id=league_id, team_id=team_info["id"], season=season
            )
            db.add(standing)
            stats["standings_added"] += 1
        else:
            stats["standings_updated"] += 1

        # Copy the statistics — same code for a new and an existing row.
        # SQLAlchemy tracks attribute changes and emits UPDATEs on commit.
        standing.rank = row["rank"]
        standing.points = row["points"]
        standing.played = row["all"]["played"]
        standing.wins = row["all"]["win"]
        standing.draws = row["all"]["draw"]
        standing.losses = row["all"]["lose"]
        standing.goals_for = row["all"]["goals"]["for"]
        standing.goals_against = row["all"]["goals"]["against"]
        standing.form = row["form"]

    # NOTE: no db.commit() here on purpose — the caller decides when to commit,
    # so importing 6 leagues can be one all-or-nothing transaction.
    return stats


def upsert_team(db: Session, team_info: dict) -> bool:
    """Insert a team if new, else refresh its mutable fields.

    The fixtures payload has no country, so a brand-new team gets country=None;
    an existing team keeps whatever country it already has (e.g. set by the
    standings import). Returns True when a new team was inserted.
    """
    # 1. Look for the team by its API id. .first() returns the object or None.
    team = db.query(tables.Team).filter(tables.Team.id == team_info["id"]).first()

    # 2. Not found: create it. Often a lower-league or foreign side that is not
    #    in our standings. A fixtures payload has no country, so leave it empty.
    if team is None:
        team = tables.Team(
            id=team_info["id"],
            name=team_info["name"],
            country=None,
            logo_url=team_info["logo"],
        )
        db.add(team)
        return True

    # 3. Already exists: refresh only what can change (name, logo). We do NOT
    #    touch country — it may already be set correctly by the standings import.
    team.name = team_info["name"]
    team.logo_url = team_info["logo"]
    return False


def upsert_fixtures(
    db: Session,
    league_id: int,
    season: int,
    fixtures: list[dict],
    seen_team_ids: set[int],
) -> dict[str, int]:
    """Save raw fixtures into teams/fixtures (the Transform + Load steps).

    "Upsert" = UPDATE the row if it already exists, INSERT it otherwise.
    Both teams of every match are upserted first (cups include sides from
    lower leagues that our standings import never saw), then the fixture
    itself. No db.commit() here — the caller decides when to commit.

    seen_team_ids is shared across the WHOLE import (passed in by the caller):
    a club can play in several competitions in one run — a side knocked out of
    one European cup drops into a lower one. With autoflush=False a team added
    but not yet committed stays invisible to the next query, so a per-competition
    guard would add it twice and duplicate its primary key. One shared set makes
    every team id handled exactly once across all competitions.
    """
    league = db.query(tables.League).filter(tables.League.id == league_id).first()
    if league is None:
        raise HTTPException(
            404,
            detail=f"League {league_id} not in database — run /import-leagues first",
        )

    stats = {"teams_added": 0, "fixtures_added": 0, "fixtures_updated": 0}

    for fx in fixtures:
        home_team = fx["teams"]["home"]
        away_team = fx["teams"]["away"]
        # -- Team upsert (once per team within this transaction) --
        for team in (home_team, away_team):
            if team["id"] not in seen_team_ids:
                if upsert_team(db, team):
                    stats["teams_added"] += 1
                seen_team_ids.add(team["id"])
        # -- Fixture upsert --
        fixture = (
            db.query(tables.Fixture)
            .filter(tables.Fixture.id == fx["fixture"]["id"])
            .first()
        )
        if fixture is None:
            fixture = tables.Fixture(
                id=fx["fixture"]["id"],
                league_id=league_id,
                home_team_id=home_team["id"],
                away_team_id=away_team["id"],
                season=season,
            )
            db.add(fixture)
            stats["fixtures_added"] += 1
        else:
            stats["fixtures_updated"] += 1

        # Copy the statistics — same code for a new and an existing row.
        # SQLAlchemy tracks attribute changes and emits UPDATEs on commit.
        fixture.round = fx["league"]["round"]
        fixture.date = datetime.fromisoformat(fx["fixture"]["date"])
        fixture.status = fx["fixture"]["status"]["short"]
        fixture.home_goals = fx["goals"]["home"]
        fixture.away_goals = fx["goals"]["away"]

    # NOTE: no db.commit() here on purpose — the caller decides when to commit,
    # so importing 6 leagues can be one all-or-nothing transaction.
    return stats
