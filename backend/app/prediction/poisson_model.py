# app/prediction/poisson_model.py
# Model #1 of the three planned: the baseline Poisson predictor, wrapped in the
# PredictionModel contract from model_interface.py. It owns no maths of its own - the
# formulas live in poisson_math.py and the per-team numbers come from
# poisson_team_strength.py. This file only connects the two and makes them behave
# the way every model in the project is expected to behave, so the simulator and the
# endpoints never have to know which model they are holding.
#
# Scope: one league, one season. A team's strength is measured against its own
# league's average, which is why supports_cross_league stays False - the number
# "1.2 attack" means nothing once the two teams come from different baselines.

import numpy as np
from sqlalchemy.orm import Session

from app.prediction import poisson_math
from app.prediction.model_interface import PredictionModel
from app.prediction.poisson_team_strength import LeagueStrength


class PoissonModel(PredictionModel):
    """Baseline predictor: both sides' goals as independent Poisson draws."""

    name: str = "poisson"
    label: str = "Poisson Model"
    description: str = (
        "Baseline model: each team's attack and defence strength relative to "
        "its league turns into expected goals, which the Poisson distribution "
        "turns into the probability of every scoreline."
    )
    supports_cross_league: bool = False

    # Where the probability matrix stops. P(a side scores more than 10) is
    # negligible, and the matrix has to be finite. Drawing a result has no such
    # ceiling - see sample().
    MAX_GOALS: int = 10

    def __init__(self, db: Session, league_id: int, season: int):
        super().__init__(db, league_id, season)
        self.strength = LeagueStrength(db, league_id, season)

    def expected_goals(self, home_id: int, away_id: int) -> tuple[float, float]:
        """Expected goals for both sides - the only input this model needs."""
        return self.strength.lambdas(home_id, away_id)

    def score_matrix(self, home_id: int, away_id: int) -> np.ndarray:
        """Probability of every scoreline up to MAX_GOALS, as a matrix."""
        lam_home, lam_away = self.expected_goals(home_id, away_id)
        return poisson_math.score_matrix(lam_home, lam_away, self.MAX_GOALS)

    def probabilities(self, home_id: int, away_id: int) -> tuple[float, float, float]:
        home_win, draw, away_win = poisson_math.match_outcome_probabilities(
            self.score_matrix(home_id, away_id)
        )
        # float() strips numpy's float64: the contract promises plain Python
        # numbers, so nobody downstream has to clean up after this model.
        return (float(home_win), float(draw), float(away_win))

    def top_scorelines(
        self, home_id: int, away_id: int, n: int = 5
    ) -> list[tuple[int, int, float]]:
        return poisson_math.top_scorelines(self.score_matrix(home_id, away_id), n)

    def sample(
        self, home_id: int, away_id: int, rng: np.random.Generator
    ) -> tuple[int, int]:
        lam_home, lam_away = self.expected_goals(home_id, away_id)
        # int() strips numpy's int64, for the same reason float() is used above.
        return (int(rng.poisson(lam_home)), int(rng.poisson(lam_away)))

    def sample_many(
        self,
        pairs: list[tuple[int, int]],
        rng: np.random.Generator,
        size: int,
    ) -> np.ndarray:
        # Collect every pair's lambdas first, so the drawing below can be a
        # single numpy call. That is what this override buys: the version in
        # model_interface.py draws goal by goal through sample(), and a Python loop over
        # hundreds of thousands of draws measured 8x slower on a full league.
        home_lambdas = []
        away_lambdas = []
        for home_id, away_id in pairs:
            lam_home, lam_away = self.expected_goals(home_id, away_id)
            home_lambdas.append(lam_home)
            away_lambdas.append(lam_away)

        # Handed a vector of lambdas and a shape whose last dimension matches
        # it, numpy draws every column from its own lambda. Two calls replace
        # hundreds of thousands of trips through the Python interpreter.
        shape = (size, len(pairs))
        home_goals = rng.poisson(np.array(home_lambdas), size=shape)
        away_goals = rng.poisson(np.array(away_lambdas), size=shape)

        # The layout model_interface.py promises: (simulations, matches, 2), and int16
        # because goals are small numbers and these arrays are large.
        return np.stack((home_goals, away_goals), axis=-1).astype(np.int16)
