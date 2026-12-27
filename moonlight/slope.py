"""How steep each map cell is."""
import numpy as np

from .terrain import Grid


def cell_slopes(grid: Grid, size: int, step: float) -> np.ndarray:
    """Average slope in degrees of the terrain inside each cell of a square map centred on the pole, top row first."""
    down, right = np.gradient(grid.z.astype(np.float64), grid.step)
    slope = np.degrees(np.arctan(np.hypot(down, right)))
    rows, cols = grid.z.shape
    col = np.floor((grid.left + (np.arange(cols) + 0.5) * grid.step) / step + size / 2).astype(int)
    row = np.floor(size / 2 - (grid.top - (np.arange(rows) + 0.5) * grid.step) / step).astype(int)
    r, c = np.nonzero((row >= 0) & (row < size))[0], np.nonzero((col >= 0) & (col < size))[0]
    cell = (row[r][:, None] * size + col[c][None, :]).ravel()
    return np.bincount(cell, slope[np.ix_(r, c)].ravel(), size * size) / np.bincount(cell, minlength=size * size)
