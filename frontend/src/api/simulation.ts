// src/api/simulation.ts
// API layer for the Monte Carlo season simulator: the types mirroring the
// backend's SimulationResponse, plus the two calls the simulator UI needs -
// GET /models (what the model picker offers) and GET /leagues/{id}/simulate.
//
// Team is imported from standings instead of being redeclared here: the backend
// serialises the very same TeamResponse in both places, so one shape stays one
// type. iterations and seed are deliberately absent - the backend defaults to
// 1000 iterations, and a parameter no part of the UI offers is dead code.

import { API_BASE_URL } from "./config";
import type { Team } from "./standings";

// The model the backend falls back to when a request names none: a mirror of
// registry.DEFAULT_MODEL on the Python side. Both pickers open on it.
export const DEFAULT_MODEL = "poisson";

// One prediction model, as GET /models describes it. `name` is the id that
// travels in ?model=; `label` is what the picker shows a human.
export type ModelInfo = {
  name: string;
  label: string;
  description: string;
  supports_cross_league: boolean;
};

// One team's simulated season: where it is likely to finish.
export type TeamSimulationOutcome = {
  team: Team;
  average_points: number;
  // Index 0 is first place, so [0] is the title, the first four summed are the
  // top four, and the LAST THREE summed are relegation. Take those three with
  // slice(-3): leagues differ in size (the Bundesliga has 18 teams), so fixed
  // indices would be wrong outside the Premier League. A bare number[] cannot
  // say any of this, which is why it is said here.
  position_probabilities: number[];
};

// A full simulation run. The backend echoes model and iterations back, so a
// result always carries how it was produced - the probabilities mean nothing
// without the number of iterations behind them.
export type Simulation = {
  model: string;
  iterations: number;
  matches_simulated: number;
  teams: TeamSimulationOutcome[];
};

// Every model the project offers, for the model picker.
export async function getModels(): Promise<ModelInfo[]> {
  const res = await fetch(`${API_BASE_URL}/models`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// Simulate the rest of one league's season.
// leagueId is a number here, unlike the string getStandings takes: that one is
// called with a value read from the URL, while the simulator page holds its
// league id as state from a <select>. The type follows where the value comes
// from, not how it looks in the URL.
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
