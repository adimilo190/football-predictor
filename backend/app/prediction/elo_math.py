# app/prediction/elo_math.py
# Pure Elo maths: numbers in, numbers out, no database.


def expected_home_score(
    home_rating: float, away_rating: float, home_advantage: float
) -> float:
    """Share of the result the home team should take, from 0 to 1."""
    rating_difference = home_rating + home_advantage - away_rating
    E = 1 / (1 + 10 ** (-rating_difference / 400))
    return E


def actual_home_score(home_goals: int, away_goals: int) -> float:
    """The real result as a number: win 1, draw 0.5, loss 0."""
    if home_goals > away_goals:
        return 1.0
    if home_goals == away_goals:
        return 0.5
    return 0.0


def k_factor(
    matches_played: int, new_team_matches: int, k_new_team: int, k: int
) -> int:
    """Bigger K for a new team, so its rating settles faster.

    matches_played does not include the current match.
    """
    if matches_played >= new_team_matches:
        return k
    else:
        return k_new_team


def rating_change(expected: float, actual: float, k: int) -> float:
    """Points one team gains or loses after a match."""
    return k * (actual - expected)


def outcome_probabilities(
    expected: float, draw_factor: float
) -> tuple[float, float, float]:
    """Chances of (home win, draw, away win)."""
    # Draws are most likely between equal teams.
    draw = draw_factor * expected * (1 - expected)
    win = expected - draw / 2
    lose = 1 - expected - draw / 2
    return (win, draw, lose)
