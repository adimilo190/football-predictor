// src/backend-requests/responseTypes.ts
// The shape of every answer the backend sends: a mirror of
// backend/app/response_schemas.py. When a field changes there, it changes here.
// Nothing in this file runs - types only exist while TypeScript checks the code.

export type Team = {
  id: number;
  name: string;
  country: string | null;
  logo_url: string | null;
};

// A team's Elo rank, e.g. "Gold 3". Unranked teams come without the numbers.
export type TeamElo = {
  rank: string;
  rating: number | null;
  matches_played: number | null;
};

// A team as the search and the team page get it.
export type TeamWithElo = Team & { elo: TeamElo };

export type Standing = {
  rank: number;
  team: Team;
  played: number;
  wins: number;
  draws: number;
  losses: number;
  points: number;
  goals_for: number;
  goals_against: number;
  form: string | null;
  // Separate from `rank` above, which is the place in the table.
  elo: TeamElo;
};

export type Fixture = {
  id: number;
  round: string | null;
  date: string;
  status: string | null;
  home_goals: number | null;
  away_goals: number | null;
  home_team: Team;
  away_team: Team;
};

// One round of a cup with its matches.
export type BracketRound = { round: string; fixtures: Fixture[] };

export type ScoreLine = {
  home_goals: number;
  away_goals: number;
  probability: number;
};

export type Prediction = {
  home_win: number;
  draw: number;
  away_win: number;
  top_scores: ScoreLine[];
};

// One prediction model, as GET /models describes it. `name` is the id that
// travels in ?model=; `label` is what the picker shows a human.
export type ModelInfo = {
  name: string;
  label: string;
  description: string;
  supports_cross_league: boolean;
  // False = the model learns from the last completed season instead.
  uses_current_season: boolean;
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
