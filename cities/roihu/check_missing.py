#!/usr/bin/env python3
"""List array indices whose result file is missing, ready to resubmit with --array=<list>."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import experiments as X
res = HERE / "results"
missing = [j["id"] for j in X.jobs() if not (res / j["city"] / f"{X.job_name(j)}.json").exists()]
print(f"{len(X.jobs()) - len(missing)} of {len(X.jobs())} runs present")
if missing:
    print("missing array indices:", ",".join(map(str, missing)))
    print("resubmit with:  sbatch --array=" + ",".join(map(str, missing)) + " cities/roihu/run_array.sbatch")
