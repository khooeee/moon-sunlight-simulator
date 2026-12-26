"""Compare with Barker et al. (2021), Table 2: seven spots on the ridge near Shackleton, 2024-2026, panels 5 m up.

Their figures are the pessimistic 1-in-100 case over 100 terrain variants, averaged over each region's pixels,
so ours (best-guess terrain, one pixel) should be a little sunnier and have shorter dark spells.
"""
import numpy as np

from moonlight.horizon import horizon
from moonlight.illumination import sun_fraction
from moonlight.storage import longest_dark
from moonlight.sun import sun_angles, sun_positions
from moonlight.terrain import load_far, load_geotiff, load_mid

X = [11.5825, 11.4875, 11.3525, 11.2875, 11.1025, 10.8025, 10.2275]
Y = [12.4625, 12.5575, 12.5025, 12.1675, 11.9425, 11.7375, 11.5525]
LIGHT = {1: [49.30, 55.57, 57.60, 52.19, 56.25, 56.56, 53.72], 5: [88.21, 87.82, 83.64, 87.43, 84.94, 86.97, 82.47]}
DARK_DAYS = {1: [28.56, 28.69, 28.10, 26.92, 28.03, 19.79, 28.25], 5: [6.14, 7.95, 9.56, 4.30, 4.90, 4.41, 5.52]}


def main():
    layers = [(load_geotiff("site01_5m.tif"), 5_000), (load_mid(), 100_000), (load_far(), 450_000)]
    suns = sun_positions("2024-01-01", "2026-01-01")
    for height in (5, 1):
        print(f"{height} m up: spot, light % (ours / their pessimistic case), longest dark days (ours / theirs)")
        for i, (x, y) in enumerate(zip(X, Y)):
            x, y = -x * 1000, -y * 1000
            f = sun_fraction(horizon(x, y, height, layers), *sun_angles(suns, x, y))
            dark = longest_dark(f)[1] / 24
            print(f"  {i + 1}  {100 * f.mean():5.1f} / {LIGHT[height][i]:5.1f}   {dark:5.2f} / {DARK_DAYS[height][i]:5.2f}")


if __name__ == "__main__":
    main()
