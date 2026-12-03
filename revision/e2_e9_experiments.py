"""Revision experiments E2, E3, E7, E8, E9 on the 4x4 grid / isolated intersection.

Usage:  python e2_e8_experiments.py [e2 e3 ...]   (default: all)
Outputs: revision/out/<exp>.csv
"""
import sys
import itertools
from multiprocessing import Pool
import pandas as pd
from rev_common import make_grid, make_isolated, measure, REALISTIC
from mixsim.saturation_controller import SaturationController


class NoNodeSaturation(SaturationController):
    def saturation_vps(self, net, i, t, *, state=None, simulator=None):
        return 1e9


def run(job):
    exp, kind, kw, tags = job
    sim = make_grid(**kw) if kind == "grid" else make_isolated(**kw)
    if tags.get("no_node_sat"):
        sim.saturation_controller = NoNodeSaturation()
    m, _ = measure(sim)
    return {"exp": exp, **tags, **{k: v for k, v in kw.items() if k not in tags}, **m}


SH = [0.25, 0.50, 0.75]
JOBS = {
    # E2: is the movement saturation (Eq. 28/30) ever binding? (R1.1, R1.4)
    "e2": [("e2", "grid", dict(cav_share=s, controller=c), {"no_node_sat": ns, "controller": c})
           for s in SH for c in ("ft", "mp") for ns in (False, True)],
    # E3: empty-cell reference composition pi^0 (R3.1)
    "e3": [("e3", "grid", dict(cav_share=s, controller="mp", pi0_share=p), {"pi0": p})
           for s in SH for p in (0.0, s, 1.0)]
          + [("e3", "iso", dict(cav_share=s, pi0_share=p), {"pi0": p}) for s in SH for p in (0.0, s, 1.0)],
    # E7: demand level (R1.6)
    "e7": [("e7", "grid", dict(cav_share=s, controller="mp", demand_scale=d), {"demand_scale": d})
           for s in (0.0, 0.25, 0.5, 0.75, 1.0) for d in (0.6, 0.8, 1.0, 1.2)],
    # E8: (penetration x CAV time gap) surface (R1.7)
    "e8": [("e8", "grid", dict(cav_share=s, tau_cav=tc, controller="mp", mp_weights="tau",
                               capacity_weighted=False), {})
           for s in (0.0, 0.25, 0.5, 0.75, 1.0) for tc in (0.6, 0.9, 1.2, 1.8, 2.4, 3.0, 3.6)],
    # E9: literature-based parameter set (R1.2), demand doubled to keep v/c comparable
    "e9": [("e9", "grid", dict(cav_share=s, controller=c, demand_scale=2.0, mp_weights="tau",
                               capacity_weighted=False, **REALISTIC), {"controller": c})
           for s in (0.0, 0.25, 0.5, 0.75, 1.0) for c in ("ft", "dpft", "mp")]
          + [("e9", "iso", dict(cav_share=s, demand_scale=2.0, **REALISTIC), {"controller": "ft"})
             for s in (0.0, 0.25, 0.5, 0.75, 1.0)],
}

if __name__ == "__main__":
    which = sys.argv[1:] or list(JOBS)
    for e in which:
        with Pool() as pool:
            rows = pool.map(run, JOBS[e])
        df = pd.DataFrame(rows)
        df.to_csv(f"out/{e}.csv", index=False)
        print(f"== {e}\n", df.drop(columns=["residual", "cleared"]).to_string(index=False))
