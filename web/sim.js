// The same sunlight model as moonlight/*.py, for the browser. tests/test_page_model.py checks that they agree.
const Sim = (() => {
  const R_MOON = 1737.4, R_SUN = 695700, TAU = 2 * Math.PI; // km
  const LIMIT = Math.PI / 60; // stored horizons run from -3 to 3 degrees, 0 to 255

  const decode = (byte) => (byte / 255) * 2 * LIMIT - LIMIT;

  function toLatLon(x, y) {
    const colat = 2 * Math.atan(Math.hypot(x, y) / (2 * R_MOON));
    return [colat * 360 / TAU - 90, ((Math.atan2(x, y) * 360) / TAU + 360) % 360];
  }

  // Up, north and east at a map point (km), as nine numbers.
  function axes(x, y) {
    const [lat, lon] = toLatLon(x, y).map((d) => (d * TAU) / 360);
    const [sa, ca, so, co] = [Math.sin(lat), Math.cos(lat), Math.sin(lon), Math.cos(lon)];
    return [ca * co, ca * so, sa, -sa * co, -sa * so, ca, -so, co, 0];
  }

  // Azimuth, elevation and angular radius of the Sun (position in km from the Moon's centre).
  function sunAngles(a, sx, sy, sz) {
    const x = sx - a[0] * R_MOON, y = sy - a[1] * R_MOON, z = sz - a[2] * R_MOON;
    const d = Math.hypot(x, y, z);
    const az = Math.atan2(x * a[6] + y * a[7], x * a[3] + y * a[4] + z * a[5]);
    return [(az + TAU) % TAU, Math.asin((x * a[0] + y * a[1] + z * a[2]) / d), Math.asin(R_SUN / d)];
  }

  // Share of the Sun's disk above the horizon, cut into vertical strips.
  function sunFraction(horizon, offset, nAz, az, el, radius, strips) {
    let seen = 0, total = 0;
    for (let s = 0; s < strips; s++) {
      const t = (2 * s + 1) / strips - 1;
      const half = radius * Math.sqrt(1 - t * t);
      const a = ((((az + t * radius) / TAU) * nAz) % nAz + nAz) % nAz;
      const a0 = Math.floor(a), f = a - a0;
      const h = decode((1 - f) * horizon[offset + (a0 % nAz)] + f * horizon[offset + ((a0 + 1) % nAz)]);
      seen += Math.min(Math.max(el + half - h, 0), 2 * half);
      total += 2 * half;
    }
    return seen / total;
  }

  // Hourly share of the Sun for one spot. `suns` is x, y, z, x, y, z, ...
  function year(horizon, offset, nAz, x, y, suns) {
    const a = axes(x, y), out = new Float32Array(suns.length / 3);
    for (let i = 0; i < out.length; i++) {
      out[i] = sunFraction(horizon, offset, nAz, ...sunAngles(a, suns[3 * i], suns[3 * i + 1], suns[3 * i + 2]), 11);
    }
    return out;
  }

  function longestDark(fraction) {
    let begin = 0, longest = 0, run = 0;
    fraction.forEach((f, i) => {
      run = f <= 0 ? run + 1 : 0;
      if (run > longest) { longest = run; begin = i - run + 1; }
    });
    return { begin, hours: longest };
  }

  // Hours of normal use a battery must hold. Same rule as moonlight/storage.py.
  function storageHours(fraction, ratio) {
    let level = 0, worst = 0;
    for (const f of fraction) {
      level = Math.min(level + (f >= 0.999 ? 1 / ratio : f - 1), 0);
      worst = Math.min(worst, level);
    }
    return -worst;
  }

  return { LIMIT, decode, toLatLon, axes, sunAngles, sunFraction, year, longestDark, storageHours };
})();
if (typeof module !== "undefined") module.exports = Sim;
