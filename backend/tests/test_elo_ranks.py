# Unit tests for turning an Elo rating into a rank.
from app.constants import ELO_RANKS
from app.prediction.elo_ranks import elo_rank


def test_rank_starts_exactly_at_its_lowest_rating():
    """One point less gives the rank below."""
    assert elo_rank(1300, 100) == "Elite"
    assert elo_rank(1299, 100) == "Platinum 3"
    assert elo_rank(1140, 100) == "Gold 3"
    assert elo_rank(1139, 100) == "Gold 2"
    assert elo_rank(860, 100) == "Bronze 2"
    assert elo_rank(859, 100) == "Bronze 1"


def test_very_low_rating_is_bronze_1():
    """There is no rating too low for a rank."""
    assert elo_rank(700, 100) == "Bronze 1"


def test_rating_is_rounded_like_on_the_page():
    """1299.6 is shown as 1300, so it has to be Elite."""
    assert elo_rank(1299.6, 100) == "Elite"
    assert elo_rank(1299.4, 100) == "Platinum 3"


def test_team_with_few_matches_is_unranked():
    """The rank appears with the 30th match."""
    assert elo_rank(1300, 0) == "Unranked"
    assert elo_rank(1300, 29) == "Unranked"
    assert elo_rank(1300, 30) == "Elite"


def test_ranks_go_from_best_to_worst():
    """elo_rank takes the first match, so the order of the list matters."""
    lowest_ratings = []
    for lowest_rating, rank in ELO_RANKS:
        lowest_ratings.append(lowest_rating)

    assert lowest_ratings == sorted(lowest_ratings, reverse=True)
