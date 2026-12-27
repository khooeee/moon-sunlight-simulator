# Moon sunlight simulator

Pick a spot near the Moon's south pole. See how much sunlight it gets, how long its worst darkness lasts, and how much battery a base there needs.

**[Try the map in your browser](https://khooeee.github.io/moon-sunlight-simulator/)** (about 8 MB to load)

![The map page: sunlight and shadow around the Moon's south pole on 21 January 2027, with a year of sunlight and the skyline at Shackleton's rim](docs/screenshot.png)

```bash
uv sync
./get_data.sh      # about 700 MB from NASA and MIT
uv run python -m moonlight --lat -89.78 --lon 203.8 --height 10 --load-kw 5
```

## See it on a map

```bash
uv run python -m moonlight.page     # needs Node.js, takes about two minutes; writes build/moon-sunlight-simulator.html
open build/moon-sunlight-simulator.html
```

The page plays the light moving across the 50 km around the pole through one year. Click a spot to see its sunlight, longest darkness, battery size and skyline. It is one file, about 11 MB, and works offline. `./publish.sh` replaces the online copy with it. Use `--year` and `--height` to change the year and panel height.

### Rover range

Shows everywhere a solar rover can go from a spot and still get back to sunlight before its battery runs low. Set its speed, battery and trip length, then point at a place to see the trip.

- The trip must end in sunlight, though not where it began, and the battery never drops below 20%.
- It tracks how shadows move during the trip, using 250 m cells and hourly sunlight.
- Defaults follow NASA's VIPER rover: 5.4 kWh battery, 450 W solar, 10 cm/s, slopes up to 15 degrees. Power use (220 W driving, 80 W parked) follows a University of Toronto study. VIPER was planned to average about 1 cm/s with stops, which cuts the range a lot.
- It leaves out hills costing extra power, wheel slip, cold, boulders and radio contact with Earth. A cell counts as lit or dark as a whole, from its centre.

### Best starting spots

Colours the map by how much ground that never gets sun a slow rover could visit from each place. That ground is where ice is most likely, though reaching it doesn't mean ice is there.

- Each score is an average over 120 departure dates, 3 days apart through the year. A trip lasts 7 days at 1 cm/s, the average pace planned for VIPER, and must end in sunlight.
- A date only counts if at least half the Sun is showing at the start, because the rover leaves with a full battery.
- Only places that stay among the best when the year's months are reshuffled at random are marked. In 2027 that leaves two, near 89.4 S, 15 E and 89.5 S, 205 E. Their scores are too close to say which is better.
- The map stops 25 km from the pole each way, so spots within about 6 km of its edge may score too low.
- It has the same limits as Rover range. It is a way to compare places, not a landing-site study.

This is a known kind of problem, not a new one. Earlier work includes Otten et al. 2015 (Carnegie Mellon) on routes that follow the sunlight, and Lamarre et al. 2023 and 2024 (Toronto), who also plan for breakdowns.

## How it works

1. Look out from the spot in 1,440 directions and find how high the terrain stands in each, out to 450 km.
2. Get the Sun's position every hour from JPL's orbit files.
3. Work out how much of the Sun's disk clears the terrain.
4. Run a battery through that sunlight and find the smallest one that never empties.

## Does it match published work?

| Check | Result |
|---|---|
| NASA's 18.6-year sunlight map, 1,000 random spots | Matches: typical gap 0.3 points, correlation 0.995 |
| Same map, 500 of the brightest spots | Close: typical gap 1.7 points, 95% within 8 |
| Barker et al. 2021, seven ridge spots, panels 5 m up | Consistent: 1 to 4 points sunnier than their 1-in-100 pessimistic case |
| Fincannon 2007, Shackleton rim | Does not match on the real rim. Matches if the site is lifted to the paper's height |
| Fincannon 2008, best Shackleton cell | Does not match: ours is darker (45% light against 57%). Cause not confirmed |

The 2007 paper found 71 to 76% light on the worst lunar day. Its radar map put the rim at about 1.9 km; today's laser map says 1.74 km. On the real rim we get 34% at ground level and 56% with panels 10 m up. Lifting the site to 1.9 km gives 70%, with storage hours close to the paper's.

Outputs are in `results/`. Rerun one with `uv run python experiments/<name>.py`.

## Limits

- The Sun is evenly bright (no limb darkening), and Earth eclipses are left out.
- Terrain finer than 5 m is missing. Near the ground that matters a lot, so trust panel heights of 5 m or more.
- The battery rule comes from the 2007 paper. It treats partial sunlight as a drain and ignores losses, so real batteries need a margin.
- 5 m terrain covers only the Shackleton rim and the connecting ridge. Elsewhere it is 60 m, and spots north of about 85.2 S are refused.

## Sources

- [Fincannon 2007](https://ntrs.nasa.gov/citations/20070034951) and [2008](https://ntrs.nasa.gov/citations/20080045536)
- [NASA sunlight maps](https://pgda.gsfc.nasa.gov/products/69), Mazarico et al. 2011
- [5 m terrain](https://pgda.gsfc.nasa.gov/products/78), Barker et al. 2021
- Rover figures: [VIPER briefing 2025](https://assets.science.nasa.gov/content/dam/science/psd/lunar-science/documents/2025-02-13_VIPER_Updated_Technical_Briefing_Presentation-Shared.pdf), [VIPER planning 2022](https://ntrs.nasa.gov/citations/20220008301), [Lamarre et al. 2023](https://arxiv.org/abs/2307.16786)
- Rover planning: [Otten et al. 2015](https://www.ri.cmu.edu/app/uploads/2018/01/ICRA2015_Otten_3109.pdf), [Lamarre et al. 2024](https://arxiv.org/abs/2401.08558)
- [Wide-area LOLA terrain](https://imbrium.mit.edu/DATA/LOLA_GDR/POLAR/) and [JPL/NAIF orbit files](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/)

## License

[MIT](LICENSE). The NASA, MIT and JPL data that `get_data.sh` downloads is not part of this repo and keeps its own terms.
