"""Compare with NASA's own 18.6-year sunlight map (Mazarico et al. 2011, updated 2016) at ground level.

NASA's label says the map counts any sliver of Sun, so "share of time any Sun shows" is the like-for-like row.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from moonlight.horizon import horizon
from moonlight.illumination import sun_fraction
from moonlight.sun import sun_angles, sun_positions
from moonlight.terrain import load_center, load_far, load_geotiff, load_mid

SCALE = 0.00004
N_RANDOM, N_BRIGHT = 1000, 500


def main():
    nasa, mid, far = load_geotiff("nasa_avgvisib_85s_60m.tif"), load_mid(), load_far()
    fine = load_center()
    suns = sun_positions("2009-01-01", "2027-08-11")
    rng = np.random.default_rng(0)
    lit = np.argwhere(nasa.z > 0)
    bright = np.argwhere(nasa.z * SCALE > 0.6)
    picks = {"random": lit[rng.choice(len(lit), N_RANDOM, replace=False)], "brightest": bright[rng.choice(len(bright), N_BRIGHT, replace=False)]}

    def one(rc):
        x, y = nasa.left + (rc[1] + 0.5) * nasa.step, nasa.top - (rc[0] + 0.5) * nasa.step
        layers = [(fine, min(5_000, fine.room(x, y) // 80 * 80)), (mid, 100_000), (far, 450_000)]
        f = sun_fraction(horizon(x, y, 0.0, layers, n_az=720), *sun_angles(suns, x, y))
        return f.mean(), (f > 0).mean()

    with ThreadPoolExecutor(8) as pool:
        for name, cells in picks.items():
            theirs = nasa.z[cells[:, 0], cells[:, 1]] * SCALE
            ours = np.array(list(pool.map(one, cells)))
            for label, v in (("average share of the disk", ours[:, 0]), ("share of time any Sun shows", ours[:, 1])):
                d = v - theirs
                print(f"{name:<10} n={len(d)} {label:<28} correlation {np.corrcoef(v, theirs)[0, 1]:.3f}  mean gap {d.mean():+.3f}  typical gap {np.median(abs(d)):.3f}  95% within {np.quantile(abs(d), 0.95):.3f}")


if __name__ == "__main__":
    main()
