# File map — what every file and folder is for

> The whole project summarised in one place: what lives in every file/folder and why.
> **This file is updated whenever the structure changes** (a new file = a new entry here) —
> it is a fixed part of the end-of-session ritual.
> State as of: Session 24 (2026-12-28) — Elo ranks: `elo_ranks.py` in
> `backend/app/prediction/`, `team_elo.py` in `backend/app/frontend_endpoints/` and the
> badge `EloRankBadge.tsx` in `frontend/src/shared/`. The project is deployed:
> frontend https://football-predictor-adimilo190.vercel.app,
> API https://football-predictor-ac40.onrender.com

---

## Root directory

| File / folder | What it is and what it is for |
|---|---|
| `backend/` | **Everything Python**: the FastAPI application, migrations and tests — details below |
| `frontend/` | **Frontend code** (React + TypeScript + Vite + Tailwind) — details below |
| `docs/` | **Project documentation** (goals, plan, logs, decisions) — details below |
| `README.md` | **The repo's front page** — what the project is, links to the live demo and `/docs`, how the Poisson model works (with its known limitations), the architecture, the stack and local setup. The first thing anyone reading this repo sees |
| `venv/` | Python virtual environment (isolated packages). NOT in git. Used from `backend/` as `../venv/bin/python` |
| `.python-version` | Pins the Python version (3.10.12) so every machine builds with the same interpreter as the local venv |
| `.gitignore` | What git must NOT track (venv, `__pycache__`, `.env`, node_modules, dist) |
| `CLAUDE.md` | The working agreement: learning mode, rhythm (one step at a time), end-of-session ritual, environment (WSL, venv, PostgreSQL) |
| `.claude/` | Claude Code settings for this project (`settings.local.json` — tool permissions) |
| `.vscode/` | Local VS Code settings (`settings.json` — format-on-save: Ruff/Python 4 spaces, Prettier/TS 2 spaces). In `.gitignore` — NOT in git |
| `.git/` | Git's internal database (commit history). Never edited by hand |
| `__pycache__/`, `.ruff_cache/`, `.pytest_cache/` | Automatic Python / Ruff / pytest caches — safe to delete, they regenerate. NOT in git |

---

## `backend/` — everything Python

Commands run from this folder (`cd backend`): `../venv/bin/uvicorn app.main:app --reload`.
Render builds from it too (**Root Directory = `backend`** in its panel).

| File / folder | What it is and what it is for |
|---|---|
| `app/` | The application itself — details below |
| `migrations/` + `alembic.ini` | **Database schema history** (Alembic) — details below |
| `tests/` | **pytest tests** — details below |
| `.env` | **SECRETS**: `DATABASE_URL`, `API_FOOTBALL_KEY`, `IMPORT_TOKEN`, `ALLOWED_ORIGINS`. NOT in git — never commit it! |
| `.env.example` | A template for `.env` with no real values — it IS in git, so everyone knows which variables to set |
| `Procfile` | **Deployment**: the one command the hosting provider runs — `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}` (migrations first, then the server on the port the host assigns) |
| `requirements.txt` | Frozen Python package versions — `pip install -r requirements.txt` recreates the environment (run `pip freeze` after every install) |

### `backend/app/` — the application

| Folder / file | In one sentence |
|---|---|
| `main.py` | Starts the app and plugs the endpoints in |
| `football_api_import/` | How data comes **in**: API-Football → our database |
| `frontend_endpoints/` | How data goes **out**: our database → the frontend |
| `response_schemas.py` | What the answers look like (JSON) |
| `prediction/` | How predictions and simulations are computed |
| `database/` | How data is stored |
| `config.py`, `constants.py` | Settings and fixed values |

In detail, from the bottom up:

