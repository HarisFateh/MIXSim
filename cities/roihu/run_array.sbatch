#!/bin/bash
#SBATCH --job-name=mixsim-cities
#SBATCH --account=project_2023069
#SBATCH --partition=small
#SBATCH --time=06:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4G
#SBATCH --array=0-43
#SBATCH --output=logs/%x_%A_%a.out
# 44 array tasks, each runs every 44th of the 352 runs (task k: runs k, k+44, k+88, ...),
# so heavy and light runs are mixed in every task. Finished runs are skipped on resubmission.
# Submit from the package root:  sbatch cities/roihu/run_array.sbatch
set -euo pipefail
ROOT="${SLURM_SUBMIT_DIR}"
NTASK=44
NJOBS=352
module purge
module load python-data 2>/dev/null || module load python 2>/dev/null || true
source "$ROOT/.venv/bin/activate"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python "$ROOT/cities/run_city.py" --job $(seq "${SLURM_ARRAY_TASK_ID}" "$NTASK" $((NJOBS - 1))) --out "$ROOT/cities/results"
