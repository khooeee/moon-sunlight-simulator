"""How much stored energy a site needs to get through its dark spells."""
import numpy as np

FULL = 0.999


def storage_hours(fraction: np.ndarray, recharge_ratio: float, step_hours: float = 1.0) -> float:
    """Battery size, in hours of normal use, by the rule in Fincannon (2007).

    Full Sun banks 1/recharge_ratio hours per hour, up to a full battery.
    Any partial Sun is topped up from the battery. The battery starts full.
    """
    level = worst = 0.0
    for f in fraction:
        level += step_hours * (1 / recharge_ratio if f >= FULL else f - 1)
        level = min(level, 0.0)
        worst = min(worst, level)
    return -worst


def longest_dark(fraction: np.ndarray, step_hours: float = 1.0) -> tuple[int, float]:
    """First step and length in hours of the longest unbroken stretch with no Sun at all."""
    begin = longest = run = 0
    for i, dark in enumerate(fraction <= 0):
        run = run + 1 if dark else 0
        if run > longest:
            longest, begin = run, i - run + 1
    return begin, longest * step_hours
