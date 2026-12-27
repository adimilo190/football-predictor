// src/backend-requests/competitions.ts
// Requests about one competition: its league table, its cup bracket and the seasons
// we have data for. Answered by backend/app/frontend_endpoints/competitions.py.
//
// Screens never call fetch themselves - they hand these functions to useQuery, so
// all knowledge about URLs and query params lives in this one folder.

import { API_BASE_URL } from "./backendUrl";
import type { BracketRound, Standing } from "./responseTypes";

// Fetch the standings table for a single league.
// Returns the rows on success. Throws on a non-OK response so that TanStack Query
// treats it as an error: fetch only rejects on network failures, never on 4xx/5xx.
export async function getStandings(
  leagueId: string,
  season: number,
): Promise<Standing[]> {
  const res = await fetch(
    `${API_BASE_URL}/leagues/${leagueId}/standings?season=${season}`,
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// Seasons available for one competition, newest first.
export async function getSeasons(leagueId: string): Promise<number[]> {
  const res = await fetch(`${API_BASE_URL}/leagues/${leagueId}/seasons`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// A cup's rounds with their matches. Turning them into a tournament tree is the job
// of pages/cup-bracket/bracketTree.ts.
export async function getBracket(
  leagueId: string,
  season: number,
  knockoutOnly = true,
): Promise<BracketRound[]> {
  const res = await fetch(
    `${API_BASE_URL}/leagues/${leagueId}/bracket?knockout_only=${knockoutOnly}&season=${season}`,
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
