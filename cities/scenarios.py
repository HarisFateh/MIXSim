"""MIXSim simulations of the real city networks in ``cities/tntp.py``.

One function, :func:`make_sim`, builds a simulation for a city, CAV share,
signal controller, time gaps, demand level, lost time and an optional
spatially heterogeneous CAV share.  The vehicle parameters default to the
literature-based set of the paper (Section VI-H): free flow speed 50 km/h,
effective standstill spacing 7 m, HDV time gap 1.3 s (about 2000 veh/h per
lane) and CAV time gap 0.9 s.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (ROOT, ROOT / "src", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from mixsim import (  # noqa: E402
    CTMSimulator, CyclicMaxPressureController, Demand, DemandProportionalFixedTimeController,
    FixedSignalController, MovementCompositionSaturationController, VehicleClass,
)
from mixsim.study_tools import IntervalRoutingController  # noqa: E402
from studies.common import demand_proportional_phase_greens  # noqa: E402
from tntp import CITIES, build_city  # noqa: E402

VF_MPS = 50.0 / 3.6
L_V = 7.0
TAU_HDV = 1.3
TAU_CAV = 0.9
DT = 2.0
MIN_TAU = 0.6           # smallest CAV time gap of the experiments (sets the CFL cell length)
CYCLE = 60.0
MP_ETA = 0.02
MIN_GREEN = 10.0
DEMAND_S = 3600.0
# Smooth trapezoid 0-20-40-60 min: the hourly volume of an OD pair equals its trip-table value
PEAK_FACTOR = 1.5


@lru_cache(maxsize=None)
def city_model(name: str):
    return build_city(name, vf_mps=VF_MPS, vehicle_length_m=L_V, dt_s=DT, min_time_gap_s=MIN_TAU, cycle_s=CYCLE)


def het_share_fn(case: str, model, base_share: float):
    """CAV share per OD pair for the spatially heterogeneous cases.

    The trips are split into two halves of equal volume.  The first half gets
    twice the network share (capped at 1) and the second half the rest, so the
    demand-weighted network share equals ``base_share`` exactly.
    'west'  : first half = trips from the westernmost origin zones.
    'inner' : first half = trips from the origin zones closest to the centre.
    'long'  : first half = the longest trips (straight-line origin-destination).
    """
    net = model.network
    pos = {n.node_name: (n.x, n.y) for n in net.nodes.values()}
    xs = np.array([pos[o][0] for o, _, _ in model.od])
    cx = np.mean([p[0] for p in pos.values()]); cy = np.mean([p[1] for p in pos.values()])
    if case == "west":
        key = np.array([-pos[o][0] for o, _, _ in model.od])
    elif case == "inner":
        key = np.array([-np.hypot(pos[o][0] - cx, pos[o][1] - cy) for o, _, _ in model.od])
    elif case == "long":
        key = np.array([np.hypot(pos[o][0] - pos[d][0], pos[o][1] - pos[d][1]) for o, d, _ in model.od])
    else:
        raise ValueError(case)
    vol = np.array([v for _, _, v in model.od], dtype=float)
    # the high-share group is the half of the trips (by volume) with the largest key;
    # the OD pair on the boundary is split, so the network share is exactly base_share
    s_hi = min(1.0, 2.0 * base_share)
    s_lo = 2.0 * base_share - s_hi
    order = np.argsort(-key, kind="stable")
    cum = np.cumsum(vol[order])
    half = 0.5 * vol.sum()
    frac_hi = np.clip((half - (cum - vol[order])) / vol[order], 0.0, 1.0)
    share = np.empty_like(vol)
    share[order] = s_hi * frac_hi + s_lo * (1.0 - frac_hi)
    return share


def make_sim(city: str, cav_share: float, controller: str = "mp", *, tau_cav: float = TAU_CAV,
             tau_hdv: float = TAU_HDV, demand_scale: float = 1.0, lost_time_s: float = 0.0,
             cycle_s: float = CYCLE, het: str | None = None, history: str = "light") -> CTMSimulator:
    model = city_model(city)
    import copy
    net = copy.deepcopy(model.network)
    lost = float(lost_time_s)
    for node in net.nodes.values():
        for ph in node.phases:
            ph.green = cycle_s / 2 - lost
            ph.all_red = lost
    shares = het_share_fn(het, model, cav_share) if het else np.full(len(model.od), cav_share)
    demand = Demand(seed=5)
    for (o, d, v), s in zip(model.od, shares):
        prof = Demand.smooth_trapezoidal_profile(0.0, PEAK_FACTOR * demand_scale * v, 0.0, 1200.0, 2400.0, DEMAND_S)
        for cls, sh in (("HDV", 1.0 - s), ("CAV", s)):
            if sh > 1e-9:
                demand.add_od_profile(origin_link=model.origin_link[o], destination_node=d, class_name=cls,
                                      profile=lambda t, p=prof, sh=sh: sh * p(t), assignment="dynamic_shortest",
                                      network=net)
    if controller == "ft":
        sig = FixedSignalController()
    elif controller == "dpft":
        greens = demand_proportional_phase_greens(net, demand, cycle_s=cycle_s - 2 * lost, min_green_s=MIN_GREEN)
        sig = DemandProportionalFixedTimeController(cycle_s=cycle_s, phase_green_by_id=greens, yellow_s=0.0, all_red_s=lost)
    elif controller == "mp":
        sig = CyclicMaxPressureController(cycle_s=cycle_s, eta=MP_ETA, lost_time_s=lost, min_green_s=MIN_GREEN,
                                          use_class_weights=True, tau_ref_s=TAU_CAV)
    else:
        raise ValueError(controller)
    ref = float(np.average(shares, weights=[v for _, _, v in model.od]))
    classes = [VehicleClass("HDV", time_gap_s=tau_hdv, vehicle_length_m=L_V, reference_share=1 - ref + 1e-12),
               VehicleClass("CAV", time_gap_s=tau_cav, vehicle_length_m=L_V, reference_share=ref + 1e-12)]
    return CTMSimulator(net, classes, demand, IntervalRoutingController(demand, update_interval_s=30.0),
                        signal_controller=sig, saturation_controller=MovementCompositionSaturationController(),
                        dt=DT, capture_routing_history=False, history=history)
