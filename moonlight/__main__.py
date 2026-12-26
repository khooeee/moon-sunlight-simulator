"""Sunlight report for one spot: python -m moonlight --lat -89.78 --lon 203.8 --height 10"""
import argparse
from datetime import datetime, timedelta

from .geometry import to_map
from .horizon import horizon
from .illumination import sun_fraction
from .layers import layers_for
from .storage import longest_dark, storage_hours
from .sun import sun_angles, sun_positions


def main():
    p = argparse.ArgumentParser(prog="moonlight", description="When does this spot near the Moon's south pole get sunlight?")
    p.add_argument("--lat", type=float, required=True, help="latitude, e.g. -89.78")
    p.add_argument("--lon", type=float, required=True, help="east longitude, 0 to 360")
    p.add_argument("--height", type=float, default=10, help="solar panel height above ground, metres")
    p.add_argument("--start", default="2027-01-01")
    p.add_argument("--stop", default="2028-01-01")
    p.add_argument("--load-kw", type=float, default=1, help="steady power use")
    a = p.parse_args()

    x, y = to_map(a.lat, a.lon)
    layers = layers_for(x, y)
    fraction = sun_fraction(horizon(x, y, a.height, layers), *sun_angles(sun_positions(a.start, a.stop), x, y))
    begin, dark = longest_dark(fraction)
    print(f"{a.lat}, {a.lon}E, ground {layers[0][0].height(x, y):.0f} m, panels {a.height:g} m up, terrain detail {layers[0][0].step:g} m")
    print(f"  Average sunlight        {100 * fraction.mean():.0f}%")
    if dark:
        print(f"  Longest full darkness   {dark:.0f} hours, from {datetime.fromisoformat(a.start) + timedelta(hours=begin):%Y-%m-%d %H:%M} UTC")
    for label, ratio in (("fast", 0.25), ("slow", 4)):
        print(f"  Battery, {label} recharge  {storage_hours(fraction, ratio) * a.load_kw:.0f} kWh for a steady {a.load_kw:g} kW")


if __name__ == "__main__":
    main()
