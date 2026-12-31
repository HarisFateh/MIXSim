#!/bin/bash
# One-time setup on Roihu: a Python virtual environment with MIXSim installed.
# Run from the unpacked package folder:  bash cities/roihu/setup_env.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
module purge
module load python-data 2>/dev/null || module load python 2>/dev/null || true
python3 -m venv "$ROOT/.venv"
source "$ROOT/.venv/bin/activate"
python -m pip install --upgrade pip
python -m pip install -e "$ROOT" pandas matplotlib tabulate
python -c "import mixsim, numpy, pandas; print('MIXSim', mixsim.__version__, 'ready')"
