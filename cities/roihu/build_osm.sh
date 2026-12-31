#!/bin/bash
# Step 1 for the OpenStreetMap cities: download the street networks and build the models.
# Needs internet, so run it on the Roihu login node (a few minutes, light load):
#   bash cities/roihu/build_osm.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
module purge
module load python-data 2>/dev/null || module load python 2>/dev/null || true
source "$ROOT/.venv/bin/activate"
python -m pip install -q osmnx
python cities/osm_city.py --all
python - <<'PY'
import sys; sys.path[:0] = ["cities", "src", "."]
import tntp
for c in tntp.OSM:
    m = tntp.build_city(c)
    s = m.stats
    print(f"{c:14s} junctions {s['street_nodes']:4d}  signalized {s['signalized']:4d}  links {s['links']:4d}  cells {s['cells']:5d}  zones {s['zones']:3d}  OD pairs {s['od_pairs_kept']}")
PY
echo "Models built. Next:  bash cities/roihu/submit_osm.sh"
