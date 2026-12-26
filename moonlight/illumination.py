"""How much of the Sun's disk clears the horizon."""
import numpy as np
from numba import njit


@njit(cache=True, nogil=True)
def sun_fraction(horizon: np.ndarray, az: np.ndarray, el: np.ndarray, radius: np.ndarray, strips: int = 11) -> np.ndarray:
    """Visible fraction of the disk (0 to 1) at each time step.

    The disk is cut into vertical strips, so a sloping or jagged horizon hides the right part of it.
    """
    n_az = len(horizon)
    out = np.empty(len(az))
    for i in range(len(az)):
        seen = total = 0.0
        for s in range(strips):
            t = (2 * s + 1) / strips - 1
            half = radius[i] * np.sqrt(1 - t * t)
            a = (az[i] + t * radius[i]) / (2 * np.pi) * n_az % n_az
            a0 = int(a) % n_az
            f = a - int(a)
            h = (1 - f) * horizon[a0] + f * horizon[(a0 + 1) % n_az]
            seen += min(max(el[i] + half - h, 0.0), 2 * half)
            total += 2 * half
        out[i] = seen / total
    return out
