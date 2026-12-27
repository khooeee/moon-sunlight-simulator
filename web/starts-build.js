// Build step, run by moonlight/starts.py in Node.js: how much never-sunlit ground a rover can visit from every cell that is in sunlight when it leaves.
// Reads the settings and departure hours as JSON on stdin. Prints one line per departure: base64 of a Uint16 cell count per start.
global.Sim = require("./sim.js");
const Rover = require("./rover.js"), zlib = require("zlib");

const { size, step, rover, suns, speed, battery, days, departures } = JSON.parse(require("fs").readFileSync(0, "utf8"));
const bytes = (b64) => Uint8Array.from(Buffer.from(b64, "base64"));
const finish = (work) => { let s; do { s = work.next(); } while (!s.done); return s.value; };

const horizons = Uint8Array.from(zlib.inflateSync(bytes(rover.horizons)));
for (let i = 0; i < horizons.length; i++) if (i % rover.nAz) horizons[i] += horizons[i - 1];
const region = { size, step, nAz: rover.nAz, horizons, suns: new Float32Array(bytes(suns).buffer) };
const IN_SUN = 128; // of 255: at least half the Sun is showing on the rover's panels
const lit = bytes(rover.lit), open = bytes(rover.slopes).map((s) => (s / 8 <= Rover.MAX_SLOPE ? 1 : 0));

// Rule out every state too late to reach never-sunlit ground. It can't change a count, and it saves most of the work.
function trim({ need, near, last, open }) {
  const usable = (k, j) => k <= last && j >= 0 && need[k][j] !== Rover.NEVER;
  for (let k = last; k >= 0; k--) {
    for (let i = 0; i < open.length; i++) {
      if (!lit[i] || !usable(k, i) || usable(k + 1, i)) continue;
      let some = false;
      for (let d = 0; d < 8 && !some; d++) some = usable(k + (d < 4 ? 2 : 3), near[8 * i + d]);
      if (!some) need[k][i] = Rover.NEVER;
    }
  }
}

let frames = [], from = 0;
for (const hour of departures) { // in order, so hours already worked out for the last trip carry over
  const kept = frames.slice(hour - from);
  frames = kept.concat(finish(Rover.lightFrames(region, open, hour + kept.length, days * 24 + 1 - kept.length)));
  from = hour;
  const world = finish(Rover.survey({ size, stepMetres: step * 1000, open, frames, speed, battery, hours: days * 24 }));
  trim(world);
  const counts = new Uint16Array(size * size);
  for (let i = 0; i < counts.length; i++) {
    if (frames[0][i] < IN_SUN || Rover.problemAt(world, i)) continue; // it needs sun to have a full battery
    Rover.explore(world, i, (j) => { if (!lit[j]) counts[i]++; });
  }
  console.log(Buffer.from(counts.buffer).toString("base64"));
}
