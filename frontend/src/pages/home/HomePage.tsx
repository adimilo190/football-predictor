// src/pages/home/HomePage.tsx
// The landing page and the app's table of contents: two feature entries (the
// predictor and the team search) above a country-by-country accordion.
//
// The accordion is built from the native <details>/<summary> pair rather than
// React state: the browser handles expanding and collapsing for free, and it stays
// keyboard-accessible without us writing a line of logic. The competition list
// itself comes from shared/competitionList.ts, so this file only decides how to
// draw it.

import { Link } from "react-router-dom";
import { COUNTRIES, EUROPEAN_COMPETITIONS } from "../../shared/competitionList";

function HomePage() {
  return (
    <>
      <div className="max-w-2xl mx-auto p-4 flex flex-col gap-2">
        <Link
          to="/simulate"
          className="border rounded-lg p-3 font-semibold hover:text-white"
        >
          🎲 Simulate season
        </Link>
        <Link
          to="/predict"
          className="border rounded-lg p-3 font-semibold hover:text-white"
        >
          🔮 Predict match
        </Link>
        <Link
          to="/teams"
          className="border rounded-lg p-3 font-semibold hover:text-white"
        >
          🔍 Find team
        </Link>
        {/* Each country expands to its league (table) + cup (bracket) */}
        {COUNTRIES.map((country) => (
          <details
            key={country.name}
            className="border rounded-lg hover:text-white"
          >
            <summary className="cursor-pointer font-semibold p-3">
              {country.name}
            </summary>
            <div className="flex flex-col gap-1 px-3 pb-3">
              <Link
                to={`/leagues/${country.league.id}`}
                className="hover:underline"
              >
                {country.league.name}
              </Link>
              <Link
                to={`/bracket/${country.cup.id}`}
                className="hover:underline"
              >
                {country.cup.name}
              </Link>
            </div>
          </details>
        ))}
        <details className="border rounded-lg hover:text-white">
          <summary className="cursor-pointer font-semibold p-3">
            European Competitions
          </summary>
          <div className="flex flex-col gap-1 px-3 pb-3">
            {EUROPEAN_COMPETITIONS.map((comp) => (
              <Link
                key={comp.id}
                to={`/bracket/${comp.id}`}
                className="hover:underline"
              >
                {comp.name}
              </Link>
            ))}
          </div>
        </details>
      </div>
    </>
  );
}

export default HomePage;
