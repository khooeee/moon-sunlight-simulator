"""The page has its own copy of the model in JavaScript. Check it gives the same answers as the Python one."""
import base64
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from moonlight.geometry import to_map
from moonlight.illumination import sun_fraction
from moonlight.page import pack_horizons, to_units
from moonlight.storage import longest_dark, storage_hours
from moonlight.sun import sun_angles

ROOT = Path(__file__).resolve().parent.parent
RUN = """
const Sim = require(process.argv[1]), zlib = require("zlib");
const d = JSON.parse(require("fs").readFileSync(0, "utf8")), bytes = (s) => Uint8Array.from(Buffer.from(s, "base64"));
const suns = new Float32Array(bytes(d.suns).buffer), exact = new Float32Array(bytes(d.exact).buffer);
const packed = Uint8Array.from(zlib.inflateSync(bytes(d.packed)));
for (let i = 1; i < packed.length; i++) packed[i] += packed[i - 1];
const report = (h) => { const f = Sim.year(h, 0, h.length, d.x, d.y, suns); return { f: [...f], dark: Sim.longestDark(f), slow: Sim.storageHours(f, 4) }; };
console.log(JSON.stringify({ exact: report(exact), packed: report(packed), at: Sim.toLatLon(d.x, d.y) }));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_javascript_matches_python():
    x, y = to_map(-89.6, 210)
    hours = np.arange(24 * 60)
    lon, lat = np.radians(-0.508 * hours), np.radians(1.4 - 0.0005 * hours)
    suns = 1.5e8 * np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
    h = np.radians(1.2 * np.sin(np.arange(720) / 23) - 1.3)
    b64 = lambda a: base64.b64encode(a.astype("<f4").tobytes()).decode()
    given = {"suns": b64(suns), "exact": b64(to_units(h)), "packed": pack_horizons(h[None]), "x": x / 1000, "y": y / 1000}
    done = subprocess.run(["node", "-e", RUN, str(ROOT / "web" / "sim.js")], input=json.dumps(given), capture_output=True, text=True, check=True)
    got = json.loads(done.stdout)

    f = sun_fraction(h, *sun_angles(suns, x, y))
    assert 0.2 < f.mean() < 0.8
    assert got["at"] == pytest.approx([-89.6, 210])
    assert np.allclose(got["exact"]["f"], f, atol=1e-3)
    assert (got["exact"]["dark"]["begin"], got["exact"]["dark"]["hours"]) == longest_dark(f)
    assert got["exact"]["slow"] == pytest.approx(storage_hours(f, 4), abs=1.5)
    assert np.allclose(got["packed"]["f"], f, atol=0.04)
