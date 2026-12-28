// src/pages/match-prediction/MatchPredictionPage.tsx
// The match predictor ("/predict"): pick a league, two teams and a prediction
// model, then show that model's 1/X/2 outcome plus the most likely scorelines.

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { LEAGUES } from "../../shared/competitionList";
import { CURRENT_SEASON } from "../../shared/currentSeason";
import { getStandings } from "../../backend-requests/competitions";
import {
  DEFAULT_MODEL,
  getModels,
  getPrediction,
} from "../../backend-requests/predictions";
import PredictionModelSelect from "../../shared/PredictionModelSelect";
import PredictionResult from "./PredictionResult";

function MatchPredictionPage() {
  const [leagueId, setLeagueId] = useState<number | null>(null);
  const [homeId, setHomeId] = useState<number | null>(null);
  const [awayId, setAwayId] = useState<number | null>(null);
  const [model, setModel] = useState(DEFAULT_MODEL);

  // Poisson needs a completed season, Elo works on the current one. The model says
  // which it is; the list is already cached by the picker below.
  const { data: models } = useQuery({
    queryKey: ["models"],
    queryFn: getModels,
  });
  const usesCurrentSeason = models?.find(
    (info) => info.name === model,
  )?.uses_current_season;
  const season = usesCurrentSeason ? CURRENT_SEASON : CURRENT_SEASON - 1;

  // Teams for the two pickers come from the chosen league's standings table.
  // `enabled` skips the request until a league is picked, so we never call the
  // API with a null id.
  const { data: standings } = useQuery({
    queryKey: ["standings", leagueId, season],
    queryFn: () => getStandings(String(leagueId), season),
    enabled: leagueId !== null,
  });

  // Turn standings rows into a plain team list for the <option>s. `?? []` keeps
  // it an array while data is still loading or no league is chosen yet.
  const teams = standings?.map((standing) => standing.team) ?? [];

  // The two chosen teams, looked up by id. Undefined when a pick is not in this
  // season's league, which happens after switching to a model on another season.
  const homeTeam = teams.find((team) => team.id === homeId);
  const awayTeam = teams.find((team) => team.id === awayId);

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
      leagueId,
      homeId,
      awayId,
      season,
      model,
    ],
    queryFn: () =>
      getPrediction(homeId!, awayId!, leagueId!, season, model),
    enabled: !!homeTeam && !!awayTeam && homeId !== awayId,
  });

  return (
    <div className="max-w-2xl mx-auto p-4">
      <h2>Predict a match</h2>
      <div className="flex flex-col gap-2">
        <select
          value={leagueId ?? ""}
          onChange={(e) => {
            setLeagueId(Number(e.target.value));
            // Teams from the old league no longer apply — reset both picks.
            setHomeId(null);
            setAwayId(null);
          }}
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

        {teams.length > 0 && (
          <div className="flex gap-2 items-center">
            <select
              value={homeTeam?.id ?? ""}
              onChange={(e) => setHomeId(Number(e.target.value))}
              className="border rounded px-2 py-1"
            >
              <option value="" disabled>
                Home team
              </option>
              {teams.map((team) => (
                <option key={team.id} value={team.id}>
                  {team.name}
                </option>
              ))}
            </select>
            <span>vs</span>
            <select
              value={awayTeam?.id ?? ""}
              onChange={(e) => setAwayId(Number(e.target.value))}
              className="border rounded px-2 py-1"
            >
              <option value="" disabled>
                Away team
              </option>
              {teams.map((team) => (
                <option key={team.id} value={team.id}>
                  {team.name}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {homeId !== null && homeId === awayId && (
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
