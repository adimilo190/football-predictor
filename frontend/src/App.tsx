// src/App.tsx
// Layout + routing: the shared header (clickable title, always back to the home
// page) sits above <Routes>, which swaps in one page component depending on the
// URL. This is a single-page app - the router changes what renders without the
// browser ever reloading the page.
//
// A path segment starting with ":" is a parameter; the page reads it with
// useParams (e.g. "/leagues/39" -> id = "39").

import { Route, Routes, Link } from "react-router-dom";
import HomePage from "./pages/home/HomePage";
import LeagueTablePage from "./pages/league-table/LeagueTablePage";
import CupBracketPage from "./pages/cup-bracket/CupBracketPage";
import TeamSearchPage from "./pages/team-search/TeamSearchPage";
import TeamMatchesPage from "./pages/team-matches/TeamMatchesPage";
import MatchPredictionPage from "./pages/match-prediction/MatchPredictionPage";
import SeasonSimulationPage from "./pages/season-simulation/SeasonSimulationPage";
import NotFoundPage from "./pages/not-found/NotFoundPage";
function App() {
  return (
    <>
      <header className="border-b border-gray-200">
        <Link
          to="/"
          className="inline-block transition hover:opacity-80 hover:underline"
        >
          <h1>⚽ Football Predictor</h1>
        </Link>
      </header>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/leagues/:id" element={<LeagueTablePage />} />
        <Route path="/bracket/:id" element={<CupBracketPage />} />
        <Route path="/teams" element={<TeamSearchPage />} />
        <Route path="/teams/:id" element={<TeamMatchesPage />} />
        <Route path="/predict" element={<MatchPredictionPage />} />
        <Route path="/simulate" element={<SeasonSimulationPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </>
  );
}

export default App;
