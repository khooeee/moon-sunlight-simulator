"""Work out the horizon and yearly sunlight for a square of spots around the south pole."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

from .horizon import horizon
from .illumination import sun_fraction
from .sun import sun_angles
from .terrain import load_center, load_far, load_mid


@dataclass(frozen=True)
class Region:
    """`size` x `size` cells of `step` metres, centred on the pole. Row 0 is the top of the map."""

    size: int
    step: float
    horizons: np.ndarray  # cell, direction: radians
    yearly: np.ndarray  # cell: average share of the Sun showing


def cell_centres(size: int, step: float) -> np.ndarray:
    along = (np.arange(size) + 0.5 - size / 2) * step
    return np.array([(x, -y) for y in along for x in along])


def compute_region(suns: np.ndarray, height: float, size: int = 200, step: float = 250.0, n_az: int = 720) -> Region:
    far = load_far()
    # Coarser steps far away move the horizon by at most 0.04 degrees and run over three times faster.
    layers = [(load_center(), 5_000), (load_mid(), 30_000), (far, 100_000), (far.coarsened(2), 450_000)]

    def one(p):
        h = horizon(*p, height, layers, n_az=n_az)
        return h.astype(np.float32), sun_fraction(h, *sun_angles(suns, *p)).mean()

    with ThreadPoolExecutor(8) as pool:
        horizons, yearly = zip(*pool.map(one, cell_centres(size, step)))
    return Region(size, step, np.array(horizons), np.array(yearly))
