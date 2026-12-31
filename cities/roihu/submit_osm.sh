#!/bin/bash
# Submits the calibration and, when it has finished, the experiments of the OpenStreetMap cities.
#   bash cities/roihu/submit_osm.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
mkdir -p logs
CAL=$(sbatch --parsable cities/roihu/calibrate.sbatch)
EXP=$(sbatch --parsable --dependency=afterany:${CAL} cities/roihu/run_osm_array.sbatch)
echo "calibration array: ${CAL}"
echo "experiment array:  ${EXP} (starts when the calibration has finished)"
echo "follow with:  squeue --me"
