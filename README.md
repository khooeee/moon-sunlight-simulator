# Moon sunlight

Pick a spot near the Moon's south pole. See how much sunlight it gets, how long its worst darkness lasts, and how much battery a base there needs.

```bash
uv sync
./get_data.sh      # about 700 MB from NASA and MIT
uv run python -m moonlight --lat -89.78 --lon 203.8 --height 10 --load-kw 5
```

## See it on a map

```bash
uv run python -m moonlight.page     # about a minute; writes build/moon-sunlight.html
open build/moon-sunlight.html
```

The page plays the light moving across the 50 km around the pole through one year. Click a spot to see its sunlight, longest darkness, battery size and skyline. It is one file, about 7 MB, and works offline. Use `--year` and `--height` to change the year and panel height.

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
- [Wide-area LOLA terrain](https://imbrium.mit.edu/DATA/LOLA_GDR/POLAR/) and [JPL/NAIF orbit files](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/)
