#!/usr/bin/env python3
"""Ring-radial city example (not part of the manuscript).

A Helsinki-inspired network with six arterials fanning out from a coastal
centre, an inner and an outer ring, and 12 signalized intersections
(``mixsim.scenarios.build_ring_radial_city``).  The one-hour morning demand
is mainly inbound: each city-boundary terminal sends traffic to its own
centre terminal and, through the rings, to the neighbouring ones.  The same
setup is used for the city replays on the MIXSim website.

    python examples/ring_radial_city.py --cav-share 0.5 --controller mp
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from mixsim import (  # noqa: E402
    CTMSimulator,
    CyclicMaxPressureController,
    Demand,
    DemandProportionalFixedTimeController,
    FixedSignalController,
    MovementCompositionSaturationController,
    VehicleClass,
)
from mixsim.scenarios import build_ring_radial_city  # noqa: E402
from mixsim.study_tools import IntervalRoutingController  # noqa: E402
from studies.common import demand_proportional_phase_greens, run_and_measure  # noqa: E402

N_RADIALS = 6
# Peak OD flows [veh/h] of the smooth trapezoidal one-hour profile (0-20-40-60 min)
PEAK_DIRECT = 760.0     # boundary k -> centre k
PEAK_NEIGHBOUR = 290.0  # boundary k -> centre k-1 and k+1 (via the rings)
PEAK_OUTBOUND = 400.0   # centre k -> boundary k
PEAK_ORBITAL = 250.0    # boundary k -> boundary k+2 (outer ring)


def city_demand(net, cav_share: float, *, scale: float = 1.0) -> Demand:
    demand = Demand(seed=11)

    def prof(peak):
        return Demand.smooth_trapezoidal_profile(0.0, scale * peak, 0.0, 1200.0, 2400.0, 3600.0)

    def origin_link(name):
        nid = net.node_name_to_id[name]
        return next(lid for lid, l in net.links.items() if l.from_node == nid)

    ods = []
    for k in range(N_RADIALS):
        ods.append((f"OB{k}", f"DC{k}", PEAK_DIRECT))
        for j in (k - 1, k + 1):
            if 0 <= j < N_RADIALS:
                ods.append((f"OB{k}", f"DC{j}", PEAK_NEIGHBOUR))
        ods.append((f"OC{k}", f"DB{k}", PEAK_OUTBOUND))
        if k + 2 < N_RADIALS:
            ods.append((f"OB{k}", f"DB{k + 2}", PEAK_ORBITAL))
            ods.append((f"OB{k + 2}", f"DB{k}", PEAK_ORBITAL))
    for o, d, peak in ods:
        p = prof(peak)
        for cls, s in (("HDV", 1.0 - cav_share), ("CAV", cav_share)):
            if s > 0:
                demand.add_od_profile(origin_link=origin_link(o), destination_node=d, class_name=cls,
                                      profile=lambda t, p=p, s=s: s * p(t),
                                      assignment="dynamic_shortest", network=net)
    return demand


def build_city_simulation(cav_share: float, controller: str = "mp", *, tau_cav: float = 0.9,
                          tau_hdv: float = 3.0, scale: float = 1.0) -> CTMSimulator:
    """controller: 'ft' (fixed time), 'dpft' (demand proportional), 'mp' (cyclic Max Pressure)."""
    net = build_ring_radial_city(n_radials=N_RADIALS)
    demand = city_demand(net, cav_share, scale=scale)
    if controller == "ft":
        sig = FixedSignalController()
    elif controller == "dpft":
        sig = DemandProportionalFixedTimeController(
            cycle_s=60.0, phase_green_by_id=demand_proportional_phase_greens(net, demand, cycle_s=60.0, min_green_s=10.0))
    elif controller == "mp":
        sig = CyclicMaxPressureController(cycle_s=60.0, eta=0.02, lost_time_s=0.0, use_class_weights=True,
                                          min_green_s=10.0)
    else:
        raise ValueError(controller)
    classes = [
        VehicleClass("HDV", time_gap_s=tau_hdv, vehicle_length_m=5.0, reference_share=1.0 - cav_share + 1e-12),
        VehicleClass("CAV", time_gap_s=tau_cav, vehicle_length_m=5.0, reference_share=cav_share + 1e-12),
    ]
    return CTMSimulator(net, classes, demand, IntervalRoutingController(demand, update_interval_s=30.0),
                        signal_controller=sig, saturation_controller=MovementCompositionSaturationController(),
                        dt=5.0, capture_routing_history=False)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cav-share", type=float, default=0.5)
    ap.add_argument("--controller", choices=["ft", "dpft", "mp"], default="mp")
    args = ap.parse_args()
    sim = build_city_simulation(args.cav_share, args.controller)
    m, _, _ = run_and_measure(sim, max_clearance_s=4 * 3600.0)
    print(f"TTS = {m.tts_veh_h:.1f} veh h, peak accumulation = {m.pa_veh:.0f} veh, "
          f"clearance time = {m.clearance_time_min:.1f} min, cleared = {m.cleared}")


if __name__ == "__main__":
    main()
