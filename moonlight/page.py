"""Build the map page, one self-contained file: python -m moonlight.page"""
import argparse
import base64
import json
import zlib
from pathlib import Path

import numpy as np

from .geometry import to_map
from .horizon import horizon
from .layers import layers_for
from .region import Region, compute_region
from .relief import relief_png
from .slope import cell_slopes
from .starts import BATTERY, DAYS, EVERY_DAYS, SPEED, dark_ground
from .sun import sun_positions
from .terrain import load_center
from .top_spots import steady_spots

ROOT = Path(__file__).resolve().parent.parent
LIMIT = np.pi / 60  # horizons are stored from -3 to 3 degrees; the Sun never leaves that band here
SPOTS = {"Shackleton rim": (-89.78, 203.8), "Ridge next to it": (-89.45, 222.7), "Shackleton crater floor": (-89.67, 129.8)}
SCRIPTS = ["sim.js", "map.js", "charts.js", "rover.js", "rover-panel.js", "starts-panel.js", "app.js"]
ROVER_HEIGHT = 2.0  # metres to the middle of the rover's solar panels


def b64(data) -> str:
    return base64.b64encode(data if isinstance(data, bytes) else data.tobytes()).decode()


def to_units(h: np.ndarray) -> np.ndarray:
    """Horizon in the page's units, where 0 to 255 spans -LIMIT to LIMIT."""
    return (h + LIMIT) / (2 * LIMIT) * 255


def pack_horizons(h: np.ndarray) -> str:
    q = np.clip(np.round(to_units(h)), 0, 255).astype(np.uint8)
    return b64(zlib.compress(np.diff(q, axis=1, prepend=np.uint8(0)).tobytes(), 9))


def spot(name: str, lat: float, lon: float, height: float) -> dict:
    x, y = to_map(lat, lon)
    layers = layers_for(x, y)
    h = horizon(x, y, height, layers)
    return {"name": name, "x": x / 1000, "y": y / 1000, "nAz": len(h), "detail": f"{layers[0][0].step:g} m", "horizon": b64(to_units(h).astype("<f4"))}


def rover_data(region: Region, slopes: np.ndarray) -> dict:
    return {"nAz": region.horizons.shape[1], "horizons": pack_horizons(region.horizons), "lit": b64((region.yearly > 0).astype(np.uint8)),
            "slopes": b64(np.clip(np.ceil(slopes * 8), 0, 255).astype(np.uint8))}


def starts_data(ground: np.ndarray, size: int, step_km: float) -> dict:
    """Per cell: average km2 of never-sunlit ground in reach, departures that reach any, and the best departure."""
    score = ground.mean(axis=0)
    return {"speed": SPEED, "battery": BATTERY, "days": DAYS, "departures": [d * EVERY_DAYS * 24 for d in range(len(ground))],
            "area": b64(score.astype("<f4")), "reached": b64((ground > 0).sum(axis=0).astype(np.uint8)),
            "when": b64(ground.argmax(axis=0).astype(np.uint8)), "spots": steady_spots(ground, size, step_km)}


def build(region: Region, rover: Region, suns: np.ndarray, year: int, height: float) -> str:
    half = region.size * region.step / 2
    ground, km = load_center(), region.step / 1000
    rover_part, packed_suns = rover_data(rover, cell_slopes(ground, rover.size, rover.step)), b64(suns.astype("<f4"))
    best = starts_data(dark_ground(rover.size, km, rover_part, packed_suns, len(suns)), rover.size, km)
    data = {
        "start": f"{year}-01-01T00:00:00Z", "size": region.size, "step": km, "nAz": region.horizons.shape[1],
        "horizons": pack_horizons(region.horizons), "yearly": b64(np.round(region.yearly * 255).astype(np.uint8)),
        "suns": packed_suns, "relief": b64(relief_png(ground, half)),
        "rover": rover_part, "best": best,
        "spots": [spot(name, *place, height) for name, place in SPOTS.items()],
    }
    web = ROOT / "web"
    page = (web / "page.html").read_text()
    parts = {"CSS": (web / "page.css").read_text(), "YEAR": year, "HEIGHT": f"{height:g}", "SPAN": f"{2 * half / 1000:g}",
             "DEPARTURES": len(best["departures"]), "DAYS": DAYS, "SPEED": f"{SPEED * 100:g}",
             "JS": "\n".join((web / s).read_text() for s in SCRIPTS), "DATA": json.dumps(data)}
    for key, value in parts.items():
        page = page.replace("{{" + key + "}}", str(value))
    return page


def main():
    p = argparse.ArgumentParser(prog="moonlight.page", description="Build the Moon sunlight simulator page.")
    p.add_argument("--year", type=int, default=2027)
    p.add_argument("--height", type=float, default=10, help="solar panel height above ground, metres")
    p.add_argument("--out", type=Path, default=ROOT / "build" / "moon-sunlight-simulator.html")
    a = p.parse_args()
    suns = sun_positions(f"{a.year}-01-01", f"{a.year + 1}-01-01")
    page = build(compute_region(suns, a.height), compute_region(suns, ROVER_HEIGHT, n_az=360), suns, a.year, a.height)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(page)
    print(f"{a.out} ({len(page) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
