// src/pages/cup-bracket/CupBracketPage.tsx
// Page for one knockout competition ("/bracket/:id"): season picker plus the
// tournament tree. Deliberately the twin of LeagueTablePage - same shape, same
// hook, only the child component differs (CupBracket instead of LeagueTable),
// because a cup has no table and a league has no bracket.

import CupBracket from "./CupBracket";
import { useParams } from "react-router-dom";
import { useSeasonSelector } from "../../shared/useSeasonSelector";

function CupBracketPage() {
  const { id } = useParams();

  // Called before the early return below: hooks must run in the same order on
  // every render, so no hook may sit behind an "if".
  const { season, seasons, setSelectedSeason } = useSeasonSelector(id);

  if (!id) return <p>Invalid competition</p>;
  return (
    <>
      <div className="flex justify-start px-4 my-4">
        <select
          value={season ?? ""}
          onChange={(e) => setSelectedSeason(Number(e.target.value))}
          className="border rounded px-2 py-1"
        >
          {seasons?.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>
      {/* Wait for a season before mounting the bracket: null would mean
          fetching with "?season=null". */}
      {season !== null && <CupBracket leagueId={id} season={season} />}
    </>
  );
}

export default CupBracketPage;
