"""Where the Sun is, in the Moon-fixed frame, from JPL's orbit files."""
import numpy as np
import spiceypy as spice

from .geometry import local_axes
from .terrain import DATA, R_MOON

R_SUN = 695_700.0  # km
KERNELS = ["naif0012.tls", "pck00011.tpc", "de440s.bsp", "moon_pa_de440_200625.bpc", "moon_de440_250416.tf"]


def sun_positions(start_utc: str, stop_utc: str, step_hours: float = 1.0) -> np.ndarray:
    """Apparent Sun position from the Moon's centre in km, one row per time step (stop excluded)."""
    if spice.ktotal("ALL") == 0:
        for k in KERNELS:
            spice.furnsh(str(DATA / k))
    times = np.arange(spice.str2et(start_utc), spice.str2et(stop_utc), step_hours * 3600)
    positions, _ = spice.spkpos("SUN", times, "MOON_ME", "LT+S", "MOON")
    return np.asarray(positions)


def sun_angles(positions: np.ndarray, x: float, y: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Sun azimuth, elevation and angular radius in radians, seen from a map point."""
    up, north, east = local_axes(x, y)
    rel = positions - up * R_MOON / 1000
    dist = np.linalg.norm(rel, axis=1)
    return np.arctan2(rel @ east, rel @ north) % (2 * np.pi), np.arcsin(rel @ up / dist), np.arcsin(R_SUN / dist)
