"""E17: does the empty-cell rule change any result?

Compares cell densities and boundary flows of the default rule (largest-capacity composition
for empty cells) with the reference composition equal to the network-wide CAV share, for
the isolated intersection, the grid with and without lost time, and the corridor."""
import sys, os, json
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import rev_common as R
from e16_state_metrics import rmse_pair

def build(kind, share, ctrl, maxsup):
    """maxsup=True: default rule; maxsup=False: reference composition = network share."""
    pi0 = None if maxsup else share
    if kind == "iso":
        sim = R.make_isolated(share, pi0_share=pi0)
    elif kind == "grid":
        sim = R.make_grid(share, controller=ctrl, pi0_share=pi0)
    elif kind == "grid_lost":
        sim = R.make_grid(share, controller=ctrl, lost_time_s=5.0, cycle_s=60.0, pi0_share=pi0)
    elif kind == "corridor":
        import e12_robustness as X
        sim = X.make_corridor(share, ctrl)
        if not maxsup:
            ref = np.array([1.0 - share, share])
            sim.reference_class_share = ref
            sim.reference_class_share_by_cell = np.tile(ref[None, :], (sim.net.n_cells, 1))
            sim.empty_cell_class_share_by_cell = sim.reference_class_share_by_cell
    R.measure(sim)
    return sim


def job(a):
    kind, share, ctrl = a
    A = build(kind, share, ctrl, False); B = build(kind, share, ctrl, True)
    r = rmse_pair(A, B)
    return dict(kind=kind, share=share, ctrl=ctrl, max_density=r["max_density_vehkm"], max_flow=r["max_flow_vehh"])

if __name__ == "__main__":
    jobs = [("iso", s, "ft") for s in (0.25, 0.5, 0.75)]
    jobs += [("grid", s, c) for s in (0.25, 0.5, 0.75) for c in ("ft", "dpft", "mp")]
    jobs += [("grid_lost", s, c) for s in (0.25, 0.5) for c in ("ft", "mp")]
    jobs += [("corridor", s, c) for s in (0.25, 0.5, 0.75) for c in ("dpft", "mp")]
    os.makedirs("out", exist_ok=True)
    with Pool() as p:
        res = p.map(job, jobs)
    for r in res: print(r)
    json.dump(res, open("out/e17_maxsupply.json", "w"), indent=1)
