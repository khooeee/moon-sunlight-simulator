# Moon sunlight simulator

Check command: `uv run pytest` (needs no downloaded data).

## Code map

- `moonlight/__main__.py`: the command-line report
- `moonlight/terrain.py`, `layers.py`: load height grids; choose which to use around a spot
- `moonlight/geometry.py`: map points, latitude/longitude, local directions
- `moonlight/horizon.py`: terrain height angle in every direction
- `moonlight/sun.py`, `illumination.py`: Sun position; share of its disk showing
- `moonlight/storage.py`: battery size and longest darkness
- `moonlight/page.py`, `region.py`, `relief.py`, `slope.py`: build the map page; horizons for every map cell; shaded terrain picture; steepness
- `moonlight/starts.py`, `top_spots.py`: score every cell as a rover starting spot by running `web/starts-build.js` in Node.js during the page build; pick the best ones that don't depend on the dates tried; `web/starts-panel.js` shows the result
- `web/`: the page itself. `sim.js` repeats the Python sunlight model, so change both together (`tests/test_page_model.py` compares them; needs Node.js). `rover.js` works out the rover range and `rover-panel.js` shows it; `tests/test_rover.py` checks it against trying every trip
- `publish.sh`: puts the built page online through GitHub Pages; run it after a merged change to the page
- `experiments/`: comparisons with published results; each writes to stdout, saved in `results/`

Heights are metres above a 1,737.4 km sphere. LOLA `.img` files are in km and converted on load.
