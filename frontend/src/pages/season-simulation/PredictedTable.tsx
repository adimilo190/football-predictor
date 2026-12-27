// src/pages/season-simulation/PredictedTable.tsx
// The simulated final table: one row per team, ordered by average points, with
// each team's odds of the title, a top-four finish and relegation.
//
// Presentation only - SeasonSimulationPage fetches, this draws. All three probability
// columns are slices of the one position_probabilities list the backend sends,
// which is why a question like "the odds of finishing 5th to 7th" would need no
// change to the API, only another slice here.

import type { Simulation } from "../../backend-requests/responseTypes";
import { formatPercent } from "../../shared/formatPercent";

// A plain loop rather than reduce: the version a reader follows without first
// working out what the accumulator argument is doing.
function sum(values: number[]): number {
  let total = 0;
  for (const value of values) {
    total += value;
  }
  return total;
}

type PredictedTableProps = { simulation: Simulation };

function PredictedTable({ simulation }: PredictedTableProps) {
  return (
    <div className="mt-6">
      {/* Probabilities say nothing without the run behind them, which is why the
          backend echoes these three fields back with every simulation. */}
      <p className="text-sm text-gray-400 mb-2 text-center">
        {simulation.iterations} simulations · {simulation.matches_simulated}{" "}
        matches left · model: {simulation.model}
      </p>
      <table className="border-collapse mx-auto text-center">
        <thead>
          <tr className="bg-gray-800">
            <th className="border border-gray-700 px-3 py-1">#</th>
            <th className="border border-gray-700 px-3 py-1 text-left">Team</th>
            <th className="border border-gray-700 px-3 py-1">Pts</th>
            <th className="border border-gray-700 px-3 py-1">Title</th>
            <th className="border border-gray-700 px-3 py-1">Top 4</th>
            <th className="border border-gray-700 px-3 py-1">Rel.</th>
          </tr>
        </thead>
        <tbody>
          {simulation.teams.map((outcome, index) => (
            <tr key={outcome.team.id} className="hover:bg-gray-800">
              {/* The predicted place: the backend sorts teams by average points,
                  so a row's position in the list is its forecast finish. */}
              <td className="border border-gray-700 px-3 py-1">{index + 1}</td>
              <td className="border border-gray-700 px-3 py-1 text-left">
                <div className="flex items-center gap-2">
                  {outcome.team.logo_url && (
                    <img
                      src={outcome.team.logo_url}
                      alt=""
                      className="w-6 h-6"
                    />
                  )}
                  {outcome.team.name}
                </div>
              </td>
              {/* One decimal, because the top two usually sit about a point
                  apart and whole points would invent a gap between them. */}
              <td className="border border-gray-700 px-3 py-1">
                {outcome.average_points.toFixed(1)}
              </td>
              <td className="border border-gray-700 px-3 py-1">
                {formatPercent(outcome.position_probabilities[0], 0)}
              </td>
              <td className="border border-gray-700 px-3 py-1">
                {formatPercent(
                  sum(outcome.position_probabilities.slice(0, 4)),
                  0,
                )}
              </td>
              {/* slice(-3), never fixed indices: leagues differ in size. The
                  three-down rule is the Premier League's - the Bundesliga
                  relegates two plus a play-off, so this column reads a little
                  high there until shared/competitionList.ts carries a count per
                  league. */}
              <td className="border border-gray-700 px-3 py-1">
                {formatPercent(
                  sum(outcome.position_probabilities.slice(-3)),
                  0,
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default PredictedTable;
