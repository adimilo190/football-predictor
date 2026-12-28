// src/backend-requests/teams.ts
// Requests about a single team: the team with its Elo, recent results, upcoming
// matches and the name search. Answered by backend/app/frontend_endpoints/teams.py.

import { API_BASE_URL } from "./backendUrl";
import type { Fixture, TeamWithElo } from "./responseTypes";

export async function getTeam(teamId: string): Promise<TeamWithElo> {
  const res = await fetch(`${API_BASE_URL}/teams/${teamId}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getPastMatches(teamId: string): Promise<Fixture[]> {
  const res = await fetch(`${API_BASE_URL}/teams/${teamId}/past-matches`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getFutureMatches(teamId: string): Promise<Fixture[]> {
  const res = await fetch(`${API_BASE_URL}/teams/${teamId}/future-matches`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function searchTeams(searchTerm: string): Promise<TeamWithElo[]> {
  // encodeURIComponent escapes whatever the user typed: spaces, "&", "?" and
  // accents would otherwise break the query string or be read as extra params.
  const res = await fetch(
    `${API_BASE_URL}/teams?search=${encodeURIComponent(searchTerm)}`,
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
