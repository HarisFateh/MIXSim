"""E13: rerun the manuscript grid studies (CAV penetration, CAV time gap, controller
comparison) with the cyclic Max Pressure controller of the revised paper, plus the
no-lost-time controller baseline at 0-100 % CAV.

Outputs: out/main_studies/<study>/summary.csv, out/e13_baseline.csv
"""
import functools
import importlib
import sys
from multiprocessing import Pool
import pandas as pd
from rev_common import ROOT, make_grid, measure
import studies.common as C

import rev_common as R
from mixsim import CyclicMaxPressureController


def _cyclic_mp(*, lost_time_s=0.0, use_class_weights=True, class_weights=None, **_ignored):
    """Max Pressure of the manuscript = cyclic-phase Max Pressure (Le et al., 2015),
    cycle 60 s as FT and DPFT; service rates equal (capacity weighting not used)."""
    return CyclicMaxPressureController(cycle_s=60.0, eta=R.MP_ETA, lost_time_s=lost_time_s, min_green_s=R.MP_MIN_GREEN,
                                       use_class_weights=use_class_weights, class_weights=class_weights)


C.HeterogeneousMaxPressureController = _cyclic_mp


def study(name):
    mod = importlib.import_module(f"studies.{name}")
    sys.argv = [name, "--output-dir", str(ROOT / "revision" / "out" / "main_studies" / name)]
    mod.main()
    return name


def base(a):
    s, c = a
    return dict(cav_share=s, controller=c, **measure(make_grid(s, controller=c))[0])


if __name__ == "__main__":
    with Pool() as p:
        print(p.map(study, ["grid_cav_penetration", "grid_cav_time_gap", "grid_signal_control_comparison"]))
        pd.DataFrame(p.map(base, [(s, c) for s in (0.0, 0.25, 0.5, 0.75, 1.0) for c in ("ft", "dpft", "mp")])) \
            .to_csv(ROOT / "revision" / "out" / "e13_baseline.csv", index=False)