| File | What it does |
|---|---|
| `__init__.py` | Marks the folder as a package, which is what makes `from app...` imports work |
| `config.py` | **The single source of configuration.** The `Settings` class (pydantic-settings) loads `.env`, validates it and fails loudly at startup if something is missing. Also holds the `ALLOWED_ORIGINS` → list split (CORS) and the validator rewriting a legacy `postgres://` URL to `postgresql://`. Everywhere else: `from app.config import settings` |
| `database/connection.py` | **The PostgreSQL connection**: `engine`, `SessionLocal` (session factory), `Base` (model base class) + the `get_db` dependency (one session per request; it lives here to avoid an import cycle) |
| `database/tables.py` | **The database tables as SQLAlchemy classes** (not called `models.py`, because here "model" means a prediction model): `League` (competition), `Team` (a club — no league, because it plays in several), `Standing` (one table row: league + team + season + statistics), `Fixture` (a match: **two** FKs into `teams` — home/away, score, date, round, status) |
| `response_schemas.py` | **Pydantic schemas = the API contract** (what goes out): `LeagueResponse`, `TeamResponse`, `TeamEloResponse` (rank, rating, matches played), `TeamWithEloResponse` (a team + its Elo), `StandingResponse` (nested team and Elo), `FixtureResponse` (two teams, nullable goals), `BracketRound` (a round + its matches; built by hand), `PredictionResponse`+`ScoreLine` (the prediction: P(1/X/2) + top scores; computed values, so no `from_attributes`) |
| `constants.py` | **Business constants**: `TARGET_LEAGUE_IDS` (**15** competitions = `DOMESTIC_LEAGUE_IDS` + `DOMESTIC_CUP_IDS` + `EUROPEAN_COMPETITION_IDS` with CL/EL/Conference), `DEFAULT_SEASON = 2024`, `KNOCKOUT_ROUNDS` (round names for the `knockout_only` filter), `FINISHED_STATUSES` (`{FT, AET, PEN}` — a played match, for `past-matches`), `POISSON_HOME_ADVANTAGE = 1.3` (a multiplier), and the `ELO_*` settings: starting rating of each league, the lowest rating of each rank, K, home advantage in points, draw factor, which rounds count, how many similar matches to draw from, how many seasons stay in memory |
| `main.py` | **A thin entry point** (~35 lines): creates the `FastAPI` app, configures **CORS** (origins from the env variable), registers the routers. The endpoints live in `football_api_import/` and `frontend_endpoints/`. Documentation: `/docs` (Swagger UI) |
| `football_api_import/`, `frontend_endpoints/` | **The endpoints, split by the direction of the data** — details below |
| `prediction/` | **The prediction models and the season simulator** — pure logic, independent of the API — details below |

**Data flow:** `.env` → `config.py` → `database/connection.py` → `database/tables.py` → (`response_schemas.py` +) `frontend_endpoints/` ← `main.py`.
**Import flow:** API-Football → `football_api_import/` → `database/tables.py`.

### `backend/app/football_api_import/` — API-Football → our database

Nobody pushes data to us: calling a `POST /import-*` endpoint makes the backend ask
API-Football and store the answer.

| File | What it does |
|---|---|
| `__init__.py` | Makes the folder a package |
| `import_endpoints.py` | **The trigger**: `POST /import-leagues`, `POST /import-standings`, `POST /import-fixtures` (leagues + cups + European = `TARGET_LEAGUE_IDS`). Each one fetches, saves and makes a single commit, so an import is stored completely or not at all. Importing fixtures also clears the Elo ratings kept in memory. **The whole router requires the `X-Import-Token` header** |
| `fetch_from_api.py` | **Extract**: `fetch_leagues`, `fetch_league_standings`, `fetch_fixtures` — the only file that talks to API-Football. Returns the rows exactly as sent; for standings and fixtures a failed request or an `errors` field becomes a 502 |
| `save_to_database.py` | **Transform + Load**: `insert_new_leagues`, `upsert_league_standings`, `upsert_team`, `upsert_fixtures` (upsert = update the row if it exists, insert it otherwise). Never commits by itself |
| `import_token.py` | **Guard for the admin endpoints**: the `require_import_token` dependency checks the `X-Import-Token` header against `settings.IMPORT_TOKEN` (`secrets.compare_digest`, 401 when missing or wrong). Attached to the whole imports router, so the write endpoints are not public once deployed |

### `backend/app/frontend_endpoints/` — our database → the frontend

Public and read-only: these endpoints never contact API-Football. One file per topic.

