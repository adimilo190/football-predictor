# app/constants.py
# Fixed identifiers of the competitions this project tracks (Phase 1).
# The keys are API-Football league ids; the values are human-readable labels
# kept only so the code documents itself — the logic uses the keys.

# The season Phase 1 is built on, stored as its starting year (2024 = 2024/25).
# The API-Football free plan only serves seasons 2022-2024 (verified in
# Session 1), so this is the newest season available to us.
DEFAULT_SEASON: int = 2024

# Top divisions of the 6 tracked countries. These have a classic league table,
# so they are the source for the standings import (Session 4).
DOMESTIC_LEAGUE_IDS: dict[int, str] = {
    39: "Premier League (England)",
    140: "La Liga (Spain)",
    135: "Serie A (Italy)",
    78: "Bundesliga (Germany)",
    61: "Ligue 1 (France)",
    94: "Primeira Liga (Portugal)",
}

# Domestic cups of those countries — knockout format, no league table
# (bracket data comes in Session 6 via the fixtures endpoint).
DOMESTIC_CUP_IDS: dict[int, str] = {
    45: "FA Cup (England)",
    143: "Copa del Rey (Spain)",
    137: "Coppa Italia (Italy)",
    81: "DFB Pokal (Germany)",
    66: "Coupe de France (France)",
    96: "Taca de Portugal (Portugal)",
}

# European competitions.
EUROPEAN_COMPETITION_IDS: dict[int, str] = {
    2: "UEFA Champions League",
    3: "UEFA Europa League",
    848: "UEFA Conference League",
}

# Everything the project tracks, in one place. The ** operator unpacks each
# dict into this new one (a merge), so this stays in sync with the groups above
# automatically — add a competition to its group and it shows up here too.
TARGET_LEAGUE_IDS: dict[int, str] = {
    **DOMESTIC_LEAGUE_IDS,
    **DOMESTIC_CUP_IDS,
    **EUROPEAN_COMPETITION_IDS,
}

# Knockout rounds of a cup competition. Used to filter the bracket endpoint, so
# we only return rounds that are actually part of the knockout stage. It is a set
# (unordered): the bracket's column order comes from the date sort, not from here.
KNOCKOUT_ROUNDS: set[str] = {
    "Round of 64",
    "Round of 32",
    "Round of 16",
    "Quarter-finals",
    "Semi-finals",
    "Final",
}

# Fixture statuses that count as "played with a final result": full time,
# after extra time (AET), penalties (PEN). The team results endpoint filters on
# these to keep out scheduled, postponed, cancelled or in-progress matches.
FINISHED_STATUSES: set[str] = {"FT", "AET", "PEN"}

# Home advantage multiplier for the Poisson predictor (Phase 3). Teams score more
# at home, but standings don't split home/away goals, so we apply a flat boost to
# the home team's expected goals. ~1.3 is a common empirical value. This is a
# beta simplification; the "improved" model will derive it from fixtures later.
POISSON_HOME_ADVANTAGE: float = 1.3

# Elo ratings: one number per team, corrected after every match.
# Starting rating by league. League matches barely change a league's average, so the
# gap between leagues has to be there from the start. Fitted to European cup matches
# from seasons 2022-2024, checked on 2025-2026. Only the differences matter: adding
# 500 to every value would predict the same.
ELO_LEAGUE_START_RATINGS: dict[int, int] = {
    39: 1080,  # Premier League
    140: 1030,  # La Liga
    135: 1030,  # Serie A
    78: 1030,  # Bundesliga
    61: 1000,  # Ligue 1
    94: 930,  # Primeira Liga
}
# Teams from outside these leagues, e.g. Ajax.
ELO_OTHER_START_RATING: int = 920

# K decides how far one match can move a rating. A team's first ELO_NEW_TEAM_MATCHES
# matches use the bigger K, because its starting rating is only a guess and should be
# corrected quickly (chess federations treat new players the same way). K = 20
# predicted our league matches from seasons 2023-2026 well; 15-30 was nearly as good.
ELO_K_NEW_TEAM: int = 40
ELO_K: int = 20
ELO_NEW_TEAM_MATCHES: int = 30

# Rating points added to the home side before a match is predicted - an addition, not
# a multiplier like POISSON_HOME_ADVANTAGE. Measured on our league matches from seasons
# 2022-2025: home teams took 0.563 of the result on average (win 1, draw 0.5).
ELO_HOME_ADVANTAGE: int = 45

# How common draws are. Our own simple formula, fitted to seasons 2023-2024.
ELO_DRAW_FACTOR: float = 1.2

# Competitions that count for Elo only from the quarter-finals: earlier rounds are
# full of small clubs. 848 = Conference League.
ELO_LATE_ROUNDS_ONLY_IDS: set[int] = {*DOMESTIC_CUP_IDS, 848}
ELO_LATE_ROUNDS: tuple[str, ...] = ("Quarter-finals", "Semi-finals", "Final")

# Champions League and Europa League rounds that count for Elo, as beginnings of the
# round name. Qualifying rounds are left out.
ELO_EUROPEAN_ROUND_PREFIXES: tuple[str, ...] = (
    "Group",
    "League Stage",
    "Knockout Round Play-offs",
    "Round of",
    "Quarter-finals",
    "Semi-finals",
    "Final",
)

# How many similar past matches the Elo model draws a score from.
ELO_SIMILAR_MATCHES: int = 1000

# How many seasons of computed ratings are kept in memory.
ELO_MAX_SAVED_SEASONS: int = 10

# The lowest rating of each rank, best rank first. Steps of 40 points put most teams
# of our leagues in the middle ranks and few at the top (checked in December 2026).
# Anything below the last value is Bronze 1.
ELO_RANKS: list[tuple[int, str]] = [
    (1300, "Elite"),
    (1260, "Platinum 3"),
    (1220, "Platinum 2"),
    (1180, "Platinum 1"),
    (1140, "Gold 3"),
    (1100, "Gold 2"),
    (1060, "Gold 1"),
    (1020, "Silver 3"),
    (980, "Silver 2"),
    (940, "Silver 1"),
    (900, "Bronze 3"),
    (860, "Bronze 2"),
]
