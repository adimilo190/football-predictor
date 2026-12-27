// src/pages/season-simulation/SeasonSimulationPage.tsx
// The season simulator: pick a league and a prediction model, and the backend
// replays that league's remaining fixtures a thousand times over. This page
// chooses what to ask for; PredictedTable and PositionHeatmap draw it.

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { LEAGUES } from "../../shared/competitionList";
import {
  DEFAULT_MODEL,
  getSimulation,
} from "../../backend-requests/predictions";
import PredictionModelSelect from "../../shared/PredictionModelSelect";
import PredictedTable from "./PredictedTable";
import PositionHeatmap from "./PositionHeatmap";

// The ongoing season, and the only one with unplayed fixtures - there is nothing
// left to simulate in a finished one. Team strengths are deliberately not asked
// for: the backend falls back to the previous season, because two rounds into
// this one a team that has not scored yet would get an attack of zero and could
// never score in a thousand simulations.
const SIMULATION_SEASON = 2026;

function SeasonSimulationPage() {
  const [leagueId, setLeagueId] = useState<number | null>(null);
  const [model, setModel] = useState(DEFAULT_MODEL);
  const [showMatrix, setShowMatrix] = useState(false);

  // model belongs in the key, not only in the request: without it, switching
  // models would look like the same query to TanStack Query, which would serve
  // the previous model's result from cache and never call the backend.
  const { data, isLoading, isError } = useQuery({
    queryKey: ["simulation", leagueId, SIMULATION_SEASON, model],
    queryFn: () => getSimulation(leagueId!, SIMULATION_SEASON, model),
    enabled: leagueId !== null,
  });

  return (
    // Not max-w-2xl like the other pages: the full matrix is twenty columns
    // wide, so the page gives it the whole column and only the controls are
    // held to a readable width.
    <div className="p-4">
      <h2>Simulate the season</h2>
      <div className="max-w-2xl mx-auto flex flex-col gap-2">
        <select
          value={leagueId ?? ""}
          onChange={(e) => setLeagueId(Number(e.target.value))}
          className="border rounded px-2 py-1"
        >
          <option value="" disabled>
            Select a league
          </option>
          {LEAGUES.map((league) => (
            <option key={league.id} value={league.id}>
              {league.name}
            </option>
          ))}
        </select>
        <PredictionModelSelect value={model} onChange={setModel} />
      </div>

      {isLoading && <p className="mt-4">Simulating…</p>}
      {isError && <p className="mt-4 text-red-600">Simulation failed</p>}
      {data && <PredictedTable simulation={data} />}
      {data && (
        <div className="mt-6">
          <button
            type="button"
            onClick={() => setShowMatrix(!showMatrix)}
            className="border rounded px-3 py-1 text-sm hover:text-white"
          >
            {showMatrix ? "Hide the full matrix" : "Show the full matrix"}
          </button>
          {showMatrix && <PositionHeatmap simulation={data} />}
        </div>
      )}
    </div>
  );
}

export default SeasonSimulationPage;
