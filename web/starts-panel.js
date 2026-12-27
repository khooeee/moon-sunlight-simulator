// The "Best starting spots" view: how much never-sunlit ground a slow rover can visit from each place, averaged over the year.
const StartsPanel = (() => {
  const $ = (id) => document.getElementById(id);

  // `best` holds, per cell: average km², how many departures reach any such ground, and the best departure.
  function create({ best, lit, date, cellOf, spotAt, choose, seeTrip }) {
    const top = best.area.reduce((a, b) => Math.max(a, b), 0);
    let chosen = 0;
    best.spots.forEach((cell, n) => {
      const b = $("starts-list").appendChild(document.createElement("button"));
      b.textContent = `${n + 1}: ${best.area[cell].toFixed(1)} km²`;
      b.onclick = () => choose({ ...spotAt(cell), name: `Starting spot ${n + 1}` });
    });
    $("starts-top").textContent = `${top.toFixed(1)} km²`;
    $("starts-trip").onclick = () => seeTrip(best.departures[best.when[chosen]], best);

    return {
      update(spot) {
        chosen = cellOf(spot);
        const reached = best.reached[chosen];
        $("starts-here").textContent = !lit[chosen]
          ? "The Sun never reaches this spot, so it isn't counted as a place to start."
          : reached
            ? `This spot: ${best.area[chosen].toFixed(2)} km² on average. It works on ${reached} of ${best.departures.length} departure dates. The best is ${date(best.departures[best.when[chosen]])}.`
            : "This spot doesn't work on any of the dates. Either it is in shadow when the rover would leave, or the rover can't reach this ground and get back to sunlight.";
        $("starts-trip").hidden = !reached;
        best.spots.forEach((cell, n) => $("starts-list").children[n].setAttribute("aria-pressed", cell === chosen));
      },
      layer: { area: best.area, top, spots: best.spots, lit },
    };
  }
  return { create };
})();
