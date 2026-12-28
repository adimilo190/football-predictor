# Football Predictor — working agreement

Conventions for this repository: how the code is written, how the project is documented,
and how work is split between the repo owner and an AI assistant (Claude Code). Read this
before contributing or before running an assistant against the project.

Project documents: [`docs/project-goals.md`](docs/project-goals.md) (what is being built),
[`docs/tech-stack.md`](docs/tech-stack.md) (the stack), [`docs/roadmap.md`](docs/roadmap.md)
(the plan), [`docs/file-map.md`](docs/file-map.md) (a map of every file).

## Language

- **Code and documentation are English** — comments, docstrings, variable and function
  names, commit messages, README, the docs in `docs/`. Comments explain the
  **why**, not the what; the code already says what it does.
- **Working conversations are held in Polish**, and the session logs in
  `docs/sessions/` are written in Polish (see that folder's `README.md`).

## How work is done

- **Implementation is written by the repo owner.** An assistant explains the approach,
  points at the file and the place, and reviews the result — it does not type the code
  unless explicitly asked to.
- **The frontend is the exception (from Session 21).** The assistant writes `frontend/`
  on its own, without a step-by-step walkthrough; the owner reviews how it looks and
  behaves and gives feedback on that. The learning focus is Python, the backend and the
  prediction models, so the rule above applies to `backend/`.
- **One planned item at a time.** Finish it, state exactly what changed and why, then
  confirm before moving on. No batching a whole session's TODO into one stretch.
- **Git is operated by the owner.** An assistant may stage nothing and push nothing:
  it prepares changes, shows `git status`/diffs and suggests a commit message, but
  `commit`, `push`, `reset` and anything rewriting history are run by hand.
- **New tool or concept → explain it first.** What it is, what problem it solves and how
  it works, before it lands in the project.
- **No homework.** Everything the owner needs to know is explained during the session, at
  the moment it is needed. Never assign reading between sessions or assume it was done.

## End-of-session ritual (mandatory)

1. Write `docs/sessions/session-NN.md`: what was done, which decisions were taken
   and why, what was learned, and a precise TODO for the next session.
2. Update the statuses in `docs/roadmap.md`, add a section to `docs/progress.md`, and
   refresh `docs/file-map.md` (new files/folders + the "State as of: Session NN" heading).
3. Commit (descriptive message, English) and push.

## Environment

- The code lives in WSL: `/home/micmilo190/football-predictor` (from Windows:
  `\\wsl.localhost\ubuntu\home\micmilo190\football-predictor`).
- **Run git and Python inside WSL**, e.g.
  `wsl.exe -d ubuntu -e sh -c "cd /home/micmilo190/football-predictor && git status"` —
  git from Windows over a UNC path throws "dubious ownership" and is slow.
- Python 3.10 in `venv/`, in the repo root. Backend commands run **from `backend/`**:
  `../venv/bin/uvicorn app.main:app --reload`, `../venv/bin/alembic upgrade head`,
  `../venv/bin/pytest`. After installing a package:
  `../venv/bin/pip freeze > requirements.txt`.
- Node through `nvm` (v20); a shell must load it explicitly
  (`export NVM_DIR=$HOME/.nvm; . $NVM_DIR/nvm.sh`) or it picks up an ancient system Node.
- PostgreSQL runs in WSL (`localhost:5432`, database `football_db`).
- Secrets live in `backend/.env` and are never committed. Template:
  `backend/.env.example` — update it whenever a variable is added.

## Code conventions

- **File names say what is inside.** A folder is named after the thing it holds, a file
  after its content (`poisson_team_strength.py`, `CupBracket.tsx`), never after a role only its
  author understands (`base.py`, `utils.py`).
- **Backend**: FastAPI + SQLAlchemy + PostgreSQL. Endpoints are split by the direction of
  the data: `backend/app/football_api_import/` (API-Football → our database) and
  `backend/app/frontend_endpoints/` (our database → the frontend). Tables live in
  `backend/app/database/tables.py`, the prediction models in `backend/app/prediction/`
  (pure logic, no framework or database dependencies in `poisson_math.py`).
- **Frontend**: React + TypeScript + Vite + Tailwind in `frontend/`. One folder
  per screen in `src/pages/`, holding everything only that screen uses; a file moves to
  `src/shared/` when a second screen needs it. Data fetching goes through
  `src/backend-requests/` (one file per backend endpoint file) and TanStack Query —
  components never call `fetch` directly.
- **Formatting and linting must pass clean**: `../venv/bin/ruff format .` +
  `../venv/bin/ruff check .` in `backend/`; `npm run lint` + `npx tsc -b` on the frontend.
- **Tests**: pytest in `backend/tests/`. They use an isolated
  in-memory database and never touch the real one or the external API.
- **Database schema changes go through Alembic migrations** — never `create_all`, never
  a manual `DROP`/`CREATE`. Generate, read the generated file, then `alembic upgrade head`.
- Prefer explicit loops over dense comprehensions where it helps readability.
- **Plain classes with `__init__`, consistently across `backend/app/prediction/`** — no
  `@dataclass`, no `NamedTuple`, no `TypedDict`. A larger project is easier to follow
  when every file reaches for the same tool, and the boilerplate a dataclass saves is a
  few lines per class. Where a dataclass would have given a guarantee for free
  (`frozen=True` against accidental mutation), a test carries it instead - see
  `test_starting_table_is_not_modified` in `backend/tests/test_season_simulation.py`.

## Deployment

Frontend on Vercel, backend on Render, PostgreSQL on Neon — see the README for the
architecture. Things that are easy to forget:

- Both hosts build from a subfolder, set in their panels as **Root Directory**: `backend`
  on Render, `frontend` on Vercel. Renaming either folder breaks the deploy until the
  panel is updated.
- Configuration that differs between environments (`DATABASE_URL`, `ALLOWED_ORIGINS`,
  `VITE_API_URL`) is set in the hosting panels, not in code.
- A new frontend domain must be added to `ALLOWED_ORIGINS` on the backend, or the browser
  blocks every request.
- `VITE_*` variables are baked into the bundle at build time: they are public, and
  changing one requires a rebuild.
- The `POST /import-*` endpoints require the `X-Import-Token` header
  (`backend/app/football_api_import/import_token.py`).
