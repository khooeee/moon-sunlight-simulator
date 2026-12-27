// The "Rover range" view: its settings, the calculation, and the trip shown under the pointer.
const RoverPanel = (() => {
  const $ = (id) => document.getElementById(id);
  const PROBLEMS = {
    steep: "This spot is too steep for the rover. Click somewhere flatter.",
    dark: "A rover starting here now would run out of power before it got back to sunlight. Try another date or spot.",
    late: "This trip runs past the end of the year. Pick an earlier date.",
  };

  // `rover` holds skylines at panel height, which cells are gentle enough, and which ever get sun. `redraw` repaints the map.
  function create({ size, step, suns, rover, stamp, redraw }) {
    const open = rover.slopes.map((s) => (s / 8 <= Rover.MAX_SLOPE ? 1 : 0)), hours = suns.length / 3;
    let run = 0, timer, range = null, trip = null, startHour = 0, routes = new Map();

    const cellOf = (spot) => {
      const clamp = (v) => Math.min(Math.max(Math.floor(v), 0), size - 1);
      return clamp(size / 2 - spot.y / step) * size + clamp(spot.x / step + size / 2);
    };
    const km = (i) => Math.hypot((i % size) - (range.start % size), Math.floor(i / size) - Math.floor(range.start / size)) * step;
    const number = (id, low, high) => Math.min(Math.max(Number($(id).value) || low, low), high);
    const say = (big, small = "") => { $("rover-big").textContent = big; $("rover-small").textContent = small; };

    function tripTo(i) {
      if (!routes.has(i)) routes.set(i, range.route(i));
      return routes.get(i);
    }
    function describe(i) {
      const { back } = tripTo(i), arrive = range.first[i] * range.dt, dark = (back.at(-1).k - back[0].k) * range.dt;
      const then = dark ? `Back in sunlight ${Math.ceil(dark)} hours later.` : "It is in sunlight when it arrives.";
      return `${km(i).toFixed(1)} km away. Arrives ${stamp(startHour + Math.floor(arrive))} with ${Math.round((100 * range.charge[i]) / range.battery)}% battery. ${then}`;
    }
    function show(i) { trip = tripTo(i); $("rover-trip").textContent = describe(i); redraw(); }

    async function calculate(spot, hour) {
      const id = ++run, days = number("rover-days", 1, 14), battery = number("rover-battery", 1, 100) * 1000, speed = number("rover-speed", 1, 20) / 100;
      const start = cellOf(spot);
      range = trip = null; routes = new Map(); startHour = hour;
      $("rover-trip").textContent = "";
      if (!open[start]) { say(PROBLEMS.steep); return redraw(); }
      if (hour + days * 24 + 1 > hours) { say(PROBLEMS.late); return redraw(); }
      say("Working it out…"); redraw();
      const work = (function* () {
        const frames = yield* Rover.lightFrames({ size, step, nAz: rover.nAz, horizons: rover.horizons, suns }, open, hour, days * 24 + 1);
        return yield* Rover.plan({ size, stepMetres: step * 1000, open, frames, start, speed, battery, hours: days * 24 });
      })();
      for (;;) {
        const until = performance.now() + 30;
        let s;
        do s = work.next(); while (!s.done && performance.now() < until);
        if (s.done) { finish(s.value, battery); return; }
        await new Promise((go) => setTimeout(go));
        if (id !== run) return; // the settings changed, so a newer calculation has taken over
      }
    }
    function finish(result, battery) {
      if (result.problem) { say(PROBLEMS[result.problem]); return redraw(); }
      range = { ...result, battery };
      let far = range.start, count = 0, never = 0;
      range.first.forEach((k, i) => { if (k >= 0) { count++; if (!rover.lit[i]) never++; if (km(i) > km(far)) far = i; } });
      const area = (cells) => `${Math.round(cells * step * step).toLocaleString()} km²`;
      say(`${km(far).toFixed(1)} km`, `is the farthest it can go and still get back to sunlight. It can visit ${area(count)}, including ${area(never)} that gets no sun all year.`);
      range.far = far;
      show(far);
    }

    return {
      update(spot, hour) { clearTimeout(timer); run++; timer = setTimeout(() => calculate(spot, hour), 250); },
      hover(i) { if (range) show(i !== null && range.first[i] >= 0 ? i : range.far); },
      layer: () => ({ range, trip, lit: rover.lit }),
      cellOf,
    };
  }
  return { create };
})();
