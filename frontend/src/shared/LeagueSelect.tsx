// src/shared/LeagueSelect.tsx
// The league picker, used by the predictor and the season simulator.

import { LEAGUES } from "./competitionList";

type LeagueSelectProps = {
  value: number | null;
  onChange: (leagueId: number) => void;
};

function LeagueSelect({ value, onChange }: LeagueSelectProps) {
  return (
    <select
      value={value ?? ""}
      onChange={(e) => onChange(Number(e.target.value))}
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
  );
}

export default LeagueSelect;
