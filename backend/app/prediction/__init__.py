# app/prediction/__init__.py
# Marks app/prediction/ as a package. It holds the prediction models and the season
# simulator, and nothing else: poisson_math.py is pure maths (numbers in, numbers
# out) and poisson_team_strength.py turns stored standings into the expected goals that
# maths needs. No file here knows anything about FastAPI or HTTP - the endpoints in
# frontend_endpoints/predictions.py wire them together. That separation keeps the
# models testable on their own.
