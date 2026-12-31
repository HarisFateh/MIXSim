#!/bin/bash
#SBATCH --job-name=mixsim-osm
#SBATCH --account=project_2023069
#SBATCH --partition=small
#SBATCH --time=08:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4G
#SBATCH --array=0-31
#SBATCH --output=logs/%x_%A_%a.out
# Step 3: the 88 runs per OpenStreetMap city (E1-E5). Task k runs jobs k, k+32, k+64, ...
# Finished runs are skipped, so the array can simply be submitted again after a time-out.
set -euo pipefail
ROOT="${SLURM_SUBMIT_DIR}"
NTASK=32
module purge
module load python-data 2>/dev/null || module load python 2>/dev/null || true
source "$ROOT/.venv/bin/activate"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd "$ROOT"
python cities/calibrate.py --select
NJOBS=$(python cities/run_city.py --set osm --count)
python cities/run_city.py --set osm --job $(seq "${SLURM_ARRAY_TASK_ID}" "$NTASK" $((NJOBS - 1))) --out "$ROOT/cities/results"
