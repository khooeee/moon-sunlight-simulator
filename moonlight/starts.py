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
EVERY_DAYS = 3  # about 120 departures; with 40 the ranking still depended on the dates
WORKERS, BATCH = 8, 5  # departures in a batch are consecutive, so they can share hours of light


def dark_ground(size: int, step_km: float, rover: dict, suns: str, hours: int) -> np.ndarray:
    """Never-sunlit km2 a rover can visit: one row per departure through the year, one column per starting cell.

    Cells in shadow at departure score zero, because the trip starts with a full battery."""
    if not shutil.which("node"):
        raise SystemExit("Building the map page needs Node.js: https://nodejs.org")
    departures = list(range(0, hours - DAYS * 24 - 1, EVERY_DAYS * 24))

    def run(some):
        given = {"size": size, "step": step_km, "rover": rover, "suns": suns, "speed": SPEED, "battery": BATTERY, "days": DAYS, "departures": some}
        done = subprocess.run(["node", str(SCRIPT)], input=json.dumps(given), stdout=subprocess.PIPE, text=True, check=True)
        return [np.frombuffer(base64.b64decode(line), "<u2") for line in done.stdout.split()]

    batches = [departures[k:k + BATCH] for k in range(0, len(departures), BATCH)]
    with ThreadPoolExecutor(WORKERS) as pool:
        rows = [row for got in pool.map(run, batches) for row in got]
    return np.array(rows, float) * step_km**2
