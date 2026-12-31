#!/bin/bash
# After the array has finished: check for missing runs, build tables/figures, zip to the home folder.
# Run from the package root:  bash cities/roihu/collect.sh [berlin|osm|all]   (default: all)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
module purge
module load python-data 2>/dev/null || module load python 2>/dev/null || true
source "$ROOT/.venv/bin/activate"
SET="${1:-all}"
python cities/roihu/check_missing.py "$SET"
python cities/analyze.py --results cities/results --out cities/analysis
STAMP=$(date +%Y%m%d_%H%M)
OUT_DIR="${OUT_DIR:-/users/harism}"
ZIP="$OUT_DIR/mixsim_cities_${SET}_results_${STAMP}.zip"
zip -qr "$ZIP" cities/results cities/analysis logs $( [ -d cities/calibration ] && echo cities/calibration cities/base_scales.json ) $(ls -d cities/data/OSM-* 2>/dev/null)
echo "results written to $ZIP"
