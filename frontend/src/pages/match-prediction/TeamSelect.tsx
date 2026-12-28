// src/pages/match-prediction/TeamSelect.tsx
// The picker for one side of the match: every team of the chosen league.

import type { Team } from "../../backend-requests/responseTypes";

type TeamSelectProps = {
  placeholder: string;
  teams: Team[];
  value: number | null;
  onChange: (teamId: number) => void;
};

function TeamSelect({ placeholder, teams, value, onChange }: TeamSelectProps) {
  return (
    <select
      value={value ?? ""}
      onChange={(e) => onChange(Number(e.target.value))}
      disabled={teams.length === 0}
      className="border rounded px-2 py-1 min-w-0 disabled:opacity-50"
    >
      <option value="" disabled>
        {placeholder}
      </option>
      {teams.map((team) => (
        <option key={team.id} value={team.id}>
          {team.name}
        </option>
      ))}
    </select>
  );
}

export default TeamSelect;
