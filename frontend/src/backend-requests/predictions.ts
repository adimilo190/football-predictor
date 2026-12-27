// src/backend-requests/predictions.ts
// Requests that make the backend compute something: a match prediction, a season
// simulation, and the list of models able to do either. Answered by
// backend/app/frontend_endpoints/predictions.py.
//
// Watch the naming split here. The QUERY KEYS in the URL must be spelled exactly
// as the backend names them (home_id, away_id, league_id) - they physically travel
// in the URL, and a mismatch is an instant 422. The JS parameters (homeId, awayId)
// are local names and follow the TypeScript convention instead.

import { API_BASE_URL } from "./backendUrl";
import type { ModelInfo, Prediction, Simulation } from "./responseTypes";

// The model the backend falls back to when a request names none: a mirror of
// model_registry.DEFAULT_MODEL on the Python side. Both pickers open on it.
export const DEFAULT_MODEL = "poisson";

// Every model the project offers, for the model picker.
export async function getModels(): Promise<ModelInfo[]> {
  const res = await fetch(`${API_BASE_URL}/models`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// model names which prediction model answers; the backend's registry rejects an
// unknown one with a 400.
//
// Five positional parameters, three of them numbers, is as far as this signature
// should go: swapping homeId for leagueId would compile without a word. A sixth
// one means switching to a single options object.
export async function getPrediction(
  homeId: number,
  awayId: number,
  leagueId: number,
  season: number,
  model: string,
): Promise<Prediction> {
  const res = await fetch(
    `${API_BASE_URL}/predict?home_id=${homeId}&away_id=${awayId}&league_id=${leagueId}&season=${season}&model=${model}`,
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// Simulate the rest of one league's season.
// leagueId is a number here, unlike the string getStandings takes: that one is
// called with a value read from the URL, while the simulator page holds its
// league id as state from a <select>. The type follows where the value comes
// from, not how it looks in the URL.
//
// iterations and seed are deliberately absent - the backend defaults to 1000
// iterations, and a parameter no part of the UI offers is dead code.
export async function getSimulation(
  leagueId: number,
  season: number,
  model: string,
): Promise<Simulation> {
  const res = await fetch(
    `${API_BASE_URL}/leagues/${leagueId}/simulate?season=${season}&model=${model}`,
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
