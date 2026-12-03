"""Bounded monster difficulty progression for survival runs."""


MAX_DIFFICULTY_DAYS = 10


def difficulty_scale(days_survived):
    """Return a gradual 0-to-1 difficulty scale for the current run."""
    if type(days_survived) is not int or days_survived < 0:
        raise ValueError("Survival days must be a non-negative integer.")
    return min(days_survived, MAX_DIFFICULTY_DAYS) / MAX_DIFFICULTY_DAYS
