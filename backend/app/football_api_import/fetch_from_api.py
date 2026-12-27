# app/football_api_import/fetch_from_api.py
# The Extract step of the import: ask API-Football for data and return it exactly as
# it was sent. The only file in the project that talks to API-Football, and it knows
# nothing about our database - storing the data is save_to_database.py's job.

import httpx
from fastapi import HTTPException

from app.config import settings

API_KEY = settings.API_FOOTBALL_KEY
HEADERS = {"x-apisports-key": API_KEY}


async def fetch_leagues(client: httpx.AsyncClient) -> list[dict]:
    """Fetch every competition API-Football knows (the Extract step of ETL).

    One request for the full league list (~1200 items), filtered locally by the
    caller. Cheaper than one request per competition we track.
    """
    response = await client.get(
        f"{settings.API_FOOTBALL_BASE_URL}/leagues",
        headers=HEADERS,
    )
    data = response.json()

    # API-Football keeps the actual data under the "response" key.
    return data.get("response", [])


async def fetch_league_standings(
    client: httpx.AsyncClient, league_id: int, season: int
) -> list[dict]:
    """Fetch one league's standings from API-Football (the Extract step of ETL).

    Returns the raw standing rows (dicts) exactly as the API sends them —
    turning them into our database models is a separate (Transform) step.
    """
    try:
        # params builds the query string (?league=39&season=2024) and handles
        # the encoding for us. timeout: give up instead of hanging forever.
        response = await client.get(
            f"{settings.API_FOOTBALL_BASE_URL}/standings",
            headers=HEADERS,
            params={"league": league_id, "season": season},
            timeout=15.0,
        )
        # Turn any 4xx/5xx answer into an exception instead of reading garbage.
        response.raise_for_status()
    except httpx.HTTPError as exc:
        # Covers bad statuses AND transport problems (timeout, DNS, refused
        # connection). 502 = "our upstream data source failed", not our fault.
        raise HTTPException(
            status_code=502,
            detail=f"API-Football request failed for league {league_id}: {exc}",
        ) from exc

    data = response.json()

    # API-Football quirk: it can answer 200 OK and still report problems
    # (e.g. exceeded daily limit) inside an "errors" field of the body.
    if data.get("errors"):
        raise HTTPException(
            status_code=502,
            detail=f"API-Football error for league {league_id}: {data['errors']}",
        )

    # Empty response = season not available on the free plan (a legitimate gap),
    # so return no rows instead of failing. Real failures were caught above.
    api_response = data.get("response", [])
    if not api_response:
        return []

    # The table rows sit deep in the payload: response[0].league.standings
    # is a LIST OF LISTS (groups). A regular league has exactly one group,
    # but we flatten defensively so group formats won't surprise us later.
    groups = api_response[0]["league"]["standings"]

    rows: list[dict] = []
    for group in groups:
        rows.extend(group)  # extend adds every element of `group`, one by one
    return rows


async def fetch_fixtures(
    client: httpx.AsyncClient, league_id: int, season: int
) -> list[dict]:
    """Fetch one competition's fixtures from API-Football (the Extract step of ETL).

    Works for any competition id (league or cup) — API-Football treats them
    the same. Returns the raw match rows (dicts) exactly as the API sends them;
    turning them into our database models is a separate (Transform) step.
    """
    try:
        # params builds the query string (?league=39&season=2024) and handles
        # the encoding for us. timeout: give up instead of hanging forever.
        response = await client.get(
            f"{settings.API_FOOTBALL_BASE_URL}/fixtures",
            headers=HEADERS,
            params={"league": league_id, "season": season},
            timeout=15.0,
        )
        # Turn any 4xx/5xx answer into an exception instead of reading garbage.
        response.raise_for_status()
    except httpx.HTTPError as exc:
        # Covers bad statuses AND transport problems (timeout, DNS, refused
        # connection). 502 = "our upstream data source failed", not our fault.
        raise HTTPException(
            status_code=502,
            detail=f"API-Football request failed for fixtures {league_id}: {exc}",
        ) from exc

    data = response.json()

    # API-Football quirk: it can answer 200 OK and still report problems
    # (e.g. exceeded daily limit) inside an "errors" field of the body.
    if data.get("errors"):
        raise HTTPException(
            status_code=502,
            detail=f"API-Football error for fixtures {league_id}: {data['errors']}",
        )

    # Empty response is a legitimate gap (free plan), so return no matches.
    # Real failures were already caught above (HTTP error / "errors" field).
    return data.get("response", [])
