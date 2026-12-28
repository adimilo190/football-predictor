// src/pages/team-matches/TeamMatchesPage.tsx
// One team's page ("/teams/:id"): recent results in the left column, upcoming
// matches in the right one. Matches are cross-competition, exactly as the backend
// returns them - league, cup and Europe mixed, because that is what "form" means.

import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import {
  getFutureMatches,
  getPastMatches,
  getTeam,
} from "../../backend-requests/teams";
import type { Fixture } from "../../backend-requests/responseTypes";
import EloRankBadge from "../../shared/EloRankBadge";
import MatchCard from "../../shared/MatchCard";
import type { Matchup } from "../../shared/MatchCard";

// Adapter: MatchCard speaks Matchup (a tie of one or two legs), while this page
// has plain fixtures. A single match is simply a tie with ONE leg, so we wrap it
// instead of writing a second card component that would look identical.
function fixtureToMatchup(fx: Fixture): Matchup {
  return {
    teamTop: fx.home_team,
    teamBottom: fx.away_team,
    legs: [
      { topGoals: fx.home_goals, bottomGoals: fx.away_goals, date: fx.date },
    ],
  };
}

function TeamMatchesPage() {
  const { id } = useParams();

  // Three independent queries, each with its own loading/error flags (hence the
  // renames). They run in parallel - neither waits for the other. `enabled` keeps
  // them from firing before the URL param is known, and the hooks sit above the
  // guards below, because hooks must run in the same order on every render.
  const {
    data: team,
    isLoading: isTeamLoading,
    isError: isTeamError,
  } = useQuery({
    queryKey: ["team", id],
    queryFn: () => getTeam(id!),
    enabled: !!id,
  });

  const {
    data: pastMatches,
    isLoading: isPastMatchesLoading,
    isError: isPastMatchesError,
  } = useQuery({
    queryKey: ["pastMatches", id],
    queryFn: () => getPastMatches(id!),
    enabled: !!id,
  });

  const {
    data: futureMatches,
    isLoading: isFutureMatchesLoading,
    isError: isFutureMatchesError,
  } = useQuery({
    queryKey: ["futureMatches", id],
    queryFn: () => getFutureMatches(id!),
    enabled: !!id,
  });

  if (!id) return <p>Invalid team</p>;
  if (isTeamLoading || isPastMatchesLoading || isFutureMatchesLoading)
    return <p>Loading...</p>;
  if (isTeamError || isPastMatchesError || isFutureMatchesError)
    return <p>Failed to load the team</p>;
  if (!team) return null;

  return (
    <>
      <div className="flex items-center justify-center gap-2 text-white text-4xl font-bold mb-3">
        {team.logo_url && (
          <img src={team.logo_url} alt="" className="w-23 h-23" />
        )}
        {team.name}
      </div>
      <div className="flex items-center justify-center gap-4 mb-8">
        <EloRankBadge elo={team.elo} size="w-[120px] h-[50px]" />
        <div className="text-left">
          <div className="text-lg font-semibold text-white">
            {team.elo.rank}
          </div>
          {team.elo.rating !== null && (
            <div className="text-sm text-gray-400">
              Elo {team.elo.rating} · {team.elo.matches_played} matches
            </div>
          )}
        </div>
      </div>
      <div className="flex gap-8">
        <div className="flex-1">
          <div className="text-lg font-semibold mb-4">Past Matches</div>
          {pastMatches?.map((fx) => (
            <MatchCard key={`${fx.id}`} matchup={fixtureToMatchup(fx)} />
          ))}
        </div>
        <div className="flex-1">
          <div className="text-lg font-semibold mb-4">Future Matches</div>
          {futureMatches?.map((fx) => (
            <MatchCard key={`${fx.id}`} matchup={fixtureToMatchup(fx)} />
          ))}
        </div>
      </div>
    </>
  );
}

export default TeamMatchesPage;
