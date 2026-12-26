#!/bin/bash
# Download the terrain, sunlight map and orbit files (about 700 MB). Usage: ./get_data.sh [folder]
set -euo pipefail
dir="${1:-$(dirname "$0")/data}"; mkdir -p "$dir"; cd "$dir"
get() { [ -s "$1" ] || { curl -sfL --retry 3 -o "$1.part" "${@:3}" "$2" && mv "$1.part" "$1"; }; }
pgda=https://pgda.gsfc.nasa.gov/data; naif=https://naif.jpl.nasa.gov/pub/naif/generic_kernels
lola=https://imbrium.mit.edu/DATA/LOLA_GDR/POLAR/FLOAT_IMG
pids=()
get site01_5m.tif $pgda/LOLA_5mpp/Site01/Site01_final_adj_5mpp_surf.tif & pids+=($!)
get site04_5m.tif $pgda/LOLA_5mpp/Site04/Site04_final_adj_5mpp_surf.tif & pids+=($!)
get nasa_avgvisib_85s_60m.tif $pgda/MoonIllumination/AVGVISIB_85S_060M_201608.TIF & pids+=($!)
get ldem_75s_240m.img $lola/LDEM_75S_240M_FLOAT.IMG & pids+=($!)
get ldem_80s_80m.img $lola/LDEM_80S_80M_FLOAT.IMG & pids+=($!)
for k in spk/planets/de440s.bsp pck/moon_pa_de440_200625.bpc fk/satellites/moon_de440_250416.tf lsk/naif0012.tls pck/pck00011.tpc; do
  get "$(basename $k)" $naif/$k & pids+=($!)
done
# The full 60 m grid is 930 MB (15248 x 15248 float32). Fetch only its middle 5200 rows, then crop the columns.
if [ ! -s ldem_60m_center.img ]; then
  row=$((15248 * 4)); first=5024; rows=5200; parts=5
  for i in $(seq 0 $((parts - 1))); do
    get rows$i $lola/LDEM_75S_60M_FLOAT.IMG -r $(((first + i * rows / parts) * row))-$(((first + (i + 1) * rows / parts) * row - 1)) & pids+=($!)
  done
fi
for p in "${pids[@]}"; do wait "$p"; done
if [ ! -s ldem_60m_center.img ]; then
  cat rows0 rows1 rows2 rows3 rows4 | python3 -c '
import sys
row = 15248 * 4
for _ in range(5200):
    sys.stdout.buffer.write(sys.stdin.buffer.read(row)[5024 * 4 : 10224 * 4])' > center.part
  mv center.part ldem_60m_center.img; rm rows[0-4]
fi
