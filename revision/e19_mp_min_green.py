"""Minimum green of the cyclic Max Pressure (acceptance round, Reviewer 2 comment 3).

The revised paper applies to MP the same minimum green of 10 s as to DPFT
(rev_common.MP_MIN_GREEN).  This script runs the MP cases with and without the
minimum green and reports the shortest green, the share of greens below 10 s,
and the TTS.  The constraint is active only with 5 s lost time and C = 120 s
(Table 7) and on the corridor at 0% CAV; in all other experiments the shortest
MP green is at least 10.5 s (see e20_log_mp_greens.py), so their results do not
depend on it.

    python e19_mp_min_green.py
"""
import json
from multiprocessing import Pool
import numpy as np
import rev_common as R
from rev_common import make_grid, measure
import e12_robustness as E

SH = (0.0, 0.25, 0.5, 0.75, 1.0)


def run(case):
    net, share, gmin = case
    if net == "grid_C120_lost5":
        sim = make_grid(share, controller="mp", mp_weights="tau", lost_time_s=5.0, cycle_s=120.0)
    elif net == "grid_table5":
        sim = make_grid(share, tau_cav=0.9, controller="mp", mp_weights="tau")
    else:
        sim = E.make_corridor(share, "mp")
    sim.signal_controller.min_green_s = gmin
    m, _ = measure(sim)
    g = np.array([x for (_, _, gs) in sim.signal_controller.greens_log for x in gs])
    return dict(network=net, cav_share=share, min_green_s=gmin, TTS=m["TTS"], PA=m["PA"], CT=m["CT"],
                shortest_green_s=float(g.min()), share_below_10s=float(np.mean(g < 10.0 - 1e-9)))


if __name__ == "__main__":
    cases = [(n, s, g) for n in ("grid_C120_lost5", "corridor") for s in SH for g in (0.0, R.MP_MIN_GREEN)]
    cases += [("grid_table5", s, g) for s in (0.25, 0.5, 0.75) for g in (0.0, R.MP_MIN_GREEN)]
    with Pool(maxtasksperchild=1) as p:
        res = p.map(run, cases)
    json.dump(res, open("out/e19_mp_min_green.json", "w"), indent=1)
    for r in res:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
