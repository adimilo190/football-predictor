// src/pages/match-prediction/MatchPredictionPage.tsx
// The match predictor ("/predict"): pick a prediction model and two teams, then
// show that model's 1/X/2 outcome plus the most likely scorelines. A model that
// can compare leagues lets each team come from a different one.

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CURRENT_SEASON } from "../../shared/currentSeason";
import { getStandings } from "../../backend-requests/competitions";
import {
  DEFAULT_MODEL,
  getModels,
  getPrediction,
} from "../../backend-requests/predictions";
import LeagueSelect from "../../shared/LeagueSelect";
import PredictionModelSelect from "../../shared/PredictionModelSelect";
import PredictionResult from "./PredictionResult";
import TeamSelect from "./TeamSelect";

// The teams of one league, taken from its standings table. The request waits until
// a league is picked, so we never call the API with a null id.
function useLeagueTeams(leagueId: number | null, season: number) {
  const { data: standings } = useQuery({
    queryKey: ["standings", leagueId, season],
    queryFn: () => getStandings(String(leagueId), season),
    enabled: leagueId !== null,
  });
  return standings?.map((standing) => standing.team) ?? [];
}

function MatchPredictionPage() {
  const [homeLeagueId, setHomeLeagueId] = useState<number | null>(null);
  const [awayLeagueId, setAwayLeagueId] = useState<number | null>(null);
  const [homeId, setHomeId] = useState<number | null>(null);
  const [awayId, setAwayId] = useState<number | null>(null);
  const [model, setModel] = useState(DEFAULT_MODEL);

  // What the chosen model can do. The list is already cached by the picker below.
  const { data: models } = useQuery({
    queryKey: ["models"],
    queryFn: getModels,
  });
  const modelInfo = models?.find((info) => info.name === model);
  const crossLeague = modelInfo?.supports_cross_league ?? false;
  // Poisson needs a completed season, Elo works on the current one.
  const season = modelInfo?.uses_current_season
    ? CURRENT_SEASON
    : CURRENT_SEASON - 1;

  // Without cross-league support there is one league picker, for both teams.
  const homeTeams = useLeagueTeams(homeLeagueId, season);
  const awayTeams = useLeagueTeams(
    crossLeague ? awayLeagueId : homeLeagueId,
    season,
  );

  // The two chosen teams, looked up by id. Undefined when a pick is not on the
  // list, which happens after switching to a model with other seasons or leagues.
  const homeTeam = homeTeams.find((team) => team.id === homeId);
  const awayTeam = awayTeams.find((team) => team.id === awayId);

  // Changing a league drops the team picked from the old one.
  const changeHomeLeague = (leagueId: number) => {
    setHomeLeagueId(leagueId);
    setHomeId(null);
  };
  const changeAwayLeague = (leagueId: number) => {
    setAwayLeagueId(leagueId);
    setAwayId(null);
  };

  // The prediction itself. Runs only once BOTH teams are found and they differ
  // (a team can't play itself). The `!` tells TypeScript these aren't null here,
  // which `enabled` guarantees at runtime.
  const {
    data: prediction,
    isLoading,
    isError,
  } = useQuery({
    queryKey: [
      "prediction",
      homeLeagueId,
      homeId,
      awayId,
      season,
      model,
    ],
    queryFn: () =>
      getPrediction(homeId!, awayId!, homeLeagueId!, season, model),
    enabled: !!homeTeam && !!awayTeam && homeId !== awayId,
  });

  return (
    <div className="max-w-2xl mx-auto p-4">
      <h2>Predict a match</h2>
      <div className="flex flex-col gap-2">
        <PredictionModelSelect value={model} onChange={setModel} />

        {!crossLeague && (
          <LeagueSelect
            value={homeLeagueId}
            onChange={(leagueId) => {
              changeHomeLeague(leagueId);
              changeAwayLeague(leagueId);
            }}
          />
        )}

        <div className="grid grid-cols-[1fr_auto_1fr] gap-2 items-center">
          <div className="flex flex-col gap-2 min-w-0">
            {crossLeague && (
              <LeagueSelect value={homeLeagueId} onChange={changeHomeLeague} />
            )}
            <TeamSelect
              placeholder="Home team"
              teams={homeTeams}
              value={homeTeam?.id ?? null}
              onChange={setHomeId}
            />
          </div>
          <span>vs</span>
          <div className="flex flex-col gap-2 min-w-0">
            {crossLeague && (
              <LeagueSelect value={awayLeagueId} onChange={changeAwayLeague} />
            )}
            <TeamSelect
              placeholder="Away team"
              teams={awayTeams}
              value={awayTeam?.id ?? null}
              onChange={setAwayId}
            />
          </div>
        </div>
      </div>

      {homeTeam && homeTeam.id === awayTeam?.id && (
        <p className="mt-4">Pick two different teams.</p>
      )}
      {isLoading && <p className="mt-4">Calculating…</p>}
      {isError && <p className="mt-4 text-red-600">Prediction failed</p>}
      {prediction && homeTeam && awayTeam && (
        <PredictionResult
          prediction={prediction}
          homeName={homeTeam.name}
          awayName={awayTeam.name}
        />
      )}
    </div>
  );
}

export default MatchPredictionPage;
