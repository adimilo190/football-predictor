# Frontend

The React application of [Football Predictor](../README.md): TypeScript, Vite, Tailwind CSS,
React Router and TanStack Query.

```bash
npm install
cp .env.example .env    # VITE_API_URL, the backend address
npm run dev             # http://localhost:5173
npm run lint && npx tsc -b
```

## Where to find things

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

Start from what you see on screen: the URL names the folder in `pages/`, and the file ending
in `Page.tsx` is where that screen begins.

The files in `backend-requests/` match the backend one to one:

| `frontend/src/backend-requests/` | `backend/app/` |
|---|---|
| `competitions.ts` | `frontend_endpoints/competitions.py` |
| `teams.ts` | `frontend_endpoints/teams.py` |
| `predictions.ts` | `frontend_endpoints/predictions.py` |
| `responseTypes.ts` | `response_schemas.py` |