| File | What it does |
|---|---|
| `__init__.py` | Makes the folder a package |
| `competitions.py` | **Reads**: `GET /leagues`, `GET /leagues/{id}/standings` (sorted by `rank`, `joinedload` against N+1; every row carries the team's Elo as it was after that season), `GET /leagues/{id}/fixtures` (flat list), `GET /leagues/{id}/bracket` (grouped by round + the `knockout_only` filter), `GET /leagues/{id}/seasons` (**available seasons** — a `UNION` of seasons from `standings` (leagues) and `fixtures` (cups), feeding both the table and bracket selectors). Helper `query_fixtures` (DRY) |
| `teams.py` | **Team reads**: `GET /teams/{id}` (the team with its current Elo), `GET /teams/{id}/past-matches` (latest finished — `or_` home/away + `FINISHED_STATUSES` + `date desc` + `limit`), `GET /teams/{id}/future-matches` (next scheduled — `status NS` + `date asc`), `GET /teams?search=` (search — `name.ilike("%…%")`, `limit 20`, each team with its Elo). Matches/results are **cross-competition** (a team's form regardless of the competition) |
| `team_elo.py` | **The Elo part of a team**, shared by the two files above: `latest_season()`, `team_elo()` (rank + numbers, hidden for an unranked team) and `team_with_elo()` |
| `predictions.py` | **Prediction and simulation**, three endpoints, all going through the registry so none of them knows which model it holds: `GET /predict` (two teams → P(1/X/2) + top 5 scores if the model has them; both must be in `league_id`, unless the model supports cross-league matches; 404 if either has no `standings`), `GET /leagues/{id}/simulate` (**Monte Carlo** — `season`, `model`, `iterations` bounded 1–10000, `strength_season` defaulting to the current season or the previous one, depending on the model's `uses_current_season`, `seed`; returns the predicted final table with a probability for every position) and `GET /models` (the registry's metadata — the only endpoint with no database dependency). Maps `UnknownModelError` → 400 and a missing league/season → 404; a `ValueError` from the simulator is deliberately left to become a 500, since it means our own data is inconsistent |

### `backend/app/prediction/` — prediction models and the season simulator

A separate package: **pure prediction logic**, with no FastAPI anywhere in it. Layers:
`poisson_team_strength.py` (data→λ) → `poisson_math.py` (λ→probabilities, no DB) →
`poisson_model.py`, and `elo_ratings.py` (matches→ratings) → `elo_math.py` (no DB) →
`elo_model.py`. Both models stand behind the same contract →
`model_registry.py` (name→model) → `season_simulation.py` (a model→a simulated season).
Everything above the contract works with **any** model, so adding one touches only
`model_registry.py`.

Convention for this package: **plain classes with `__init__`** — no `@dataclass`, no
`NamedTuple` (see `CLAUDE.md`).

| File | What it does |
|---|---|
| `__init__.py` | Makes `prediction/` a package |
| `model_interface.py` | **The model contract**: `PredictionModel(abc.ABC)` — metadata as class attributes (`name`, `label`, `description`, `supports_cross_league`, `uses_current_season`), `__init__(db, league_id, season)`, abstract `probabilities()` and `sample()`, default `top_scorelines()` and `sample_many()`. An ABC rather than a `Protocol`, because it fails at construction time and the project has no mypy |
| `poisson_model.py` | **Model #1 behind the contract**: owns no maths — it wires `poisson_math.py` to a `LeagueStrength` built once in its `__init__`. Overrides `sample_many()` to draw a whole season in one numpy call (measured 8x faster than the base loop) and strips numpy scalars so the contract returns plain Python numbers |
| `model_registry.py` | **Name → model**: the explicit `MODELS` dict, `DEFAULT_MODEL`, `build_model()`, `get_model_class()`, `UnknownModelError` (its message lists what is available) and `list_models()`, which reads class metadata without a database session |
| `season_simulation.py` | **Monte Carlo over a season**: `TeamStart` (the table a simulation begins from), `TeamOutcome` (a team's odds of every place + average points), `final_table()` (points → goal difference → goals scored) and `simulate_season()` — one `sample_many()` call, then a loop that re-copies the starting table every iteration and counts finishing positions. Model-agnostic: it only ever calls the contract |
| `poisson_math.py` | **Pure maths** (no DB): `poisson_pmf` (`λ^k·e^-λ/k!`), `goal_distribution` (the vector P(0..max)), `score_matrix` (`np.outer` of the two distributions + normalisation), `match_outcome_probabilities` (`np.tril(-1)`/`trace`/`triu(1)` → P(1/X/2)), `top_scorelines` (the n most likely scores) |
| `poisson_team_strength.py` | **λ from data** (`standings`), for the Poisson model only. `LeagueStrength` reads one league and season in a **single query**, computes the baseline (goals an average team scores in one match) and every team's attack/defence in its constructor, then answers `lambdas(home_id, away_id)` from a dictionary. A team with no row — a promoted side — gets a neutral 1.0/1.0, a documented simplification. Raises `ValueError` when the league/season has no matches played. The predictor is **within-league**: strength is relative to one league's own average |
| `elo_math.py` | **Pure maths** (no DB): expected score from two ratings, the actual score of a match, K, the rating change, and 1/X/2 from the expected score |
| `elo_ratings.py` | **Ratings from matches**: `counts_for_elo()` decides which rounds count, `EloRatings` finds each team's league (it sets the starting rating) and replays them in date order and keeps ratings, match counts and the history of (expected score, goals). `get_elo_ratings()` computes a season once and keeps it in memory until `clear_elo_ratings()`, which the fixtures import calls |
| `elo_ranks.py` | **Rating → rank**: `elo_rank(rating, matches_played)` returns e.g. `"Gold 3"`, or `"Unranked"` below 30 matches. The thresholds are in `constants.py` |
| `elo_model.py` | **Model #2 behind the contract**: 1/X/2 from the rating difference, goals drawn from the 1000 past matches closest in expected score with the same outcome. Works between leagues, on the current season; offers no exact scorelines |

---

## `frontend/` — frontend code (React + TypeScript + Vite + Tailwind)

A single-page application. Run with `npm run dev` (inside WSL, Node through `nvm`). Node/npm and `node_modules` are NOT in git.

### `frontend/` — configuration files (root)

| File / folder | What it does |
|---|---|
| `index.html` | The page skeleton: `<div id="root">` + `<script src="/src/main.tsx">`. The entry point React injects the app into |
| `package.json` | JS dependencies (React 19, `react-router-dom`, `@tanstack/react-query`, `tailwindcss`, Vite, oxlint, prettier, TypeScript) + the `dev`/`build`/`lint`/`format` scripts |
| `package-lock.json` | Exact frozen versions of every package (the JS equivalent of `requirements.txt`) |
| `vite.config.ts` | Vite configuration: the React and Tailwind plugins |
| `vercel.json` | **Deployment**: rewrites every path to `index.html`, so entering `/predict` directly (or refreshing on it) serves the app instead of a 404 — routing belongs to React Router, and the server must not try to find a file by that name |
| `tsconfig*.json` | TypeScript configuration (`tsconfig.json` ties it together, `.app`/`.node` — app code and tooling separately) |
| `.env` | Per-environment configuration: `VITE_API_URL` (the backend address). NOT secret (it ends up in the bundle) but NOT in git |
| `.env.example` | The template for the frontend `.env` — it IS in git |
| `public/` | Files served statically as-is (e.g. the favicon) |
| `README.md` | How to run the frontend and what each folder in `src/` holds |

### `frontend/src/` — application code

Grouped by **what you see on screen**: the URL names the folder in `pages/`, and the file
ending in `Page.tsx` is where that screen begins.

```
src/
  main.tsx                 starts React
  App.tsx                  shared header + which URL opens which page
  globalStyles.css         colours, fonts, Tailwind
  pages/                   one folder per screen, with everything only it uses
    home/                  /
    league-table/          /leagues/:id
    cup-bracket/           /bracket/:id
    team-search/           /teams
    team-matches/          /teams/:id
    match-prediction/      /predict
    season-simulation/     /simulate
    not-found/             any other address
  shared/                  pieces used by more than one screen
  backend-requests/        every call to the backend
```

| File | What it does |
|---|---|
| `main.tsx` | **React's entry point**: mounts `<App/>` into `#root`, wrapped in `BrowserRouter` (routing) and `QueryClientProvider` (the TanStack Query cache); imports `globalStyles.css` |
| `App.tsx` | **Layout + routing**: a shared `<header>` (clickable title → `/`) above `<Routes>`; routes `/` → `HomePage`, `/leagues/:id` → `LeagueTablePage` (table), `/bracket/:id` → `CupBracketPage` (bracket), `/teams` → `TeamSearchPage` (search), `/teams/:id` → `TeamMatchesPage` (a team's matches), `/predict` → `MatchPredictionPage` (the predictor), `/simulate` → `SeasonSimulationPage` (the season simulator), `*` → `NotFoundPage` |
| `globalStyles.css` | Global styles: `@import "tailwindcss"` (utilities + preflight) + theme variables and `#root`/`h1` rules. **The dark theme is forced** (dark values in `:root` + `color-scheme: dark`, the `@media prefers-color-scheme` gate removed). ⚠️ The global `h1`/`h2` rules (font/margin) come from the template — being unlayered, they outrank Tailwind utilities; scheduled for cleanup |

#### `pages/` — one folder per screen

| File | What it does |
|---|---|
| `home/HomePage.tsx` | The home page: a **"Simulate season"** card → `/simulate` (the simulator) + a **"Predict match"** card → `/predict` (the predictor) + a **"Find team"** card → `/teams` (search) + an **accordion** built on `<details>` — 6 countries (`COUNTRIES`: league→`/leagues/:id`, cup→`/bracket/:id`) + "European Competitions" (→`/bracket/:id`) |
| `league-table/LeagueTablePage.tsx` | The league page: reads `:id` (`useParams`); **the season selector** — `useState` for the chosen season (UI state) + `useQuery(getSeasons)` (the list) + a `<select>`; passes `leagueId`+`season` to `LeagueTable` |
| `league-table/LeagueTable.tsx` | The league table: a `season` prop; `useQuery(["standings", leagueId, season], getStandings)` (**the season in the key** = a cache per season) → `data`/`isLoading`/`isError`, renders a `<table>` with a rank badge next to each team |
| `cup-bracket/CupBracketPage.tsx` | The cup competition page: reads `:id` through `useParams` (with a guard), a season selector, passes both to `CupBracket` |
| `cup-bracket/CupBracket.tsx` | The cup bracket: `useQuery(getBracket)` → `buildBracketTree()` → round columns, cards positioned at the computed rows and SVG lines joining a tie to the one its winner went on to play |
| `cup-bracket/bracketTree.ts` | **Where each tie goes in a cup bracket** (no React): `groupIntoMatchups()` folds a two-legged tie into one node; `buildBracketTree()` starts from the last known round and walks backwards, placing next to each tie the ones its two teams came from. The API never says which tie feeds which — it is recovered from the teams. Handles byes and rounds that are not drawn yet |
| `team-search/TeamSearchPage.tsx` | **Team search**: a controlled `<input>` → `useDelayedValue(300)` → `useQuery(["teamSearch", term], searchTeams, enabled: term.length>0)`; results as a rank badge + `<Link to={/teams/:id}>` + rating and match count. States rendered through a variable + `if` (so the input stays on screen) |
| `team-search/useDelayedValue.ts` | **Custom hook** `useDelayedValue<T>(value, delayMs)`: a delayed copy of a value (`useState` + `useEffect` + `setTimeout` + a `clearTimeout` cleanup). Used by `TeamSearchPage` — fetch once typing stops, not on every keystroke |
| `team-matches/TeamMatchesPage.tsx` | **A team's page** (`/teams/:id`): three `useQuery` calls (`getTeam`/`getPastMatches`/`getFutureMatches`), guards after the hooks; the `fixtureToMatchup` adapter + `MatchCard` reuse; a header (crest, name, rank badge, Elo) + two columns past/future (`flex gap-8`) |
| `match-prediction/MatchPredictionPage.tsx` | **The predictor** (`/predict`): a model, two teams, then `useQuery(getPrediction)` (**`enabled`**: both picked and different) → `PredictionResult`. What the page offers depends on the model's metadata from `/models`: `supports_cross_league` gives each team its own league picker, `uses_current_season` picks the season. Teams come from the standings table (`useLeagueTeams`) |
| `match-prediction/TeamSelect.tsx` | The team picker for one side of the match |
| `match-prediction/PredictionResult.tsx` | **Prediction visualisation**: three 1/X/2 bars (the internal `OutcomeBar` — **DRY**, a `bg-gray-700` track + a fill whose `%` width comes from an **inline style**, because the value is dynamic; dark emerald/amber/sky colours) + the list of most likely scores, hidden when the model has none. Receives `prediction` + team names through **props** (presentation only) |
| `season-simulation/SeasonSimulationPage.tsx` | **The season simulator** (`/simulate`): a league picker + `PredictionModelSelect` → `useQuery(getSimulation)` (**`enabled`** until a league is chosen) → `PredictedTable`, with the full matrix behind a "Show the full matrix" toggle. It simulates `CURRENT_SEASON`, the only one with unplayed fixtures; the season team strengths come from is left to the backend, as it depends on the model. The page is **not** `max-w-2xl`: the matrix is twenty columns wide |
| `season-simulation/PredictedTable.tsx` | **The predicted final table**: place (= row order, the backend sorts by average points), team with crest, average points, and the odds of the title / top four / relegation — all three **slices** of one `position_probabilities` list (`[0]`, `slice(0, 4)`, `slice(-3)`). ⚠️ The three-down rule is the Premier League's; the Bundesliga relegates two plus a play-off |
| `season-simulation/PositionHeatmap.tsx` | **The full position matrix** (teams × places), shaded by probability. Colours come from `HEAT_SCALE`, a threshold table of **complete** class names — Tailwind scans source as text, so `bg-emerald-${n}` would never reach the stylesheet. Cells below 1% stay blank on purpose |
| `not-found/NotFoundPage.tsx` | **404** (the `*` route): the requested path echoed in a `<code>` block and a link home — the debt left by the Vercel SPA rewrite in Session 19 |

#### `shared/` — used by more than one screen

| File | What it does |
|---|---|
| `MatchCard.tsx` | A tie card: two teams (crest + name) + per-leg scores in boxes; for a two-legged tie, `1/2/Σ` headers and the aggregate; a row of match dates/times (the `formatDate` helper, `toLocaleString`). **Reused in `TeamMatchesPage`** as well (a single match = a tie with one leg, through the `fixtureToMatchup` adapter). Dark-theme styling (`bg-gray-800` card, `bg-gray-700` boxes) |
| `EloRankBadge.tsx` | **The rank graphic**, drawn as SVG: the colour is the rank, the number of stars is the step; Elite has one big ruby star, Unranked a grey question mark. The rating and match count appear on hover. Used in the league table, the team search and on the team page |
| `PredictionModelSelect.tsx` | **The model picker**: fetches its own list (`useQuery(["models"], getModels)`, the same arrangement as `LeagueTable`), renders a `<select>` where the option value is the model's `name` (what travels in `?model=`) and the text is its `label`. Used on both `/simulate` and `/predict`; the shared query key means **one** request serves both |
| `LeagueSelect.tsx` | **The league picker**, used on `/predict` and `/simulate` |
| `currentSeason.ts` | `CURRENT_SEASON` — the season being played now, to change once a year |
| `useSeasonSelector.ts` | **Custom hook** `useSeasonSelector(id)`: the season list (`useQuery`) + the user's choice (`useState`) + the effective season (`selectedSeason ?? seasons[0]` = **derived state**, newest by default). Reused by `LeagueTablePage` + `CupBracketPage` |
| `formatPercent.ts` | **Display formatting**: `formatPercent(probability, digits = 1)` — the 0–1 → percent conversion in one place. The precision is a parameter: one decimal for the predictor's analytic numbers, **zero** for the simulator, where 1000 iterations carry about ±1.5 percentage points of noise |
| `competitionList.ts` | The navigation model: types `Competition`/`Country` + `COUNTRIES` (6 countries: league+cup), `LEAGUES` (the leagues alone — only they have a standings table, so every prediction picker reads this one) and `EUROPEAN_COMPETITIONS` (CL/EL/Conference) — ids from API-Football |

#### `backend-requests/` — every call to the backend

The files match the backend one to one, so an endpoint and its caller share a name.

| File | What it does |
|---|---|
| `competitions.ts` | ↔ `frontend_endpoints/competitions.py`: `getStandings(leagueId, season)`, `getSeasons(leagueId)`, `getBracket(leagueId, season, knockoutOnly)`. Every function here throws when `!res.ok`, so TanStack Query sees an error, and is used as a `queryFn` |
| `teams.ts` | ↔ `frontend_endpoints/teams.py`: `searchTeams(search)` (`encodeURIComponent` on what the user typed), `getTeam(id)`, `getPastMatches(id)`, `getFutureMatches(id)` |
| `predictions.ts` | ↔ `frontend_endpoints/predictions.py`: `getPrediction(homeId, awayId, leagueId, season, model)` (five positional parameters is the limit — a sixth means an options object), `getSimulation(leagueId, season, model)`, `getModels()` and `DEFAULT_MODEL`, a mirror of `model_registry.DEFAULT_MODEL`. Query keys are in snake_case, as the backend names them |
| `responseTypes.ts` | ↔ `response_schemas.py`: the TypeScript types of every response (`Team`, `TeamElo`, `TeamWithElo`, `Standing`, `Fixture`, `BracketRound`, `Prediction`, `Simulation`…) |
| `backendUrl.ts` | `API_BASE_URL` from `VITE_API_URL` (`import.meta.env` + a fallback). The single source of the backend address |

**Flow:** `main.tsx` → `App.tsx` (routing) → `pages/` (+ `shared/`) → `backend-requests/` → backend.

---

## `backend/tests/` — automated tests (pytest)

| File | What it does |
|---|---|
| `__init__.py` | Makes `tests/` a package (pytest then adds `backend/` to `sys.path`) |
| `conftest.py` | **Test infrastructure**: an isolated **in-memory SQLite** database (`StaticPool`), `get_db` swapped through `app.dependency_overrides`, an autouse fixture wiping the database per test, the `client`/`db_session` fixtures |
| `test_endpoints.py` | **30 tests** of the endpoints (Arrange–Act–Assert, each seeding its own data): `/`, `/leagues`, `/standings`, `/fixtures`, `/bracket` (all rounds + proof of sorting, and the `knockout_only` filter), `/seasons` (the `UNION` of standings+fixtures + dedup + order), `/teams/{id}/past-matches` (an airtight scenario for `or_`/status/order), `/teams/{id}/future-matches` (`NS`+`asc`), `/teams?search=` (`ilike` substring + case-insensitivity + `order_by` + an empty result), Elo in the search, the tables (each season with its own ratings) and `/teams/{id}`, wrong ids → 404 (standings + team), `/predict` (P(1/X/2) summing to ≈1 + top 5) and a 404 for a team outside the league |
| `test_poisson_math.py` | **5 tests** of the pure Poisson maths (no DB, known values): `poisson_pmf`, `goal_distribution` (sums to ≈1), `score_matrix` (shape + the 1:0 cell), `match_outcome_probabilities` (61/21/18), `top_scorelines` (ordering) |
| `test_elo_math.py` | **6 tests** of the Elo formulas, against hand-computed values |
| `test_elo_ranks.py` | **5 tests** of the ranks: thresholds, rounding, too few matches, the order of the list |
| `test_elo_ratings.py` | **11 tests** of the ratings: which matches count, the starting rating of a league, date order, and the memory (computed once, refreshed by an import) |
| `test_elo_model.py` | **5 tests** of the Elo model: probabilities, drawn scores, reproducibility, too little history |
| `test_season_simulation.py` | **9 tests** of the simulator, with **no database at all**: `simulate_season` takes a model object, so two stand-ins (`AlwaysHomeWinsModel`, `RandomGoalsModel`) replace `PoissonModel` entirely — which also covers the default `sample_many()` inherited from `model_interface.py`. Checks that every row and every column of the probability matrix sums to 1, that a seed makes a run reproducible, that the starting table is never modified (the test that replaces a dataclass's `frozen=True`), that an unbeaten team always takes the title, that an empty fixture list returns the current table, that a fixture naming an unknown team raises, and both of `final_table`'s tie-breaks. Together with the rest: **pytest 71/71** |

**Running them:** `../venv/bin/pytest -v` in `backend/` (inside WSL). The tests never touch the real database or API-Football.

---

## `backend/migrations/` — database schema history (Alembic)

A migration is a versioned change to the schema (like a commit, but for the table structure). The schema is managed EXCLUSIVELY by Alembic (no `create_all`, no manual DROPs).

| File / folder | What it does |
|---|---|
| `alembic.ini` (in `backend/`) | Alembic configuration; the database address there is a placeholder — the real one is injected by `env.py` from `.env` |
| `env.py` | The startup script: the database URL from `settings` + the models' `Base.metadata` (so `--autogenerate` can see the differences between models and database) |
| `versions/` | **The migration files** (chained through `down_revision`): 1) `create leagues table`, 2) `add teams and standings tables`, 3) `create fixtures table` |
| `script.py.mako` | The template for new migrations |
| `README` | Alembic's default note |

**Workflow:** edit `app/database/tables.py` → `alembic revision --autogenerate -m "description"` → **read the generated file** → `alembic upgrade head`.

---

## `docs/` — project documentation

| File / folder | What it contains |
|---|---|
| `project-goals.md` | **WHAT we are building**: the goal (portfolio/CV) and the 5 phases (tables/brackets → favourites → predictor → simulator → ML) |
| `roadmap.md` | **HOW and WHEN**: the session plan up to 30 September, milestones, statuses, plus the **Risks** section (API limits) and the **Target UX vision** (future navigation) |
| `tech-stack.md` | **WHAT we are building it with**: the stack and environment notes |
| `progress.md` | A condensed list of everything done (one section per session) |
| `file-map.md` | This file — the project map (updated every session) |
| `sessions/` | **Session logs** (`session-NN.md`): what was done, decisions, lessons, TODO. Logs 01–21 use the file names from before the Session 22 reorganisation. Written in Polish — they are the owner's learning journal (see `sessions/README.md`) |

---

## Database (PostgreSQL in WSL, `football_db`)

Not a file in the repo, but part of the project:

| Table | What it holds |
|---|---|
| `leagues` | The **15** tracked competitions (6 leagues + 6 domestic cups + CL/EL/Conference; ids from API-Football, name, country, logo) |
| `teams` | Teams — **2452** (league + cup/European) |
| `standings` | League table rows: league + team + season + statistics — **572** (6 leagues × seasons **2022–2026**) |
| `fixtures` | Matches — **21,558** (leagues, domestic cups and CL/EL/Conference; seasons **2022–2026**) |
| `alembic_version` | Alembic's "bookmark" — the id of the currently applied migration |

---

## What is still to come (per the ROADMAP)

- **Deployment (Session 19)** — **DONE**: backend on Render (Frankfurt) + PostgreSQL on Neon (Frankfurt) + frontend on Vercel, with UptimeRobot keeping the free instance awake and a README written for external readers.
- **Next small items**: screenshots for the README (`docs/screenshots/`) and CI through GitHub Actions. The `*` route and the 404 page are **done** (Session 20).
- **More statistical models (next)** — Elo is done, ranks included; now Dixon-Coles, bookmaker-style odds and a model comparison tool, in that order (`roadmap.md`, Block 6). Each model is one new file in `backend/app/prediction/` plus a line in `model_registry.py`.
- **Machine learning (Phase 5)** — after the statistical models.
- **UI debt**: cleaning up the element selectors in `globalStyles.css` (Vite template leftovers), a loading state for the team lists in `MatchPredictionPage`.
- **A league-phase table** (CL/EL/Conference) — computed from matches or imported from standings (postponed).
- Older cup seasons start too late in the bracket: extending `KNOCKOUT_ROUNDS` with domestic cup rounds (so the FA Cup shows more than QF→Final).
