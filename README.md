# Football Predictor

League tables, cup brackets and statistical match predictions for Europe's top six
leagues — a full-stack project built with FastAPI, React and PostgreSQL.

**[Live demo](https://football-predictor-adimilo190.vercel.app)** ·
**[API documentation](https://football-predictor-ac40.onrender.com/docs)**

> The backend runs on a free hosting tier. It is kept warm by an uptime monitor, but if
> it has been idle the very first request can take up to a minute while the service
> wakes up.

<!-- Screenshots: add the images to docs/screenshots/ and uncomment this block.
## Screenshots

| League table | Cup bracket | Predictor |
|---|---|---|
| ![League table](docs/screenshots/table.png) | ![Cup bracket](docs/screenshots/bracket.png) | ![Predictor](docs/screenshots/predict.png) |
-->

## What it does

- **League tables** for the Premier League, La Liga, Serie A, Bundesliga, Ligue 1 and
  Primeira Liga, with a season selector covering 2022–2026 and each team's Elo rank.
- **Cup brackets** rendered as tournament trees for six domestic cups and the three UEFA
  competitions, with two-legged ties folded into a single node and aggregate scores.
- **Team pages** — search any of ~2,000 teams and see its Elo rating and rank, its latest
  results and upcoming fixtures across every competition it plays in.
- **Match predictor** — pick two teams (with Elo also from different leagues) and get the
  probability of a home win, draw or away win, plus, with Poisson, the five most likely
  scorelines.

The database holds 15 competitions, ~2,000 teams, league tables for seasons 2022–2026 and
~21,500 matches for the same seasons, all imported from
[API-Football](https://www.api-football.com/) and stored locally rather than proxied, so
the app never depends on a third-party API at request time.

## How the prediction works

There are two models to choose from, and both also drive the season simulator.

### Poisson

The first one is a **Poisson model**, the same starting point bookmakers use. Goals are
rare, independent events spread over 90 minutes, which is exactly what the Poisson
distribution describes.

1. **League baseline** — the average number of goals a team scores per match in that
   league and season.
2. **Attack and defence strength** — each team's goals scored and conceded per match,
   expressed relative to that baseline. An attack of `1.2` means "20% better than an
   average team in this league".
3. **Expected goals (λ)** — `baseline × own attack × opponent's defence`, with a flat
   1.3× home-advantage multiplier applied to the home side.
4. **Score matrix** — the outer product of both teams' goal distributions gives the
   probability of every scoreline; summing its lower triangle, diagonal and upper
   triangle yields P(home win), P(draw) and P(away win).

The maths lives in
[`backend/app/prediction/poisson_math.py`](backend/app/prediction/poisson_math.py) with no
database or framework dependencies, which is what makes it testable against hand-computed
values in [`backend/tests/test_poisson_math.py`](backend/tests/test_poisson_math.py).

**Known limitations (v1).** Strength is measured relative to a single league, so the
model cannot compare teams across leagues. It reads a single season's table, so it has no
sense of recent form, and the home advantage is a constant rather than something derived
from the data. Predictions for the current season use the last completed one, because
five rounds of data produce noisy strengths.

### Elo

Every team has a rating, updated after each match by how much the result differed from
what the ratings expected. It is built from every league match since 2022, plus European
matches and the late rounds of domestic cups.

1. **Expected score** — from the rating difference, plus 45 points for the home side.
2. **1/X/2** — the draw is most likely between equal teams; the rest is split by the
   expected score.
3. **Goals** (for the simulator) — drawn from the 1000 past matches closest in expected
   score that ended with the same outcome.

European cups link the leagues, so this model can compare teams across them. Each league
has its own starting rating, fitted to European matches of 2022–2024: league matches alone
say nothing about how strong a whole league is. On 189 matches between the six leagues
from 2025/26 and 2026/27, this lowered log-loss from 0.985 to 0.963.

The rating also gives each team a rank, from Bronze to Elite, once it has 30 matches.

### Which one is better

On 2159 league matches of 2025/26 and 2026/27, each predicted without knowing its result
(lower log-loss is better):

| Model | Log-loss | Correct 1/X/2 |
|---|---|---|
| Elo | **0.979** | **52.9%** |
| Poisson | 0.996 | 51.6% |

Matches of promoted teams are left out, because Poisson has no data for them.

**Planned.** A Dixon-Coles style model with time-weighted blending
of several seasons and a low-score correction, then a head-to-head comparison of all models
on log-loss and accuracy. A machine-learning model trained on historical data comes last.

## Architecture

```
Browser
   │
   ▼
Vercel ─────────────► Render ─────────────► Neon
static React bundle   FastAPI (Python)      PostgreSQL
                             │
                             └──► API-Football (imports only, never at request time)
```

Three separate services, because they are three different kinds of thing: the frontend is
a set of static files, the backend is a long-running process, and the database is state
that must not be lost. All three run in or near Frankfurt to keep round trips short.

## Repository layout

```
backend/                     FastAPI application
  app/football_api_import/   API-Football -> our database
  app/frontend_endpoints/    our database -> the frontend
  app/prediction/            prediction models and the season simulator
  app/database/              the connection and the table definitions
  migrations/                database schema history (Alembic)
  tests/                     pytest
frontend/                    React application
  src/pages/                 one folder per screen
  src/shared/                pieces used by more than one screen
  src/backend-requests/      every call to the backend
docs/                        goals, roadmap, file map, session logs
```

## Tech stack

**Backend** — FastAPI (async, typed, generates its own OpenAPI docs), SQLAlchemy 2.0 ORM,
PostgreSQL, Alembic for versioned schema migrations, httpx for the async ETL, numpy for
the model, pytest for tests, Ruff for linting and formatting.

**Frontend** — React 19 with TypeScript, Vite, Tailwind CSS v4, React Router for
client-side routing, TanStack Query for server state (caching, loading and error states),
oxlint and Prettier.

**Infrastructure** — Vercel (frontend), Render (backend), Neon (serverless Postgres),
UptimeRobot (monitoring).

A few decisions worth calling out:

- **Data is imported, not proxied.** API-Football allows a limited number of requests, so
  the app owns its data and refreshes it on demand through explicit import endpoints.
- **Writes are separated from reads.** The `POST /import-*` endpoints spend the API quota
  and write to the database, so they require a shared secret in an `X-Import-Token`
  header; everything else is public.
- **The schema is owned by Alembic.** No `create_all`, no manual DDL — migrations run
  automatically on every deploy.

## API

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/leagues` | Every tracked competition |
| `GET` | `/leagues/{id}/standings?season=` | League table for a season |
| `GET` | `/leagues/{id}/fixtures?season=` | Flat list of matches |
| `GET` | `/leagues/{id}/bracket?season=&knockout_only=` | Matches grouped by round |
| `GET` | `/leagues/{id}/seasons` | Seasons available for that competition |
| `GET` | `/teams?search=` | Team search by name, with each team's Elo |
| `GET` | `/teams/{id}` | One team with its Elo rating and rank |
| `GET` | `/teams/{id}/past-matches?last=` | Latest finished matches |
| `GET` | `/teams/{id}/future-matches?next=` | Upcoming fixtures |
| `GET` | `/predict?home_id=&away_id=&league_id=&season=` | Match prediction (`&model=poisson` or `elo`) |
| `POST` | `/import-leagues`, `/import-standings`, `/import-fixtures` | ETL from API-Football (requires `X-Import-Token`) |

Interactive documentation is at [`/docs`](https://football-predictor-ac40.onrender.com/docs).

## Running it locally

Requires Python 3.10, Node.js 20+ and PostgreSQL.

```bash
git clone https://github.com/adimilo190/football-predictor.git
cd football-predictor
```

**Backend**

```bash
python3 -m venv venv
cd backend
../venv/bin/pip install -r requirements.txt
cp .env.example .env          # then fill in the values
createdb football_db
../venv/bin/alembic upgrade head
../venv/bin/uvicorn app.main:app --reload
```

`.env` needs a `DATABASE_URL`, an `API_FOOTBALL_KEY` (free tier is enough to try it out),
an `IMPORT_TOKEN` you generate yourself and `ALLOWED_ORIGINS`. The template explains each
one.

With the server running, populate the database — the imports must run in this order,
because standings and fixtures reference the competitions:

```bash
curl -X POST localhost:8000/import-leagues -H "X-Import-Token: $IMPORT_TOKEN"
curl -X POST "localhost:8000/import-standings?season=2025" -H "X-Import-Token: $IMPORT_TOKEN"
curl -X POST "localhost:8000/import-fixtures?season=2025" -H "X-Import-Token: $IMPORT_TOKEN"
```

**Frontend**

```bash
cd frontend
npm install
cp .env.example .env          # VITE_API_URL=http://localhost:8000
npm run dev
```

**Tests and checks**

```bash
# in backend/
../venv/bin/pytest            # API endpoints, both models, the season simulator
../venv/bin/ruff check .

# in frontend/
npm run lint && npx tsc -b
```

## Project status

Phases 1–4 are complete and deployed: tables and brackets, team search and match views,
the match predictor and the Monte Carlo season simulator, with two models to choose from.
Next up are a Dixon-Coles model, a tool comparing the models, and machine learning.

The plan lives in [`docs/roadmap.md`](docs/roadmap.md), a map of every file in
[`docs/file-map.md`](docs/file-map.md), and a condensed history of every working session
in [`docs/progress.md`](docs/progress.md).

This is a learning project built while picking up the stack, so the `docs/` folder
documents the reasoning behind each decision rather than only the outcome.
