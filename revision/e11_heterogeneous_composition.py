"""E11 (R1-1, R1-3, R3-4): when does the multiclass model differ from a single-class CTM?

With the same CAV share on every OD (all manuscript experiments), every cell carries the
demand composition and MIXSim is equivalent to a single-class CTM with
tau_bar = p*tau_CAV + (1-p)*tau_HDV (Table A7 collapses exactly on tau_bar).
Here the CAV share differs by OD, so composition varies in space and time.
Each heterogeneous case is compared with a homogeneous case of the SAME network-wide share.
"""
from multiprocessing import Pool
import pandas as pd
import rev_common as R
from studies import common as C

GRID_DIRECT, GRID_ROUTE = 580.0, 250.0
ORIG = [1, 6, 11, 16, 21, 26, 31, 36]

def hetero_demand(share_fn):
    def add(demand, net, *, cav_share, scale=1.0, routing_assignment="dynamic_shortest", stochastic_theta=0.05):
        direct = {1: "D2", 6: "D3", 11: "D6", 16: "D7", 21: "D10", 26: "D11", 31: "D14", 36: "D15"}
        routes = {1: ["D10", "D11"], 6: ["D11", "D15"], 11: ["D10", "D14"], 16: ["D14", "D15"],
                  21: ["D2", "D3"], 26: ["D3", "D6"], 31: ["D2", "D6"], 36: ["D6", "D7"]}
        dp, rp = C.grid_direct_demand_profile(scale=scale), C.grid_routing_demand_profile(scale=scale)
        for o in ORIG:
            specs = [(direct[o], dp, "fixed_shortest", "direct")] + [(d, rp, routing_assignment, "route") for d in routes[o]]
            for dest, prof, asg, kind in specs:
                s = share_fn(o, kind)
                for cls, sh in (("HDV", 1 - s), ("CAV", s)):
                    if sh <= 0: continue
                    demand.add_od_profile(origin_link=o, destination_node=dest, class_name=cls,
                                          profile=lambda t, p=prof, sh=sh: sh * p(t), assignment=asg,
                                          stochastic_theta=stochastic_theta, network=net)
    return add

CASES = {
    "routing ODs 100% CAV, direct ODs 0%": (lambda o, k: 1.0 if k == "route" else 0.0, 4000 / 8640),
    "direct ODs 100% CAV, routing ODs 0%": (lambda o, k: 1.0 if k == "direct" else 0.0, 4640 / 8640),
    "W/N origins 92.6% CAV, E/S origins 0%": (lambda o, k: 0.926 if o in (1, 11, 21, 31) else 0.0, 0.463),
}

def run(a):
    name, ctl, hetero = a
    fn, share = CASES[name]
    orig = C.add_grid_demand
    if hetero:
        C.add_grid_demand = hetero_demand(fn)
    try:
        sim = R.make_grid(share, controller=ctl, mp_weights="tau", capacity_weighted=False)
    finally:
        C.add_grid_demand = orig
    m, _ = R.measure(sim)
    return dict(case=name, controller=ctl, network_cav_share=round(share, 3),
                composition="heterogeneous" if hetero else "homogeneous (= single-class CTM)", **m)

if __name__ == "__main__":
    jobs = [(n, c, h) for n in CASES for c in ("ft", "mp") for h in (False, True)]
    with Pool() as p:
        df = pd.DataFrame(p.map(run, jobs))
    df.to_csv("out/e11.csv", index=False)
    print(df.pivot_table(index=["case", "controller"], columns="composition", values="TTS").round(1).to_string())
