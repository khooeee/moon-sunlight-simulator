"""How high the surrounding terrain stands, in every direction, seen from one spot."""
import numpy as np
from numba import njit

from .geometry import local_axes
from .terrain import R_MOON, Grid


@njit(cache=True, fastmath=True, nogil=True)
def _march(z, left, top, step, up, north, east, r_site, start, stop, r_peak, tan_max):
    """Raise tan_max[a] to the steepest terrain found between start and stop metres away."""
    rows, cols = z.shape
    n_az = len(tan_max)
    n_steps = int((stop - start) / step)
    for a in range(n_az):
        az = 2 * np.pi * a / n_az
        ca, sa = np.cos(az), np.sin(az)
        dx = ca * north[0] + sa * east[0]
        dy = ca * north[1] + sa * east[1]
        dz = ca * north[2] + sa * east[2]
        best = tan_max[a]
        for i in range(n_steps + 1):
            theta = (start + i * step) / R_MOON
            ct, st = np.cos(theta), np.sin(theta)
            # Even the grid's highest peak would sit below the skyline from here on, so stop looking.
            if r_peak >= r_site and r_peak * ct - r_site <= best * r_peak * st:
                break
            px, py, pz = ct * up[0] + st * dx, ct * up[1] + st * dy, ct * up[2] + st * dz
            k = 2 * R_MOON / (1 - pz)
            c = (k * py - left) / step - 0.5
            r = (top - k * px) / step - 0.5
            if not (0 <= c < cols - 1 and 0 <= r < rows - 1):
                break
            c0, r0 = int(c), int(r)
            fc, fr = c - c0, r - r0
            h = (1 - fr) * ((1 - fc) * z[r0, c0] + fc * z[r0, c0 + 1]) + fr * (
                (1 - fc) * z[r0 + 1, c0] + fc * z[r0 + 1, c0 + 1]
            )
            rt = R_MOON + h
            t = (rt * ct - r_site) / (rt * st)
            if t > best:
                best = t
        tan_max[a] = best


def horizon(x: float, y: float, height: float, layers: list[tuple[Grid, float]], n_az: int = 1440, start: float | None = None) -> np.ndarray:
    """Horizon elevation in radians for n_az directions, clockwise from north.

    `layers` runs from fine to coarse: each grid is used out to its distance in metres.
    `height` is metres above the finest grid's surface.
    """
    up, north, east = local_axes(x, y)
    finest = layers[0][0]
    r_site = R_MOON + finest.height(x, y) + height
    tan_max = np.full(n_az, -np.inf)
    near = finest.step if start is None else start
    for i, (grid, reach) in enumerate(layers):
        if i < len(layers) - 1 and grid.room(x, y) < reach:
            raise ValueError(f"terrain layer {i} ends {grid.room(x, y):.0f} m from the site, short of {reach} m")
        _march(grid.z, grid.left, grid.top, grid.step, up, north, east, r_site, near, reach, R_MOON + grid.peak, tan_max)
        near = reach
    return np.arctan(tan_max)
