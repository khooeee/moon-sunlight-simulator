"""Search for the best sites, as Fincannon (2008) did, instead of comparing single cells.

Paper: the best 40 m cell on the Shackleton rim has 57% light on the worst lunar day and needs 227, 87 or 61 hours
of storage (slow, medium, fast recharge). Among 600 m cells in the whole region, 67 had over 60% light, 1 over 70%.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from moonlight.geometry import to_latlon, to_map
from moonlight.horizon import horizon
from moonlight.illumination import sun_fraction
from moonlight.storage import storage_hours
from moonlight.sun import sun_angles, sun_positions
from moonlight.terrain import load_center, load_far, load_geotiff, load_mid

RATIOS = (4, 1, 0.25)


def evaluate(points, layers, suns):
    def one(p):
        f = sun_fraction(horizon(*p, 0.0, layers, n_az=720), *sun_angles(suns, *p))
        return [f.mean(), *(storage_hours(f, r) for r in RATIOS)]

    with ThreadPoolExecutor(8) as pool:
        return np.array(list(pool.map(one, points)))


def cells_near(grid, x, y, radius):
    rows, cols = np.indices(grid.z.shape)
    cx, cy = grid.left + (cols + 0.5) * grid.step, grid.top - (rows + 0.5) * grid.step
    near = np.hypot(cx - x, cy - y) <= radius
    return np.c_[cx[near], cy[near]]


def main():
    suns = sun_positions("1994-01-30", "1994-03-02")
    far = load_far()
    print("Best cells on the Shackleton rim: light | storage hours at ratio 4, 1, 0.25")
    print("  paper                         0.57 |  227   87   61")
    for name, tile, reach in (("Shackleton rim", "site04_5m.tif", 4_000),):
        near = load_geotiff(tile).coarsened(8)
        points = cells_near(near, *to_map(-89.75, 205.56), 1_500)
        got = evaluate(points, [(near, reach), (load_mid(), 100_000), (far, 450_000)], suns)
        for label, i in (("least storage, fast", np.argmin(got[:, 3])), ("most light", np.argmax(got[:, 0]))):
            lat, lon = to_latlon(*points[i])
            print(f"  ours, {label:<20}    {got[i, 0]:.2f} | " + " ".join(f"{v:4.0f}" for v in got[i, 1:]) + f"   at {lat:.2f}, {lon:.1f}E")
    coarse = load_center().coarsened(10)
    points = cells_near(coarse, 0, 0, 60_000)
    got = evaluate(points, [(coarse, 90_000), (far.coarsened(3), 450_000)], suns)
    light, fast = got[:, 0], got[:, 3]
    print(f"\n600 m cells within 2 degrees of the pole (n={len(points)}); the paper's region was wider, about 120,000 cells")
    print("  light over 50/60/70/80%:   ours", *[int((light > t).sum()) for t in (0.5, 0.6, 0.7, 0.8)], "| paper 635 67 1 0")
    print("  fast storage under 88/177 h: ours", *[int((fast < t).sum()) for t in (88, 177)], "| paper 3 30")


if __name__ == "__main__":
    main()
