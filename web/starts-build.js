// Build step, run by moonlight/starts.py in Node.js: how much never-sunlit ground a rover can visit from every cell.
// Reads the settings and departure hours as JSON on stdin. Prints one line per departure: base64 of a Uint16 cell count per start.
global.Sim = require("./sim.js");
const Rover = require("./rover.js"), zlib = require("zlib");

const { size, step, rover, suns, speed, battery, days, departures } = JSON.parse(require("fs").readFileSync(0, "utf8"));
const bytes = (b64) => Uint8Array.from(Buffer.from(b64, "base64"));
const finish = (work) => { let s; do { s = work.next(); } while (!s.done); return s.value; };

const horizons = Uint8Array.from(zlib.inflateSync(bytes(rover.horizons)));
for (let i = 0; i < horizons.length; i++) if (i % rover.nAz) horizons[i] += horizons[i - 1];
const region = { size, step, nAz: rover.nAz, horizons, suns: new Float32Array(bytes(suns).buffer) };
const lit = bytes(rover.lit), open = bytes(rover.slopes).map((s) => (s / 8 <= Rover.MAX_SLOPE ? 1 : 0));

for (const hour of departures) {
  const frames = finish(Rover.lightFrames(region, open, hour, days * 24 + 1));
  const world = finish(Rover.survey({ size, stepMetres: step * 1000, open, frames, speed, battery, hours: days * 24 }));
  const counts = new Uint16Array(size * size);
  for (let i = 0; i < counts.length; i++) {
    if (!lit[i] || Rover.problemAt(world, i)) continue; // nobody would land where the Sun never shines
    Rover.explore(world, i, (j) => { if (!lit[j]) counts[i]++; });
  }
  console.log(Buffer.from(counts.buffer).toString("base64"));
}
