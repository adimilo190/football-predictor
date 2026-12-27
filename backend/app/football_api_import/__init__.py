# app/football_api_import/__init__.py
# Everything that brings data IN: API-Football -> our database. Nobody pushes data
# to us - calling one of our POST /import-* endpoints makes the backend ask
# API-Football and store the answer:
#   import_endpoints.py (the trigger) -> fetch_from_api.py -> save_to_database.py
# What goes OUT, from our database to the frontend, lives in frontend_endpoints/.
