"""Reproduce the Shackleton rim result in Fincannon (2007), NASA/TM-2007-215025, with modern terrain.

The paper used a 1997 radar map that put the rim at about 1.9 km. Today's laser map says 1.74 km.
We run the real rim, then lift the site to the paper's height to see whether that alone explains the gap.
"""
from moonlight.geometry import to_latlon, to_map
from moonlight.horizon import horizon
from moonlight.illumination import sun_fraction
from moonlight.layers import layers_for
from moonlight.storage import longest_dark, storage_hours
from moonlight.sun import sun_angles, sun_positions
from moonlight.terrain import load_geotiff, load_mid

DAYS = [("1994-02-02", "1994-03-03"), ("1994-02-26", "1994-03-27"), ("1994-03-27", "1994-04-26"), ("1994-04-26", "1994-05-25")]
RATIOS = [4, 2, 1, 0.5, 0.25]
A1 = (-89.8, 213)
PAPER_CAUTIOUS = ([0.71, 0.75, 0.90, 0.98], [117, 103, 94, 81, 73])  # site 50 m lower, terrain 50 m higher
PAPER_AS_MAPPED = ([0.76, 0.80, 0.92, 0.99], [92, 85, 72, 62, 62])
# All the paper's sites: approximate lat, east lon, height in km.
HEIGHTS = {"A1": (*A1, 1.9), "A2": (-89.9, 237, 1.7), "A3": (-89.9, 301, 1.7), "B": (-89.4, 233, 1.9), "C": (-88.6, 293, 2.1),
           "D": (-88.0, 195, 3.2), "E": (-86.0, 4, 4.8), "F": (-88.9, 129, 2.2), "G": (-88.9, 258, 3.1), "H": (-89.4, 121, 1.5)}


def show(label, light, hours, dark=None):
    tail = f"  longest dark {dark:4.0f} h" if dark is not None else ""
    print(f"  {label:<30}" + " ".join(f"{v:5.2f}" for v in light) + "  |" + " ".join(f"{v:4.0f}" for v in hours) + tail)


def main():
    rim = load_geotiff("site04_5m.tif")
    x, y = rim.highest_near(*to_map(*A1), 1500)
    layers, ground = layers_for(x, y), rim.height(x, y)
    suns = [sun_angles(sun_positions(*d), x, y) for d in DAYS]
    lat, lon = to_latlon(x, y)
    print(f"Shackleton rim high point: {lat:.2f}, {lon:.1f}E, {ground:.0f} m")
    print("Average light on the worst lunar day and the three days near it | storage hours at recharge ratio 4, 2, 1, 0.5, 0.25")
    show("paper, cautious", *PAPER_CAUTIOUS)
    show("paper, as mapped", *PAPER_AS_MAPPED)
    for height in (0, 2, 10, 100, 1900 - ground):
        h = horizon(x, y, height, layers)
        f = [sun_fraction(h, *s) for s in suns]
        label = f"ours, {height:.0f} m up" + (" (paper's 1.9 km)" if height > 100 else "")
        show(label, [v.mean() for v in f], [storage_hours(f[0], r) for r in RATIOS], longest_dark(f[0])[1])
    print("\nHeight in km: paper / highest ground within 5 km today")
    mid = load_mid()
    for name, (lat, lon, km) in HEIGHTS.items():
        print(f"  {name:<3} {km} / {mid.height(*mid.highest_near(*to_map(lat, lon), 5_000)) / 1000:.1f}")


if __name__ == "__main__":
    main()
