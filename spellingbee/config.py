"""Tunable settings: grade levels and their difficulty bands, plus run-time defaults."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Level:
    name: str
    zipf_min: float  # wordfreq zipf score: ~7 = "the", ~3 = uncommon, ~1.5 = very rare
    zipf_max: float
    len_min: int
    len_max: int


# Easiest to hardest. A word belongs to the first level whose band it fits.
# Lower zipf (rarer) and longer words are harder. Tweak these to rebalance difficulty.
LEVELS: list[Level] = [
    Level("PreK", 5.0, 6.3, 3, 4),
    Level("Kindergarten", 4.5, 5.5, 4, 5),
    Level("Elementary", 4.0, 5.0, 5, 7),
    Level("Middle School", 3.3, 4.3, 6, 9),
    Level("High School", 2.7, 3.6, 7, 11),
    Level("Graduate", 1.5, 3.0, 9, 20),
]

NUM_WORD_SETS = 3

DEFAULT_WORDS_PER_LEVEL = 33
DEFAULT_TEAMS = 6
DEFAULT_HOMOPHONES = 24
DEFAULT_CHARADES = 15
TRACKER_ROUNDS = 40

# Shot escalation from the rules: shots 1-5 one person, 6-8 whole team, 9-10 something gross.
SHOT_TIERS = [(5, "1 person"), (8, "Whole team"), (10, "Gross shot")]
