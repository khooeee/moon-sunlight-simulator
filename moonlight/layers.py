"""Pick the best terrain we have around a spot: fine nearby, coarser far away."""
from .terrain import Grid, load_center, load_far, load_geotiff, load_mid

TILES = ["site04_5m.tif", "site01_5m.tif"]  # Shackleton rim, connecting ridge
NEAR = 5_000


def layers_for(x: float, y: float) -> list[tuple[Grid, float]]:
    wide = [(load_mid(), 100_000), (load_far(), 450_000)]
    for grid in [*map(load_geotiff, TILES), load_center()]:
        if grid.room(x, y) >= NEAR:
            return [(grid, NEAR), *wide]
    raise ValueError("No terrain here: pick a spot south of about 85.2 S")
