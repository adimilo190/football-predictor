// src/pages/season-simulation/PositionHeatmap.tsx
// The whole position matrix: one row per team, one column per final place, each
// cell shaded by how often the simulation put that team there. The summary table
// shows three slices of this grid; this is the grid itself.
//
// Colour is chosen from a lookup table of COMPLETE class names. Tailwind scans
// the source as plain text, so a class assembled at runtime (`bg-emerald-${n}`)
// would never make it into the stylesheet and every cell would come out grey.

import type { Simulation } from "../../backend-requests/responseTypes";

// Thresholds from strongest to weakest; the first one a probability clears wins.
// The steps are deliberately uneven - most of a team's mass sits in a handful of
// places, so the interesting detail is all at the bottom of the range.
const HEAT_SCALE = [
  { min: 0.4, className: "bg-emerald-400 text-gray-900 font-semibold" },
  { min: 0.25, className: "bg-emerald-500 text-gray-900" },
  { min: 0.15, className: "bg-emerald-600 text-gray-100" },
  { min: 0.08, className: "bg-emerald-700 text-gray-100" },
  { min: 0.03, className: "bg-emerald-800 text-gray-300" },
  { min: 0.01, className: "bg-emerald-900 text-gray-400" },
];

const EMPTY_CELL = "bg-gray-900 text-gray-700";

function heatClass(probability: number): string {
  for (const step of HEAT_SCALE) {
    if (probability >= step.min) {
      return step.className;
    }
  }
  return EMPTY_CELL;
}

type PositionHeatmapProps = { simulation: Simulation };

function PositionHeatmap({ simulation }: PositionHeatmapProps) {
  // Every team has one probability per place, so any row gives the column count.
  const places = simulation.teams[0].position_probabilities.length;
  const columns = [];
  for (let place = 1; place <= places; place++) {
    columns.push(place);
  }

  return (
    <div className="mt-6 overflow-x-auto">
      <table className="border-collapse mx-auto text-xs">
        <thead>
          <tr>
            <th className="px-2 py-1 text-left font-normal text-gray-500">
              Final place →
            </th>
            {columns.map((place) => (
              <th
                key={place}
                className="w-8 px-1 py-1 text-center font-normal text-gray-500"
              >
                {place}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {simulation.teams.map((outcome) => (
            <tr key={outcome.team.id}>
              <td className="px-2 py-1 text-left whitespace-nowrap">
                <div className="flex items-center gap-2">
                  {outcome.team.logo_url && (
                    <img
                      src={outcome.team.logo_url}
                      alt=""
                      className="w-4 h-4"
                    />
                  )}
                  {outcome.team.name}
                </div>
              </td>
              {outcome.position_probabilities.map((probability, index) => {
                const percent = Math.round(probability * 100);
                return (
                  <td
                    key={index}
                    // The place is 1-based for a human; the array is 0-based.
                    title={`${outcome.team.name}, place ${index + 1}: ${percent}%`}
                    className={`border border-gray-950 px-1 py-1 text-center ${heatClass(probability)}`}
                  >
                    {/* Below 1% the cell stays empty on purpose: a grid of
                        twenty "0"s would bury the few numbers that matter. */}
                    {percent >= 1 ? percent : ""}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2 text-xs text-gray-500 text-center">
        Percent chance of finishing in each place. Rounded, so a row may not add
        up to exactly 100.
      </p>
    </div>
  );
}

export default PositionHeatmap;
