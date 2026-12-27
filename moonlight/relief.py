"""A shaded picture of the terrain, as PNG bytes."""
import warnings

import numpy as np
from rasterio.errors import NotGeoreferencedWarning
from rasterio.io import MemoryFile

from .terrain import Grid


def relief_png(grid: Grid, half_width: float) -> bytes:
    """The square reaching `half_width` metres each way from the pole, lit from the top left."""
    first = round((-half_width - grid.left) / grid.step)
    count = round(2 * half_width / grid.step)
    z = grid.z[first : first + count, first : first + count]
    down, right = np.gradient(z, grid.step)
    light = (0.55 + 0.6 * (right + down) / np.sqrt(2)) / np.sqrt(1 + right**2 + down**2)
    image = (np.clip(light, 0, 1) * 255).astype(np.uint8)
    with MemoryFile() as mem, warnings.catch_warnings():
        warnings.simplefilter("ignore", NotGeoreferencedWarning)  # a plain picture has no map position
        with mem.open(driver="PNG", height=count, width=count, count=1, dtype="uint8") as out:
            out.write(image, 1)
        return mem.read()
