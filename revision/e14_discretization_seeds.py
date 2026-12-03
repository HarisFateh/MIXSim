"""E14: discretization study with 5 demand realizations (seeds).

MIXSim is deterministic, so variability is introduced through the demand: in each
seed, the peak demand of every OD pair is multiplied by a factor drawn from
U[0.8, 1.2] (same factor for both classes, so the CAV share is unchanged). The same
seeds are used for every resolution and controller (common random numbers).
"""
import csv, os, random, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
from rev_common import make_grid, measure
import rev_common as R

OUT = os.path.join(os.path.dirname(__file__), "out", "e14_discretization_seeds.csv")
RES = [(200.0, 10.0), (100.0, 5.0), (50.0, 2.5)]
SHARES = [0.25, 0.5, 0.75]
CTRL = ["ft", "dpft", "mp"]
SEEDS = [1, 2, 3, 4, 5]
SPREAD = 0.20


def demand_fn_for(seed):
    def fn(demand, net, **kw):
        rng = random.Random(seed)
        mult = {}
        orig = demand.add_od_profile

        def add(*, origin_link, destination_node, profile, **k):
            key = (origin_link, destination_node)
            if key not in mult:
                mult[key] = rng.uniform(1 - SPREAD, 1 + SPREAD)
            f = mult[key]
            return orig(origin_link=origin_link, destination_node=destination_node,
                        profile=lambda t, p=profile, f=f: f * p(t), **k)
        demand.add_od_profile = add
        R.C.add_grid_demand(demand, net, **kw)
        demand.add_od_profile = orig
    return fn


def run(job):
    share, ctrl, (dx, dt), seed = job
    t0 = time.time()
    sim = make_grid(share, controller=ctrl, dx=dx, dt=dt, demand_fn=demand_fn_for(seed))
    r, _ = measure(sim)
    return dict(cav_share=share, controller=ctrl, dx=dx, dt=dt, seed=seed, TTS=r["TTS"], CT=r["CT"],
                cleared=r["cleared"], runtime_s=round(time.time() - t0, 1))


if __name__ == "__main__":
    done = set()
    if os.path.exists(OUT):
        with open(OUT) as f:
            for row in csv.DictReader(f):
                done.add((float(row["cav_share"]), row["controller"], float(row["dx"]), int(row["seed"])))
    jobs = [(s, c, r, k) for r in RES[::-1] for s in SHARES for c in CTRL for k in SEEDS
            if (s, c, r[0], k) not in done]
    new = not os.path.exists(OUT)
    with open(OUT, "a", newline="") as f, Pool(2) as pool:
        w = csv.DictWriter(f, fieldnames=["cav_share", "controller", "dx", "dt", "seed", "TTS", "CT", "cleared", "runtime_s"])
        if new:
            w.writeheader()
        for row in pool.imap_unordered(run, jobs):
            w.writerow(row); f.flush()
            print(row, flush=True)
