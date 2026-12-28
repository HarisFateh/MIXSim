"""E12 (R1-4, R1-5, R1-6, R2-3): remaining robustness runs.

  fair   : controller comparison with 5 s lost time per phase change for cycle lengths
           60/90/120 s (all controllers), and without lost time at 60 s (fair0)
  lv     : standstill spacing L_v = 5/6/7 m (R2-3)
  asym   : asymmetric (directional) grid demand, W-E origins x1.3, N-S origins x0.7 (R1-6)
  corr   : second network: two-intersection corridor with turning at both nodes (R1-6)

    python e12_robustness.py [fair lv asym corr]
"""
import sys
from multiprocessing import Pool
import pandas as pd
import rev_common as R
from rev_common import make_grid, measure
from studies import common as C
from mixsim import (CTMSimulator, CyclicMaxPressureController, Demand, FixedSignalController,
                    DemandProportionalFixedTimeController, MovementCompositionSaturationController,
                    build_two_intersection_tutorial)
from mixsim.study_tools import IntervalRoutingController

SH = (0.0, 0.25, 0.5, 0.75, 1.0)
HORIZ = {1, 6, 11, 16}


def asym_demand(demand, net, *, cav_share, scale=1.0, routing_assignment="dynamic_shortest", stochastic_theta=0.05):
    """Manuscript grid demand with W-E origins scaled 1.3 and N-S origins 0.7 (same total)."""
    direct = {1: "D2", 6: "D3", 11: "D6", 16: "D7", 21: "D10", 26: "D11", 31: "D14", 36: "D15"}
    routes = {1: ["D10", "D11"], 6: ["D11", "D15"], 11: ["D10", "D14"], 16: ["D14", "D15"],
              21: ["D2", "D3"], 26: ["D3", "D6"], 31: ["D2", "D6"], 36: ["D6", "D7"]}
    for o in direct:
        f = 1.3 if o in HORIZ else 0.7
        dp, rp = C.grid_direct_demand_profile(scale=scale * f), C.grid_routing_demand_profile(scale=scale * f)
        for dest, prof, asg in [(direct[o], dp, "fixed_shortest")] + [(d, rp, routing_assignment) for d in routes[o]]:
            for cls, sh in (("HDV", 1 - cav_share), ("CAV", cav_share)):
                if sh > 0:
                    demand.add_od_profile(origin_link=o, destination_node=dest, class_name=cls,
                                          profile=lambda t, p=prof, sh=sh: sh * p(t), assignment=asg,
                                          stochastic_theta=stochastic_theta, network=net)


def make_corridor(share, controller):
    R._CFG.update(dx=100.0, vf=8.33, L=5.0)
    net = build_two_intersection_tutorial()
    demand = Demand(seed=7)
    main = Demand.smooth_trapezoidal_profile(0.0, 700.0, 0.0, 1200.0, 2400.0, 3600.0)
    side = Demand.smooth_trapezoidal_profile(0.0, 350.0, 0.0, 1200.0, 2400.0, 3600.0)
    for o, dst, prof in [(1, "D1", main), (1, "D2", side), (4, "D1", side), (6, "D3", side)]:
        for cls, s in (("HDV", 1 - share), ("CAV", share)):
            if s > 0:
                demand.add_od_profile(origin_link=o, destination_node=dst, class_name=cls,
                                      profile=lambda t, p=prof, s=s: s * p(t), assignment="dynamic_shortest", network=net)
    if controller == "ft":
        for node in net.nodes.values():
            for ph in node.phases:
                ph.green = 30.0
        sig = FixedSignalController()
    elif controller == "dpft":
        sig = DemandProportionalFixedTimeController(
            cycle_s=60.0, phase_green_by_id=C.demand_proportional_phase_greens(net, demand, cycle_s=60.0, min_green_s=10.0))
    else:
        sig = CyclicMaxPressureController(cycle_s=60.0, eta=R.MP_ETA, lost_time_s=0.0, use_class_weights=True,
                                          min_green_s=R.MP_MIN_GREEN)
    return CTMSimulator(net, R.classes(share, 0.9, 3.0, 5.0), demand, IntervalRoutingController(demand, update_interval_s=30.0),
                        signal_controller=sig, saturation_controller=MovementCompositionSaturationController(),
                        dt=5.0, capture_routing_history=False)


def run(job):
    exp, kw, tags = job
    if exp == "corr":
        sim = make_corridor(kw["cav_share"], kw["controller"])
    else:
        sim = make_grid(**kw)
    m, _ = measure(sim)
    return {"exp": exp, "cav_share": kw["cav_share"], **tags, **m}


MP = dict(controller="mp", mp_weights="tau")
JOBS = {
    "fair": [("fair", dict(cav_share=s, controller=c, lost_time_s=5.0, cycle_s=cy), {"controller": c, "setting": f"C={int(cy)} s"})
             for s in SH for c in ("ft", "dpft") for cy in (60.0, 90.0, 120.0)]
            + [("fair", dict(cav_share=s, lost_time_s=5.0, cycle_s=cy, **MP), {"controller": "mp", "setting": f"C={int(cy)} s"})
               for s in SH for cy in (60.0, 90.0, 120.0)]
            + [("fair0", dict(cav_share=s, controller=c, lost_time_s=0.0, cycle_s=60.0, **({k: v for k, v in MP.items() if k != "controller"} if c == "mp" else {})),
                {"controller": c, "setting": "C=60 s"}) for s in SH for c in ("ft", "dpft", "mp")],
    "lv": [("lv", dict(cav_share=s, controller=c, L=L, **({k: v for k, v in MP.items() if k != "controller"} if c == "mp" else {})),
            {"controller": c, "L_v": L}) for s in SH for c in ("ft", "mp") for L in (5.0, 6.0, 7.0)],
    "asym": [("asym", dict(cav_share=s, controller=c, demand_fn=asym_demand,
                           **({k: v for k, v in MP.items() if k != "controller"} if c == "mp" else {})), {"controller": c})
             for s in SH for c in ("ft", "dpft", "mp")],
    "corr": [("corr", dict(cav_share=s, controller=c), {"controller": c}) for s in SH for c in ("ft", "dpft", "mp")],
}

if __name__ == "__main__":
    for e in sys.argv[1:] or list(JOBS):
        with Pool() as p:
            df = pd.DataFrame(p.map(run, JOBS[e]))
        df.to_csv(f"out/e12_{e}.csv", index=False)
        print("==", e); print(df.drop(columns=["residual", "cleared"]).round(1).to_string(index=False))
