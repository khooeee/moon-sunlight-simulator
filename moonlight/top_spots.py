"""Pick the best starting spots, and keep only the ones that don't depend on which dates were tried."""
import numpy as np

MONTHS = 12  # neighbouring dates share their light, so dates are reshuffled in blocks of about a lunar month
TRIES, KEEP = 300, 0.8  # a spot must be back in the best few in 8 of 10 reshuffles
NEAR_KM = 2.0


def places(size: int, step_km: float) -> np.ndarray:
    return np.c_[np.arange(size * size) % size, np.arange(size * size) // size] * step_km


def top_spots(score: np.ndarray, size: int, step_km: float, count: int = 5, apart_km: float = 3.0) -> list[int]:
    """The best cells, skipping any too close to a better one."""
    where, left, picks = places(size, step_km), score.astype(float).copy(), []
    while len(picks) < count and left.max() > 0:
        best = int(np.argmax(left))
        picks.append(best)
        left[np.hypot(*(where - where[best]).T) < apart_km] = 0
    return picks


def steady_spots(ground: np.ndarray, size: int, step_km: float) -> list[int]:
    """The best cells for a departures x cells score, without those that drop out when the year's months are redrawn at random."""
    where, rng = places(size, step_km), np.random.default_rng(0)
    months = np.array([block.sum(axis=0) for block in np.array_split(ground, MONTHS)])
    picks = top_spots(ground.mean(axis=0), size, step_km)
    back = np.zeros(len(picks))
    for _ in range(TRIES):
        again = where[top_spots(rng.multinomial(MONTHS, [1 / MONTHS] * MONTHS) @ months, size, step_km)]
        back += [bool((np.hypot(*(again - where[p]).T) <= NEAR_KM).any()) for p in picks]
    return [p for p, times in zip(picks, back) if times >= KEEP * TRIES]
