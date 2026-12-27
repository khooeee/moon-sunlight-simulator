"""Terrain height grids in south polar stereographic coordinates (metres, true at the pole)."""
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np
import rasterio

R_MOON = 1_737_400.0
DATA = Path(__file__).resolve().parent.parent / "data"


@dataclass(frozen=True)
class Grid:
    """Heights in metres above R_MOON. Row 0 is the top (largest y); (left, top) is the outer corner."""

    z: np.ndarray
    left: float
    top: float
    step: float

    @cached_property
    def peak(self) -> float:
        """Highest point on the grid."""
        return float(np.nanmax(self.z))

    def coarsened(self, factor: int) -> "Grid":
        """Block-average, as an older, blurrier terrain map would show it."""
        rows, cols = (n // factor * factor for n in self.z.shape)
        blocks = self.z[:rows, :cols].reshape(rows // factor, factor, cols // factor, factor)
        return Grid(blocks.mean(axis=(1, 3), dtype=np.float64).astype(np.float32), self.left, self.top, self.step * factor)

    def height(self, x: float, y: float) -> float:
        """Bilinear height at a map point."""
        c, r = (x - self.left) / self.step - 0.5, (self.top - y) / self.step - 0.5
        c0, r0 = int(np.floor(c)), int(np.floor(r))
        if not (0 <= r0 < self.z.shape[0] - 1 and 0 <= c0 < self.z.shape[1] - 1):
            raise ValueError(f"({x}, {y}) is outside this terrain grid")
        fc, fr = c - c0, r - r0
        z = self.z[r0 : r0 + 2, c0 : c0 + 2]
        return float((1 - fr) * ((1 - fc) * z[0, 0] + fc * z[0, 1]) + fr * ((1 - fc) * z[1, 0] + fc * z[1, 1]))

    def room(self, x: float, y: float) -> float:
        """Distance from a map point to the nearest edge of the grid."""
        rows, cols = self.z.shape
        return min(x - self.left, self.left + cols * self.step - x, self.top - y, y - self.top + rows * self.step)

    def highest_near(self, x: float, y: float, radius: float) -> tuple[float, float]:
        """Centre of the highest cell within `radius` of a map point."""
        rows, cols = np.indices(self.z.shape, sparse=True)
        cx, cy = self.left + (cols + 0.5) * self.step, self.top - (rows + 0.5) * self.step
        near = np.where((cx - x) ** 2 + (cy - y) ** 2 <= radius**2, self.z, -np.inf)
        r, c = np.unravel_index(np.argmax(near), near.shape)
        return float(cx[0, c]), float(cy[r, 0])


def load_geotiff(name: str) -> Grid:
    with rasterio.open(DATA / name) as src:
        t = src.transform
        return Grid(src.read(1).astype(np.float32), t.c, t.f, t.a)


def load_lola(name: str, size: int, step: float) -> Grid:
    """NASA's wide-area LOLA grids: square float32 images in km, centred on the pole."""
    z = np.fromfile(DATA / name, "<f4").reshape(size, size) * 1000
    return Grid(z, -size * step / 2, size * step / 2, step)


def load_mid() -> Grid:
    return load_lola("ldem_80s_80m.img", 7600, 80.0)


def load_center() -> Grid:
    """The middle 312 km of NASA's 60 m grid, the one behind its published sunlight map."""
    return load_lola("ldem_60m_center.img", 5200, 60.0)


def load_far() -> Grid:
    return load_lola("ldem_75s_240m.img", 3812, 240.0)
