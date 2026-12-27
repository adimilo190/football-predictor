# app/main.py
# Application entry point: create the FastAPI app and wire the routers together.
# The actual endpoints live in two folders, one per direction of the data:
#   app/football_api_import/ - API-Football -> our database
#   app/frontend_endpoints/  - our database -> the frontend
# This file stays a thin table of contents so it never turns back into a 500-line
# grab bag.

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.football_api_import import import_endpoints
from app.frontend_endpoints import competitions, predictions, teams

# NOTE: tables are no longer created here. The database schema is managed
# exclusively by Alembic migrations — run: alembic upgrade head
app = FastAPI(title="Football Predictor API")
# CORS: a browser only lets a page read our responses if the page's origin is on
# this list. The origins come from settings (env variable), so the same code runs
# with localhost in development and with the deployed frontend domain in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# API-Football -> our database (protected by the import token).
app.include_router(import_endpoints.router)

# Our database -> the frontend (public, read-only).
app.include_router(competitions.router)
app.include_router(teams.router)
app.include_router(predictions.router)


# Health check: a simple ping confirming the server and DB are reachable.
@app.get("/")
def read_root():
    return {"message": "Football Predictor API is running"}
