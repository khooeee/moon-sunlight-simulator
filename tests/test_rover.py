"""Check the page's rover range against known answers and against trying every possible trip."""
import json
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
WEB = Path(__file__).resolve().parent.parent / "web"
RUN = """
const Rover = require(process.argv[1]), d = JSON.parse(require("fs").readFileSync(0, "utf8"));
const it = Rover.plan({ ...d, open: Uint8Array.from(d.open), frames: d.frames.map((f) => Uint8Array.from(f)) });
let s; do { s = it.next(); } while (!s.done);
const r = s.value, trips = {};
if (!r.problem) r.first.forEach((k, i) => { if (k >= 0) trips[i] = r.route(i); });
console.log(JSON.stringify({ problem: r.problem, first: r.first && [...r.first], trips, dt: r.dt, last: r.last, solar: Rover.SOLAR, parked: Rover.PARKED, reserve: Rover.RESERVE, driving: Rover.drivingPower(d.speed) }));
"""


def plan(**given):
    given = {k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in given.items()}
    done = subprocess.run(["node", "-e", RUN, str(WEB / "rover.js")], input=json.dumps(given), capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def field(size, hours, light):
    return {"size": size, "stepMetres": 250, "open": np.ones(size * size, int), "frames": np.full((hours + 1, size * size), light), "hours": hours, "speed": 0.1}


def test_in_the_dark_it_turns_back_at_half_the_battery():
    f = field(41, 72, 0)
    f["frames"][:, 20 * 41 + 20] = 255  # only the start is lit
    r = plan(**f, start=20 * 41 + 20, battery=2000)
    reached = max(abs(int(i) % 41 - 20) for i in r["trips"] if int(i) // 41 == 20)
    there_and_back = 2 * 2 * r["driving"] * r["dt"]
    assert reached == pytest.approx(2000 * 0.8 / there_and_back, abs=1)


def test_in_full_sun_only_time_limits_it():
    r = plan(**field(61, 10, 255), start=30 * 61, battery=2000)
    assert max(int(i) % 61 for i in r["trips"] if int(i) // 61 == 30) == r["last"] // 2


def test_steep_ground_blocks_the_way_and_dark_starts_are_refused():
    f = field(9, 24, 255)
    f["open"][4::9] = 0
    assert all(int(i) % 9 < 4 for i in plan(**f, start=36, battery=5000)["trips"])
    assert plan(**f, start=40, battery=5000)["problem"] == "steep"
    assert plan(**field(9, 72, 0), start=40, battery=5000)["problem"] == "dark"


@pytest.mark.parametrize("seed", range(8))
def test_matches_trying_every_trip(seed):
    rng = np.random.default_rng(seed)
    f = field(4, 4, 0)
    f["frames"] = rng.choice([0, 0, 0, 120, 255], (5, 16))
    f["open"] = (rng.random(16) < 0.85).astype(int)
    start, battery = 5, 520.0
    f["open"][start] = 1
    r = plan(**f, start=start, battery=battery)
    dt, last, low = r["dt"], r["last"], r["reserve"] * battery

    def gain(k, i):
        hours = range(int(k * dt), max(int(np.ceil((k + 1) * dt - 1e-9)), int(k * dt) + 1))
        return np.mean([f["frames"][min(h, 4)][i] for h in hours]) / 255 * r["solar"] * dt

    def moves(k, i):
        yield k + 1, i, gain(k, i) - r["parked"] * dt
        row, col, cost = i // 4, i % 4, r["driving"] * dt
        ok = lambda a, b: 0 <= a < 4 and 0 <= b < 4 and f["open"][4 * a + b]
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                j = i + 4 * dr + dc
                if (dr or dc) and ok(row + dr, col + dc):
                    if not (dr and dc):
                        yield k + 2, j, gain(k, i) + gain(k + 1, j) - 2 * cost
                    elif ok(row, col + dc) or ok(row + dr, col):
                        yield k + 3, j, gain(k, i) + (gain(k + 1, i) + gain(k + 1, j)) / 2 + gain(k + 2, j) - 3 * cost

    def search(margin):
        """Every cell on some trip that stays above the reserve and ends in sunlight."""

        @lru_cache(None)
        def cells(k, i, e):
            if k == last:
                return frozenset([i]) if gain(k, i) >= r["parked"] * dt else frozenset()
            found = frozenset()
            for t, j, net in moves(k, i):
                left = round(min(e + net, battery), 6)
                if t <= last and left >= low + margin:
                    found |= cells(t, j, left)
            return found | {i} if found else found

        return cells(0, start, battery)

    ours = {int(i) for i in r["trips"]}
    unit = battery / 254  # the page rounds the battery it must keep up to one unit
    assert search(unit) <= ours <= search(-1e-6)
    for trip in r["trips"].values():
        assert trip["out"][0] == {"k": 0, "i": start}
        assert min(s["e"] for s in trip["back"]) >= low - unit
