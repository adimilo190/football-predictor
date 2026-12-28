# app/prediction/elo_model.py
# The Elo model: ratings give the 1/X/2 chances, similar past matches give the goals.

import numpy as np
from sqlalchemy.orm import Session

from app.constants import ELO_DRAW_FACTOR, ELO_HOME_ADVANTAGE, ELO_SIMILAR_MATCHES
from app.prediction import elo_math
from app.prediction.elo_ratings import get_elo_ratings
from app.prediction.model_interface import PredictionModel


class EloModel(PredictionModel):
    """Predicts a match from the rating difference between the two teams."""

    name: str = "elo"
    label: str = "Elo Model"
    description: str = (
        "Rates every team from its past results: beating a strong side earns more "
        "points than beating a weak one. Scores are drawn from similar past matches."
    )
    # European cups link the leagues, so ratings compare between them.
    supports_cross_league: bool = True
    uses_current_season: bool = True

    def __init__(self, db: Session, league_id: int, season: int):
        super().__init__(db, league_id, season)
        self.elo = get_elo_ratings(db, season)

        if not self.elo.matches_history:
            raise ValueError(f"No played matches up to season {season}.")

        # Columns: expected score, own goals, opponent's goals.
        history = np.array(self.elo.matches_history)
        difference = history[:, 1] - history[:, 2]

        self.home_wins = history[difference > 0]
        self.draws = history[difference == 0]
        self.away_wins = history[difference < 0]

        # Every outcome needs at least one match to draw a score from.
        for matches in (self.home_wins, self.draws, self.away_wins):
            if len(matches) == 0:
                raise ValueError(f"Not enough matches up to season {season}.")

    def probabilities(self, home_id: int, away_id: int) -> tuple[float, float, float]:
        home_e = elo_math.expected_home_score(
            self.elo.get_rating(home_id),
            self.elo.get_rating(away_id),
            ELO_HOME_ADVANTAGE,
        )
        return elo_math.outcome_probabilities(home_e, ELO_DRAW_FACTOR)

    def similar_scores(self, expected: float, outcome: int) -> np.ndarray:
        """Scores of the past matches closest in expected score.

        outcome: 0 = home win, 1 = draw, 2 = away win.
        """
        if outcome == 0:
            matches = self.home_wins
        elif outcome == 1:
            matches = self.draws
        else:
            matches = self.away_wins

        distance = np.abs(matches[:, 0] - expected)
        count = min(ELO_SIMILAR_MATCHES, len(matches))
        # Finds the closest ones without sorting the whole history.
        nearest = np.argpartition(distance, count - 1)[:count]
        return matches[nearest, 1:]

    def sample(
        self, home_id: int, away_id: int, rng: np.random.Generator
    ) -> tuple[int, int]:
        home_e = elo_math.expected_home_score(
            self.elo.get_rating(home_id),
            self.elo.get_rating(away_id),
            ELO_HOME_ADVANTAGE,
        )
        # First who wins, then by what score.
        result = rng.choice(3, p=self.probabilities(home_id, away_id))
        scores = self.similar_scores(home_e, result)
        row = rng.integers(len(scores))
        return (int(scores[row, 0]), int(scores[row, 1]))

    def sample_many(
        self,
        pairs: list[tuple[int, int]],
        rng: np.random.Generator,
        size: int,
    ) -> np.ndarray:
        results = np.empty((size, len(pairs), 2), dtype=np.int16)

        for match, (home_id, away_id) in enumerate(pairs):
            home_e = elo_math.expected_home_score(
                self.elo.get_rating(home_id),
                self.elo.get_rating(away_id),
                ELO_HOME_ADVANTAGE,
            )
            probabilities = self.probabilities(home_id, away_id)
            outcomes = rng.choice(3, size=size, p=probabilities)

            # Fill all seasons with the same outcome at once - much faster than
            # calling sample() for each of them.
            for outcome in range(3):
                mask = outcomes == outcome
                scores = self.similar_scores(home_e, outcome)
                rows = rng.integers(len(scores), size=mask.sum())
                results[mask, match] = scores[rows]

        return results
