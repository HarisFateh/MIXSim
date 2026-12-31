#!/bin/bash
#SBATCH --job-name=mixsim-cities
#SBATCH --account=project_2023148
#SBATCH --partition=small
#SBATCH --time=02:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4G
#SBATCH --array=0-351%120
#SBATCH --output=logs/%x_%A_%a.out
# One array task = one MIXSim run (352 runs in total, see cities/experiments.py).
# Submit from the package root:  sbatch cities/roihu/run_array.sbatch
set -euo pipefail
ROOT="${SLURM_SUBMIT_DIR}"
module purge
module load python-data 2>/dev/null || module load python 2>/dev/null || true
source "$ROOT/.venv/bin/activate"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python "$ROOT/cities/run_city.py" --array-task "${SLURM_ARRAY_TASK_ID}" --per-task 1 --out "$ROOT/cities/results"
