// The Moon map: terrain picture with the light at one hour, the whole year's sunlight, a rover's range, or its best starts on top.
const MoonMap = (() => {
  // One blue ramp, dark for little sunlight and pale for a lot, so bright spots stand out on dark ground.
  const RAMP = ["#0e3d7e", "#1757ac", "#2370cd", "#338ced", "#6aabf1", "#9dc8f7", "#cce3fd"];
  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const STOPS = RAMP.map(rgb);

  function rampColor(share) {
    const p = Math.min(Math.max(share, 0), 1) * (STOPS.length - 1), i = Math.min(Math.floor(p), STOPS.length - 2);
    return STOPS[i].map((c, k) => c + (STOPS[i + 1][k] - c) * (p - i));
  }

  function create(canvas, data) {
    const { size, step, nAz, horizons, yearly, suns, relief } = data;
    const ctx = canvas.getContext("2d"), span = size * step;
    const layer = new OffscreenCanvas(size, size), lctx = layer.getContext("2d"), image = lctx.createImageData(size, size), px = image.data;
    const cellAxes = [];
    for (let i = 0; i < size * size; i++) cellAxes.push(Sim.axes(...centre(i)));

    function centre(i) {
      return [((i % size) + 0.5 - size / 2) * step, (size / 2 - Math.floor(i / size) - 0.5) * step];
    }
    const toPixel = (x, y) => [((x + span / 2) / span) * canvas.width, ((span / 2 - y) / span) * canvas.height];

    function paintLight(hour) {
      const [sx, sy, sz] = suns.subarray(3 * hour, 3 * hour + 3);
      for (let i = 0; i < size * size; i++) {
        const [az, el, radius] = Sim.sunAngles(cellAxes[i], sx, sy, sz);
        const f = Sim.sunFraction(horizons, i * nAz, nAz, az, el, radius, 3);
        px[4 * i] = 255 * f; px[4 * i + 1] = 214 * f; px[4 * i + 2] = 130 * f; // dark shade to a warm tint
        px[4 * i + 3] = 215 - 125 * f;
      }
    }
    function paintYear() {
      for (let i = 0; i < size * size; i++) px.set([...rampColor(yearly[i] / 255), 190], 4 * i);
    }

    // Blue: the rover can go there and back. Green: the same, on ground that never gets sun. Everything else is dimmed.
    function paintRange({ range, lit }) {
      for (let i = 0; i < size * size; i++) px.set(!range || range.first[i] < 0 ? [0, 0, 0, 120] : lit[i] ? [51, 140, 237, 120] : [0, 168, 136, 170], 4 * i);
    }
    // Paler blue: more never-sunlit ground within reach. Green: that ground itself.
    function paintStarts({ area, top, lit }) {
      for (let i = 0; i < size * size; i++) px.set(!lit[i] ? [0, 168, 136, 110] : area[i] ? [...rampColor(area[i] / top), 200] : [0, 0, 0, 120], 4 * i);
    }
    function drawTrip({ out, back }) {
      const u = canvas.width / 700;
      const line = (steps, dash, width, color) => {
        ctx.beginPath(); steps.forEach(({ i }, n) => ctx[n ? "lineTo" : "moveTo"](...toPixel(...centre(i))));
        ctx.setLineDash(dash.map((d) => d * u)); ctx.lineWidth = width * u; ctx.strokeStyle = color; ctx.lineJoin = "round"; ctx.stroke(); ctx.setLineDash([]);
      };
      for (const [width, color] of [[5, "rgba(0,0,0,.6)"], [2, "#fff"]]) { line(out, [], width, color); line(back, [6, 4], width, color); }
      dot(...toPixel(...centre(back[0].i)), 5, "#fff", "#191919", "Turning point");
    }

    function dot(cx, cy, radius, color, ring, label) {
      const u = canvas.width / 700;
      ctx.beginPath(); ctx.arc(cx, cy, radius * u, 0, 2 * Math.PI);
      ctx.fillStyle = color; ctx.fill(); ctx.lineWidth = 2 * u; ctx.strokeStyle = ring; ctx.stroke();
      if (!label) return;
      ctx.font = `600 ${13 * u}px system-ui, sans-serif`;
      const flip = cx > canvas.width * 0.7, dx = (flip ? -1 : 1) * (radius + 6) * u;
      ctx.textAlign = flip ? "right" : "left";
      ctx.lineWidth = 4 * u; ctx.strokeStyle = "rgba(0,0,0,.75)"; ctx.fillStyle = "#fff";
      ctx.strokeText(label, cx + dx, cy + 4 * u);
      ctx.fillText(label, cx + dx, cy + 4 * u);
    }

    // The Sun sits just off the map, in the direction the light comes from.
    function drawSun(hour) {
      const sx = suns[3 * hour], sy = suns[3 * hour + 1], n = Math.hypot(sx, sy), mid = canvas.width / 2;
      const r = mid * 0.93; // longitude 0 is up and 90 E is right, so map x follows the Sun's y
      dot(mid + (sy / n) * r, mid - (sx / n) * r, 10, "#fff6df", "#191919", "Sun");
    }

    function draw({ mode, hour, spot, rover, starts }) {
      if (mode === "year") paintYear(); else if (mode === "rover") paintRange(rover); else if (mode === "starts") paintStarts(starts); else paintLight(hour);
      lctx.putImageData(image, 0, 0);
      ctx.imageSmoothingEnabled = true;
      ctx.drawImage(relief, 0, 0, canvas.width, canvas.height);
      ctx.drawImage(layer, 0, 0, canvas.width, canvas.height);
      if (mode === "light") drawSun(hour);
      if (mode === "rover" && rover.trip) drawTrip(rover.trip);
      if (mode === "starts") starts.spots.forEach((cell, n) => dot(...toPixel(...centre(cell)), 4, "#fff", "#191919", String(n + 1)));
      dot(...toPixel(spot.x, spot.y), 6, "#e76624", "#fff", spot.name);
    }

    const clampCell = (v) => Math.min(Math.max(Math.floor(v), 0), size - 1);
    function cellAt(event) {
      const box = canvas.getBoundingClientRect();
      return clampCell(((event.clientY - box.top) / box.height) * size) * size + clampCell(((event.clientX - box.left) / box.width) * size);
    }
    const cellOf = ({ x, y }) => clampCell(size / 2 - y / step) * size + clampCell(x / step + size / 2);
    function spotAt(i) {
      const [x, y] = centre(i);
      return { x, y, horizon: horizons, offset: i * nAz, nAz, detail: "60 m" };
    }
    return { draw, cellAt, cellOf, spotAt };
  }
  return { create, RAMP };
})();
