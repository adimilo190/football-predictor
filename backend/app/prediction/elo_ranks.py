# app/prediction/elo_ranks.py
# Turns an Elo rating into a rank name such as "Gold 3".

from app.constants import ELO_NEW_TEAM_MATCHES, ELO_RANKS


def elo_rank(rating: float, matches_played: int) -> str:
    """The rank for a rating; "Unranked" when it comes from too few matches."""
    if matches_played < ELO_NEW_TEAM_MATCHES:
        return "Unranked"

    # The page shows whole numbers, so 1299.6 has to count as 1300.
    rounded_rating = round(rating)

    # From the best rank down: the first one the rating reaches is the right one.
    for lowest_rating, rank in ELO_RANKS:
        if rounded_rating >= lowest_rating:
            return rank

    return "Bronze 1"
