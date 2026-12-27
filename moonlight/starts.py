"""Score every place as a starting spot for a slow rover looking for ground that never gets sun."""
import base64
import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

SCRIPT = Path(__file__).resolve().parent.parent / "web" / "starts-build.js"
SPEED, BATTERY, DAYS = 0.01, 5400, 7  # m/s, Wh, days: NASA's planned pace and battery for VIPER
EVERY_DAYS = 9  # keeps departures from always landing on the same part of the 29.5-day lunar day
WORKERS = 8


def dark_ground(size: int, step_km: float, rover: dict, suns: str, hours: int) -> np.ndarray:
    """Never-sunlit km2 a rover can visit: one row per departure through the year, one column per starting cell."""
    if not shutil.which("node"):
        raise SystemExit("Building the map page needs Node.js: https://nodejs.org")
    departures = list(range(0, hours - DAYS * 24 - 1, EVERY_DAYS * 24))

    def run(some):
        given = {"size": size, "step": step_km, "rover": rover, "suns": suns, "speed": SPEED, "battery": BATTERY, "days": DAYS, "departures": some}
        done = subprocess.run(["node", str(SCRIPT)], input=json.dumps(given), stdout=subprocess.PIPE, text=True, check=True)
        return [np.frombuffer(base64.b64decode(line), "<u2") for line in done.stdout.split()]

    shares = [departures[w::WORKERS] for w in range(min(WORKERS, len(departures)))]
    rows = np.empty((len(departures), size * size))
    with ThreadPoolExecutor(WORKERS) as pool:
        for w, got in enumerate(pool.map(run, shares)):
            rows[w::WORKERS] = got
    return rows * step_km**2


def top_spots(score: np.ndarray, size: int, step_km: float, count: int = 3, apart_km: float = 3.0) -> list[int]:
    """The best cells, skipping any too close to a better one."""
    where = np.c_[np.arange(size * size) % size, np.arange(size * size) // size] * step_km
    left, picks = score.astype(float).copy(), []
    while len(picks) < count and left.max() > 0:
        best = int(np.argmax(left))
        picks.append(best)
        left[np.hypot(*(where - where[best]).T) < apart_km] = 0
    return picks
