// Ties the map, the charts and the controls together.
(async () => {
  const $ = (id) => document.getElementById(id);
  const raw = JSON.parse($("data").textContent);
  const bytes = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  const floats = (b64) => new Float32Array(bytes(b64).buffer);

  async function unpackHorizons({ horizons, nAz }) {
    const stream = new Blob([bytes(horizons)]).stream().pipeThrough(new DecompressionStream("deflate"));
    const out = new Uint8Array(await new Response(stream).arrayBuffer());
    for (let i = 0; i < out.length; i++) if (i % nAz) out[i] += out[i - 1]; // stored as differences
    return out;
  }
  const relief = new Image();
  relief.src = "data:image/png;base64," + raw.relief;
  const [horizons, roverHorizons] = await Promise.all([unpackHorizons(raw), unpackHorizons(raw.rover), relief.decode()]);
  const suns = floats(raw.suns), start = Date.parse(raw.start), hours = suns.length / 3;
  const map = MoonMap.create($("map"), { ...raw, horizons, yearly: bytes(raw.yearly), suns, relief });
  const spots = raw.spots.map((s) => ({ ...s, horizon: floats(s.horizon), offset: 0 }));

  const state = { mode: "light", hour: 0, spot: spots[0], fraction: null, dark: null, playing: false };
  let moveYear, moveSky;
  const date = (h) => { const d = new Date(start + h * 3600e3); return `${d.getUTCDate()} ${Charts.MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const stamp = (h) => `${date(h)}, ${String(new Date(start + h * 3600e3).getUTCHours()).padStart(2, "0")}:00 UTC`;
  const lit = bytes(raw.rover.lit);
  const rover = RoverPanel.create({
    size: raw.size, step: raw.step, suns, stamp, cellOf: map.cellOf, redraw: () => draw(),
    rover: { nAz: raw.rover.nAz, horizons: roverHorizons, slopes: bytes(raw.rover.slopes), lit },
  });
  const starts = StartsPanel.create({
    best: { ...raw.best, area: floats(raw.best.area), reached: bytes(raw.best.reached), when: bytes(raw.best.when) },
    lit, date, cellOf: map.cellOf, spotAt: map.spotAt, choose: (spot) => choose(spot),
    seeTrip(hour, { speed, battery, days }) {
      $("rover-speed").value = speed * 100; $("rover-battery").value = battery / 1000; $("rover-days").value = days;
      setMode("rover"); setHour(hour);
    },
  });
  const draw = () => map.draw({ ...state, rover: rover.layer(), starts: starts.layer });
  const percent = (v) => `${Math.round(100 * v)}%`;

  function showHour() {
    $("when").textContent = stamp(state.hour);
    $("time").value = state.hour;
    $("sun-now").textContent = `${percent(state.fraction[state.hour])} of the Sun is showing`;
    moveYear(state.hour); moveSky(state.hour);
    draw();
  }
  function replan() { if (state.mode === "rover") rover.update(state.spot, state.hour); }
  function setHour(h) { state.hour = Math.min(Math.max(h, 0), hours - 1); showHour(); replan(); }

  function showBattery() {
    const load = Math.max(Number($("load").value) || 0, 0), kwh = (ratio) => Math.round(Sim.storageHours(state.fraction, ratio) * load).toLocaleString();
    $("battery").textContent = `${kwh(0.25)} to ${kwh(4)} kWh`;
  }
  function showMonths() {
    const rows = Charts.MONTHS.map((name, m) => {
      const at = (month) => (Date.UTC(new Date(start).getUTCFullYear(), month, 1) - start) / 3600e3;
      const part = state.fraction.subarray(at(m), at(m + 1)), tr = document.createElement("tr");
      for (const text of [name, percent(part.reduce((a, b) => a + b, 0) / part.length), `${Sim.longestDark(part).hours} h`]) tr.appendChild(document.createElement("td")).textContent = text;
      return tr;
    });
    $("months").replaceChildren(...rows);
  }
  function choose(spot) {
    const s = (state.spot = spot), [lat, lon] = Sim.toLatLon(s.x, s.y);
    state.fraction = Sim.year(s.horizon, s.offset, s.nAz, s.x, s.y, suns);
    state.dark = Sim.longestDark(state.fraction);
    $("name").textContent = s.name || "Your spot";
    $("where").textContent = `${Math.abs(lat).toFixed(2)}° S, ${lon.toFixed(1)}° E. Terrain detail ${s.detail}.`;
    $("average").textContent = percent(state.fraction.reduce((a, b) => a + b, 0) / hours);
    $("darkness").textContent = `${state.dark.hours.toLocaleString()} hours`;
    for (const b of $("spots").children) b.setAttribute("aria-pressed", b.textContent === s.name);
    moveYear = Charts.year($("year"), $("tip"), { ...state, start, onPick: setHour });
    moveSky = Charts.skyline($("sky"), { spot: s, suns, hour: state.hour });
    starts.update(s); showBattery(); showMonths(); showHour(); replan();
  }
  function setMode(mode) {
    state.mode = mode;
    for (const m of ["light", "year", "rover", "starts"]) {
      $(`mode-${m}`).setAttribute("aria-pressed", m === mode);
      $(`key-${m}`).hidden = m !== mode;
    }
    draw(); replan();
  }
  function play(on) {
    state.playing = on;
    $("play").textContent = on ? "Pause" : "Play";
    if (on) { setMode("light"); requestAnimationFrame(tick); }
  }
  let last = 0;
  function tick(now) {
    if (!state.playing) return;
    if (now - last > 50) { last = now; setHour((state.hour + 4) % hours); } // about three days of Moon time a second
    requestAnimationFrame(tick);
  }

  for (const s of spots) {
    const b = $("spots").appendChild(document.createElement("button"));
    b.textContent = s.name; b.onclick = () => choose(s);
  }
  for (const ramp of document.querySelectorAll(".ramp")) ramp.style.background = `linear-gradient(90deg, ${MoonMap.RAMP.join(",")})`;
  $("time").max = hours - 1;
  $("time").oninput = (e) => { play(false); setHour(Number(e.target.value)); };
  $("map").onclick = (e) => choose(map.spotAt(map.cellAt(e)));
  $("mode-light").onclick = () => setMode("light");
  $("mode-year").onclick = () => { play(false); setMode("year"); };
  $("mode-rover").onclick = () => { play(false); setMode("rover"); };
  $("mode-starts").onclick = () => { play(false); setMode("starts"); };
  $("map").onpointermove = (e) => { if (state.mode === "rover") rover.hover(map.cellAt(e)); };
  $("map").onpointerleave = () => { if (state.mode === "rover") rover.hover(null); };
  for (const id of ["rover-speed", "rover-battery", "rover-days"]) $(id).oninput = replan;
  $("play").onclick = () => play(!state.playing);
  $("load").oninput = showBattery;
  $("go-dark").onclick = () => { play(false); setMode("light"); setHour(state.dark.begin + Math.floor(state.dark.hours / 2)); };
  choose(spots[0]); setMode("light");
  document.body.classList.add("ready");
})().catch((e) => { document.getElementById("loading").textContent = `Could not load the map: ${e.message}`; });
