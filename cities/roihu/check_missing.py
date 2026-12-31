#!/usr/bin/env python3
"""List array indices whose result file is missing, ready to resubmit with --array=<list>."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import experiments as X
res = HERE / "results"
which = sys.argv[1] if len(sys.argv) > 1 else "berlin"
J = X.jobs(which)
missing = [j["id"] for j in J if not (res / j["city"] / f"{X.job_name(j)}.json").exists()]
print(f"{len(J) - len(missing)} of {len(J)} runs present ({which})")
if missing:
    print("missing array indices:", ",".join(map(str, missing)))
    print("simply resubmit:  sbatch cities/roihu/run_array.sbatch  (finished runs are skipped)")
