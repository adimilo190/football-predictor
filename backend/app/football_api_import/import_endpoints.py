# app/football_api_import/import_endpoints.py
# The buttons that start an import: three POST endpoints, each of which fetches data
# from API-Football (fetch_from_api.py), stores it (save_to_database.py) and commits.
# Attached to the app in main.py via include_router().

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.constants import (
    DEFAULT_SEASON,
    DOMESTIC_LEAGUE_IDS,
    TARGET_LEAGUE_IDS,
)
from app.database.connection import get_db
from app.football_api_import.fetch_from_api import (
    fetch_fixtures,
    fetch_league_standings,
    fetch_leagues,
)
from app.football_api_import.import_token import require_import_token
from app.football_api_import.save_to_database import (
    insert_new_leagues,
    upsert_fixtures,
    upsert_league_standings,
)
from app.prediction.elo_ratings import clear_elo_ratings

# tags=[...] groups these endpoints under one heading in the Swagger UI (/docs).
# dependencies=[...] applies the token check to EVERY endpoint on this router, so a
# new import endpoint is protected the moment it is added - secure by default.
router = APIRouter(tags=["imports"], dependencies=[Depends(require_import_token)])


# --- WRITE ENDPOINTS (POST): pull data from API-Football into our database ---
# POST, not GET: these change the database, while GET stays "safe" (read-only)
# by REST convention. Each import is manual and deliberate — the free plan
# allows only 100 API requests/day.
# import-leagues: one call for the full league list, filtered locally to the
# ids we track (TARGET_LEAGUE_IDS) — cheaper than one request per competition.
@router.post("/import-leagues")
async def import_leagues(db: Session = Depends(get_db)):
    async with httpx.AsyncClient() as client:
        leagues = await fetch_leagues(client)
    added = insert_new_leagues(db, leagues)

    db.commit()  # Persist all staged changes to the database.

    return {
        "message": f"Sukces! Zapisano {len(added)} nowych rozgrywek.",
        "imported": added,
    }


# import-standings: full ETL for the 6 league tables — one API call per
# division. Extract (fetch_league_standings) then Transform+Load (upsert_...).
@router.post("/import-standings")
async def import_standings(season: int = DEFAULT_SEASON, db: Session = Depends(get_db)):
    # Per-league stats for the response + running totals across all leagues.
    leagues_report: dict[str, dict[str, int]] = {}
    totals = {"teams_added": 0, "standings_added": 0, "standings_updated": 0}

    # One shared client keeps a single connection open for all 6 requests
    # (faster than opening and closing a connection per league).
    async with httpx.AsyncClient() as client:
        for league_id, league_name in DOMESTIC_LEAGUE_IDS.items():
            rows = await fetch_league_standings(client, league_id, season)
            stats = upsert_league_standings(db, league_id, season, rows)

            leagues_report[league_name] = stats
            for key in totals:
                totals[key] += stats[key]

    # ONE commit for all leagues = one transaction. If any league fails above,
    # the exception skips this line and nothing is saved (all-or-nothing).
    db.commit()

    return {
        "message": f"Imported standings for {len(leagues_report)} leagues.",
        "season": season,
        "totals": totals,
        "leagues": leagues_report,
    }


# import-fixtures: full ETL for every tracked competition — one API call each
# (6 leagues + 6 domestic cups + 3 European). Empty competitions are tolerated
# (fetch returns []), so a gap in one does not abort the whole import.
@router.post("/import-fixtures")
async def import_fixtures(season: int = DEFAULT_SEASON, db: Session = Depends(get_db)):
    competitions_report = {}
    totals = {"teams_added": 0, "fixtures_added": 0, "fixtures_updated": 0}
    competitions = TARGET_LEAGUE_IDS  # 6 cups + 3 European + 6 leagues
    # One shared set for the whole import: a club can appear in several
    # competitions (a team knocked out of one European cup drops into a lower
    # one), and with autoflush=False a pending team is invisible to the next
    # query — so a per-competition guard would insert it twice (duplicate PK).
    seen_team_ids: set[int] = set()
    async with httpx.AsyncClient() as client:
        for league_id, name in competitions.items():
            fixtures = await fetch_fixtures(client, league_id, season)
            stats = upsert_fixtures(db, league_id, season, fixtures, seen_team_ids)
            competitions_report[name] = stats
            for key in totals:
                totals[key] += stats[key]
    db.commit()  # one commit = one all-or-nothing transaction
    clear_elo_ratings()  # after the commit, so the next ratings see the new matches
    return {
        "message": f"Imported fixtures for {len(competitions_report)} competitions.",
        "season": season,
        "totals": totals,
        "competitions": competitions_report,
    }
