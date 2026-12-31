#!/bin/bash
#SBATCH --job-name=mixsim-calib
#SBATCH --account=project_2023069
#SBATCH --partition=small
#SBATCH --time=06:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4G
#SBATCH --array=0-11
#SBATCH --output=logs/%x_%A_%a.out
# Step 2: demand calibration of the OpenStreetMap cities (11 demand levels per city, MP, 0 % CAV).
set -euo pipefail
ROOT="${SLURM_SUBMIT_DIR}"
module purge
module load python-data 2>/dev/null || module load python 2>/dev/null || true
source "$ROOT/.venv/bin/activate"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python "$ROOT/cities/calibrate.py" --task "${SLURM_ARRAY_TASK_ID}" --ntask 12
