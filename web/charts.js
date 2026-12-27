// Two charts for the chosen spot: its year of sunlight, and the view of the horizon with the Sun.
const Charts = (() => {
  const NS = "http://www.w3.org/2000/svg", W = 640, L = 44, R = 12;
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  function el(parent, tag, attrs, text) {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    if (text !== undefined) node.textContent = text;
    parent.appendChild(node);
    return node;
  }
  const path = (points) => "M" + points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join("L");

  function frame(svg, height, ticks, y, format) {
    svg.replaceChildren();
    svg.setAttribute("viewBox", `0 0 ${W} ${height}`);
    for (const t of ticks) {
      el(svg, "line", { x1: L, x2: W - R, y1: y(t), y2: y(t), class: "grid" });
      el(svg, "text", { x: L - 6, y: y(t) + 4, "text-anchor": "end" }, format(t));
    }
  }

  // Daily average sunlight. Calls onPick(hour) when a day is clicked.
  function year(svg, tip, { fraction, dark, start, hour, onPick }) {
    const H = 180, T = 22, B = 24, days = Math.floor(fraction.length / 24);
    const x = (h) => L + (h / fraction.length) * (W - L - R), y = (v) => T + (1 - v) * (H - T - B);
    const daily = Array.from({ length: days }, (_, d) => fraction.subarray(24 * d, 24 * d + 24).reduce((a, b) => a + b, 0) / 24);
    const date = (h) => new Date(start + h * 3600e3);
    frame(svg, H, [0, 0.5, 1], y, (v) => `${v * 100}%`);
    MONTHS.forEach((m, i) => {
      const at = (Date.UTC(new Date(start).getUTCFullYear(), i, 15) - start) / 3600e3;
      el(svg, "text", { x: x(at), y: H - 6, "text-anchor": "middle" }, m);
    });
    if (dark.hours) {
      const left = x(dark.begin), right = x(dark.begin + dark.hours), late = left > W * 0.6;
      el(svg, "rect", { x: left, y: T, width: Math.max(right - left, 2), height: H - T - B, class: "dark" });
      el(svg, "text", { x: late ? right : left, y: T - 7, "text-anchor": late ? "end" : "start", class: "strong" }, `Longest darkness: ${dark.hours.toLocaleString()} h`);
    }
    const points = daily.map((v, d) => [x(24 * d + 12), y(v)]);
    el(svg, "path", { d: `${path(points)}L${x(24 * days - 12)},${y(0)}L${x(12)},${y(0)}Z`, class: "area" });
    el(svg, "path", { d: path(points), class: "line" });
    const now = el(svg, "line", { y1: T, y2: H - B, class: "now" });
    const cross = el(svg, "line", { y1: T, y2: H - B, class: "cross", visibility: "hidden" });
    const hit = el(svg, "rect", { x: L, y: 0, width: W - L - R, height: H, fill: "transparent", style: "cursor:pointer" });
    const dayAt = (e) => {
      const box = svg.getBoundingClientRect(), at = (((e.clientX - box.left) / box.width) * W - L) / (W - L - R);
      return Math.min(Math.max(Math.floor(at * days), 0), days - 1);
    };
    hit.onpointermove = (e) => {
      const d = dayAt(e), cx = x(24 * d + 12);
      cross.setAttribute("x1", cx); cross.setAttribute("x2", cx); cross.setAttribute("visibility", "visible");
      const value = document.createElement("strong");
      value.textContent = `${Math.round(100 * daily[d])}%`;
      tip.replaceChildren(value, ` sunlight, ${date(24 * d).getUTCDate()} ${MONTHS[date(24 * d).getUTCMonth()]}`);
      tip.style.left = `${(cx / W) * 100}%`; tip.hidden = false;
    };
    hit.onpointerleave = () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); };
    hit.onclick = (e) => onPick(24 * dayAt(e));
    const setHour = (h) => { now.setAttribute("x1", x(h)); now.setAttribute("x2", x(h)); };
    setHour(hour);
    return setHour;
  }

  // The skyline in every direction, about 3 degrees above and below level, with the Sun and its path this lunar day.
  function skyline(svg, { spot, suns, hour }) {
    const H = 170, T = 10, B = 24, a = Sim.axes(spot.x, spot.y), deg = 180 / Math.PI;
    const x = (az) => L + (az / 360) * (W - L - R), y = (d) => T + ((3 - Math.min(Math.max(d, -3), 3)) / 6) * (H - T - B);
    frame(svg, H, [-3, 0, 3], y, (v) => `${v}°`);
    [["N", 0], ["E", 90], ["S", 180], ["W", 270], ["N", 360]].forEach(([name, az]) => el(svg, "text", { x: x(az), y: H - 6, "text-anchor": "middle" }, name));
    const track = el(svg, "path", { class: "track" }), sun = el(svg, "circle", { r: 5, class: "sun" });
    const ground = [];
    for (let i = 0; i <= spot.nAz; i++) ground.push([x((i / spot.nAz) * 360), y(Sim.decode(spot.horizon[spot.offset + (i % spot.nAz)]) * deg)]);
    el(svg, "path", { d: `${path(ground)}L${x(360)},${y(-3)}L${x(0)},${y(-3)}Z`, class: "ground" });
    svg.appendChild(sun); // in front, so it stays findable when hidden; the readout says how much shows
    const at = (h) => { const [az, e] = Sim.sunAngles(a, suns[3 * h], suns[3 * h + 1], suns[3 * h + 2]); return [az * deg, e * deg]; };
    const setHour = (h) => {
      const last = suns.length / 3 - 1, points = [];
      for (let k = h - 354; k <= h + 354; k += 6) if (k >= 0 && k <= last) points.push(at(k));
      points.sort((p, q) => p[0] - q[0]);
      track.setAttribute("d", path(points.map(([az, e]) => [x(az), y(e)])));
      const [az, e] = at(h);
      sun.setAttribute("cx", x(az)); sun.setAttribute("cy", y(e));
    };
    setHour(hour);
    return setHour;
  }
  return { year, skyline, MONTHS };
})();
