# Moon sunlight

Check command: `uv run pytest` (needs no downloaded data).

## Code map

- `moonlight/__main__.py`: the command-line report
- `moonlight/terrain.py`, `layers.py`: load height grids; choose which to use around a spot
- `moonlight/geometry.py`: map points, latitude/longitude, local directions
- `moonlight/horizon.py`: terrain height angle in every direction
- `moonlight/sun.py`, `illumination.py`: Sun position; share of its disk showing
- `moonlight/storage.py`: battery size and longest darkness
- `experiments/`: comparisons with published results; each writes to stdout, saved in `results/`

Heights are metres above a 1,737.4 km sphere. LOLA `.img` files are in km and converted on load.
