// Where a solar rover can go from one spot and still end the trip in sunlight with battery to spare.
//
// Time runs in small steps: a move to a side neighbour takes 2 steps, to a corner neighbour 3.
// 1. Backwards from the end of the trip: the least battery that still gets the rover home from each cell at each step.
// 2. Forwards from the start: the most battery the rover can have in each cell, dropping any state below that least.
// Whatever survives step 2 is somewhere it can visit and come back from.
const Rover = (() => {
  const SOLAR = 450, PARKED = 80, RESERVE = 0.2, MAX_SLOPE = 15; // watts, watts, share of battery, degrees
  const NEVER = 255, SIDES = [[0, -1], [1, 0], [0, 1], [-1, 0], [1, -1], [1, 1], [-1, 1], [-1, -1]]; // last four are corners
  const drivingPower = (speed) => PARKED + 1400 * speed; // 220 W at 0.1 m/s

  // Hourly sunlight, 0 to 255, for every open cell. Yields so the page stays responsive.
  function* lightFrames({ size, step, nAz, horizons, suns }, open, hour, count) {
    const cells = [], out = Array.from({ length: count }, () => new Uint8Array(size * size));
    for (let i = 0; i < size * size; i++) if (open[i]) cells.push([i, Sim.axes(((i % size) + 0.5 - size / 2) * step, (size / 2 - Math.floor(i / size) - 0.5) * step)]);
    for (let h = 0; h < count; h++) {
      const at = 3 * (hour + h);
      for (const [i, a] of cells) {
        const [az, el, radius] = Sim.sunAngles(a, suns[at], suns[at + 1], suns[at + 2]);
        out[h][i] = Math.round(255 * Sim.sunFraction(horizons, i * nAz, nAz, az, el, radius, 3));
      }
      yield h / count;
    }
    return out;
  }

  const stepHours = (stepMetres, speed) => stepMetres / speed / 2 / 3600;

  // Step 1. The least battery that is enough in each cell at each step, whatever the start.
  function* survey({ size, stepMetres, open, frames, speed, battery, hours }) {
    const n = size * size, dt = stepHours(stepMetres, speed), last = Math.floor(hours / dt), reserve = RESERVE * battery;
    const drive = drivingPower(speed) * dt, parked = PARKED * dt, unit = battery / 254;
    const cells = [], near = new Int32Array(8 * n).fill(-1);
    for (let i = 0; i < n; i++) {
      if (!open[i]) continue;
      cells.push(i);
      const c = i % size, r = Math.floor(i / size);
      const ok = (dc, dr) => c + dc >= 0 && c + dc < size && r + dr >= 0 && r + dr < size && open[i + dc + dr * size];
      SIDES.forEach(([dc, dr], d) => { if (ok(dc, dr) && (d < 4 || ok(dc, 0) || ok(0, dr))) near[8 * i + d] = i + dc + dr * size; });
    }
    // Energy gained in each cell during step k, averaged over the hours it covers.
    const gains = new Map();
    function gain(k) {
      if (!gains.has(k)) {
        const g = new Float32Array(n), a = Math.floor(k * dt), b = Math.max(Math.ceil((k + 1) * dt - 1e-9), a + 1), w = (SOLAR * dt) / 255 / (b - a);
        for (let h = a; h < b; h++) { const f = frames[Math.min(h, frames.length - 1)]; for (const i of cells) g[i] += w * f[i]; }
        gains.set(k, g);
        if (last > 100) for (const old of gains.keys()) if (Math.abs(old - k) > 4) gains.delete(old); // save memory on long, fast trips
      }
      return gains.get(k);
    }
    // Net battery change for a move from i to j in direction d starting at step k.
    const moveNet = (g0, g1, g2, i, j, d) => (d < 4 ? g0[i] + g1[j] - 2 * drive : g0[i] + (g1[i] + g1[j]) / 2 + g2[j] - 3 * drive);

    const need = Array.from({ length: last + 1 }, () => new Uint8Array(n).fill(NEVER)); // rounded up, in units
    const ring = Array.from({ length: 4 }, () => new Float32Array(n).fill(Infinity));
    const end = gain(last);
    for (const i of cells) if (end[i] >= parked) ring[last % 4][i] = reserve;
    for (let k = last; k >= 0; k--) {
      const now = ring[k % 4];
      if (k < last) {
        const [a, b, c] = [1, 2, 3].map((s) => (k + s <= last ? ring[(k + s) % 4] : null)), [g0, g1, g2] = [gain(k), gain(k + 1), gain(k + 2)];
        for (const i of cells) {
          let best = a[i] - g0[i] + parked;
          for (let d = 0; d < 8; d++) {
            const j = near[8 * i + d], next = d < 4 ? b : c;
            if (j >= 0 && next && next[j] < Infinity) best = Math.min(best, next[j] - moveNet(g0, g1, g2, i, j, d));
          }
          now[i] = best > battery ? Infinity : Math.max(best, reserve);
        }
      }
      for (const i of cells) need[k][i] = now[i] === Infinity ? NEVER : Math.min(Math.ceil(now[i] / unit - 1e-4), 254);
      if (k % 8 === 0) yield 1 - k / last;
    }
    const scratch = { level: Array.from({ length: 4 }, () => new Float32Array(n).fill(-1)), lists: [[], [], [], []], seen: new Int32Array(n), run: 0 };
    return { size, n, open, near, gain, moveNet, need, unit, battery, parked, dt, last, scratch };
  }

  function problemAt({ open, need }, start) {
    return !open[start] ? "steep" : need[0][start] === NEVER ? "dark" : null;
  }

  // Step 2. Calls visit(cell, step, battery) once for each cell the rover can visit from `start`, at its earliest arrival.
  // `how`, if given, records the move that led to each state.
  function explore({ near, gain, moveNet, need, unit, battery, parked, last, scratch }, start, visit, how) {
    const { level, lists, seen } = scratch, run = ++scratch.run;
    const push = (k, j, e, action) => {
      if (k > last || need[k][j] === NEVER) return;
      e = Math.min(e, battery);
      const slot = level[k % 4];
      if (e < need[k][j] * unit - 1e-6 || e <= slot[j]) return;
      if (slot[j] < 0) lists[k % 4].push(j);
      slot[j] = e;
      if (how) how[k][j] = action;
    };
    push(0, start, battery, 1);
    for (let k = 0; k <= last; k++) {
      const now = level[k % 4], list = lists[k % 4];
      if (!list.length) continue;
      const g0 = gain(k), g1 = gain(k + 1), g2 = gain(k + 2);
      for (const i of list) {
        const e = now[i];
        if (seen[i] !== run) { seen[i] = run; visit(i, k, e); }
        push(k + 1, i, e + g0[i] - parked, 1);
        for (let d = 0; d < 8; d++) { const j = near[8 * i + d]; if (j >= 0) push(k + (d < 4 ? 2 : 3), j, e + moveNet(g0, g1, g2, i, j, d), 2 + d); }
      }
      for (const i of list) now[i] = -1;
      list.length = 0;
    }
  }

  // Everywhere one rover can go from `start`, with the trip to each place.
  function* plan({ start, ...settings }) {
    const world = yield* survey(settings), problem = problemAt(world, start);
    if (problem) return { problem };
    const { size, n, near, gain, moveNet, need, unit, battery, parked, dt, last } = world;
    const how = Array.from({ length: last + 1 }, () => new Uint8Array(n)); // 0 not reached, 1 waited, 2 + d moved
    const first = new Int32Array(n).fill(-1), charge = new Float32Array(n);
    explore(world, start, (i, k, e) => { first[i] = k; charge[i] = e; }, how);

    // The trip to one cell: the way there, then the safest way on until the rover is back in sunlight.
    function route(target) {
      const out = [], back = [];
      for (let k = first[target], i = target; ; ) {
        out.push({ k, i });
        if (k === 0) break;
        const a = how[k][i];
        if (a === 1) k -= 1; else { const [dc, dr] = SIDES[a - 2]; i -= dc + dr * size; k -= a < 6 ? 2 : 3; }
      }
      let k = first[target], i = target, e = charge[target];
      back.push({ k, i, e });
      while (k < last && gain(k)[i] < parked) {
        const [g0, g1, g2] = [gain(k), gain(k + 1), gain(k + 2)], options = [[k + 1, i, e + g0[i] - parked]];
        for (let d = 0; d < 8; d++) { const j = near[8 * i + d], t = k + (d < 4 ? 2 : 3); if (j >= 0 && t <= last) options.push([t, j, e + moveNet(g0, g1, g2, i, j, d)]); }
        let best = null, margin = -Infinity;
        for (const [t, j, left] of options) { const m = Math.min(left, battery) - need[t][j] * unit; if (need[t][j] !== NEVER && m > margin) { margin = m; best = [t, j, Math.min(left, battery)]; } }
        [k, i, e] = best;
        back.push({ k, i, e });
      }
      return { out: out.reverse(), back };
    }
    return { first, charge, route, dt, last, start };
  }
  return { NEVER, MAX_SLOPE, RESERVE, SOLAR, PARKED, drivingPower, stepHours, lightFrames, survey, problemAt, explore, plan };
})();
if (typeof module !== "undefined") module.exports = Rover;
