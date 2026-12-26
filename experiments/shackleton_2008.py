"""Reproduce Table 1 of Fincannon (2008), NASA/TM-2008-215446: the same author's update with a better radar map.

Each site is one 600 m cell. We average today's terrain to the same cell size and use the same rules.
"""
import numpy as np

from moonlight.geometry import to_map
from moonlight.horizon import horizon
from moonlight.illumination import sun_fraction
from moonlight.storage import storage_hours
from moonlight.sun import sun_angles, sun_positions
from moonlight.terrain import load_center, load_far

# area, lat, east lon, height (km, on the radar map's own zero), light on the worst lunar day, storage hours at ratio 4, 1, 0.25
PAPER = [
    ("A", -89.75, 205.56, 0.96, 0.55, [248, 95, 62]),
    ("A", -89.72, 207.47, 0.96, 0.56, [247, 86, 63]),
    ("A", -89.73, 203.75, 0.96, 0.56, [239, 87, 63]),
    ("A", -89.74, 209.48, 0.91, 0.41, [367, 235, 106]),
    ("A", -89.76, 211.76, 0.82, 0.36, [404, 289, 118]),
    ("B", -89.44, 220.71, 1.20, 0.65, [181, 156, 126]),
    ("A", -89.64, 197.45, 0.96, 0.54, [244, 171, 130]),
    ("A", -89.66, 198.43, 0.91, 0.50, [275, 193, 131]),
    ("A", -89.69, 204.15, 0.91, 0.36, [405, 276, 144]),
    ("A", -89.65, 201.50, 0.91, 0.52, [257, 173, 144]),
    ("B", -89.43, 222.21, 1.20, 0.70, [194, 171, 146]),
    ("B", -89.42, 220.91, 1.20, 0.70, [197, 170, 147]),
    ("A", -89.67, 202.75, 0.87, 0.33, [425, 290, 149]),
    ("C", -88.82, 126.20, 0.91, 0.68, [185, 178, 151]),
    ("B", -89.47, 220.49, 1.10, 0.55, [253, 181, 155]),
    ("B", -89.46, 219.14, 1.15, 0.52, [266, 181, 157]),
    ("C", -88.84, 126.77, 0.87, 0.53, [274, 211, 157]),
    ("C", -88.81, 126.96, 0.91, 0.68, [187, 181, 157]),
    ("C", -88.81, 125.65, 0.87, 0.56, [215, 183, 159]),
    ("C", -88.83, 125.43, 0.87, 0.42, [352, 186, 160]),
    ("C", -88.79, 126.40, 0.87, 0.60, [190, 184, 160]),
    ("B", -89.40, 222.34, 1.20, 0.68, [212, 186, 161]),
    ("A", -89.68, 199.54, 0.87, 0.30, [448, 314, 162]),
    ("B", -89.47, 217.50, 1.06, 0.49, [288, 219, 168]),
    ("B", -89.48, 218.83, 1.10, 0.47, [299, 196, 169]),
    ("B", -89.39, 223.70, 1.15, 0.65, [231, 198, 169]),
    ("C", -88.78, 125.86, 0.77, 0.59, [192, 187, 169]),
    ("B", -89.42, 223.64, 1.15, 0.65, [229, 197, 171]),
]


def main():
    cells = load_center().coarsened(10)
    layers = [(cells, 100_000), (load_far(), 450_000)]
    suns = sun_positions("1994-01-30", "1994-03-02")
    print("site             light: ours / paper    storage hours at ratio 4, 1, 0.25: ours / paper")
    ours, theirs = [], []
    for area, lat, lon, _, light, hours in PAPER:
        # Site positions are approximate, so take the highest cell centre within one cell.
        x, y = cells.highest_near(*to_map(lat, lon), 600)
        f = sun_fraction(horizon(x, y, 0.0, layers), *sun_angles(suns, x, y))
        got = [storage_hours(f, r) for r in (4, 1, 0.25)]
        ours.append([f.mean(), *got])
        theirs.append([light, *hours])
        print(f"{area} {lat:.2f} {lon:.1f}E   {f.mean():.2f} / {light:.2f}    " + " ".join(f"{v:4.0f}" for v in got) + "  / " + " ".join(f"{v:4d}" for v in hours))
    ours, theirs = np.array(ours), np.array(theirs)
    for area in "ABC":
        pick = [i for i, p in enumerate(PAPER) if p[0] == area]
        print(f"median, area {area} (n={len(pick)}): ours " + " ".join(f"{v:.2f}" for v in np.median(ours[pick], 0)) + " | paper " + " ".join(f"{v:.2f}" for v in np.median(theirs[pick], 0)))


if __name__ == "__main__":
    main()
