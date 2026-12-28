"""Shared builders for the revision experiments (IEEE Access resubmission).

Everything here reuses the manuscript code paths in ``studies/common.py`` and
``src/mixsim`` and only exposes the extra settings examined in the revision:
discretization (dx, dt), FD parameters (tau_HDV, L_v, v_ff), the composition of
empty cells, phase-switching lost time and cycle length, and demand scaling.
Max Pressure is the cyclic-phase controller ``mixsim.CyclicMaxPressureController``.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import numpy as np

import mixsim.scenarios as scen
from mixsim import (
    CTMSimulator,
    Demand,
    DemandProportionalFixedTimeController,
    FixedSignalController,
    CyclicMaxPressureController,
    MovementCompositionSaturationController,
    VehicleClass,
)
from studies import common as C
from mixsim.study_tools import IntervalRoutingController

# Manuscript defaults
BASE = dict(tau_hdv=3.0, tau_cav=0.9, L=5.0, vf=8.33, dx=100.0, dt=5.0)
# Literature-based alternative set (see response letter, R1.2):
# HDV saturation headway ~1.8 s (~2000 veh/h/ln), w ~19 km/h, rho_jam ~143 veh/km
REALISTIC = dict(tau_hdv=1.3, tau_cav=0.9, L=7.0, vf=13.89, dx=100.0, dt=5.0)

_CFG = {"dx": 100.0, "vf": 8.33, "L": 5.0}
MP_ETA = 0.02  # softmax parameter of the cyclic Max Pressure [1/veh], fixed for all experiments
MP_MIN_GREEN = 10.0  # minimum green of the cyclic Max Pressure [s], same as DPFT


def _add_link(net, from_node, to_node, *, length_m=400.0, n_cells=4):
    n = max(1, int(round(length_m / _CFG["dx"])))
    return net.add_link(
        from_node, to_node, length_m=length_m, n_cells=n,
        free_flow_speed_mps=_CFG["vf"], wave_speed_mps=4.17,
        jam_density_vpm=1.0 / _CFG["L"], capacity_vps=0.5,
    )


scen._add_link = _add_link  # discretization/FD-aware link builder


def classes(cav_share, tau_cav, tau_hdv, L, pi0_share=None):
    ref = cav_share if pi0_share is None else pi0_share
    return [
        VehicleClass("HDV", time_gap_s=tau_hdv, vehicle_length_m=L, reference_share=1.0 - ref + 1e-12),
        VehicleClass("CAV", time_gap_s=tau_cav, vehicle_length_m=L, reference_share=ref + 1e-12),
    ]


def _empty_mode(pi0_share):
    return "max_capacity" if pi0_share is None else "reference"


def make_isolated(cav_share, *, tau_cav=0.9, tau_hdv=3.0, L=5.0, vf=8.33, dx=100.0, dt=5.0,
                  demand_scale=1.0, pi0_share=None, saturation=None):
    _CFG.update(dx=dx, vf=vf, L=L)
    net = scen.build_single_intersection()
    demand = Demand(seed=1)
    C.add_isolated_intersection_demand(demand, net, cav_share=cav_share, scale=demand_scale)
    return CTMSimulator(net, classes(cav_share, tau_cav, tau_hdv, L, pi0_share), demand, demand,
                        signal_controller=FixedSignalController(),
                        saturation_controller=saturation or MovementCompositionSaturationController(),
                        dt=dt, capture_routing_history=False,
                        empty_cell_composition=_empty_mode(pi0_share))


def make_grid(cav_share, *, tau_cav=0.9, tau_hdv=3.0, L=5.0, vf=8.33, dx=100.0, dt=5.0,
              controller="mp", demand_scale=1.0, routing="dynamic_shortest", theta=0.05,
              pi0_share=None, lost_time_s=0.0, mp_weights="fixed", capacity_weighted=False,
              cycle_s=60.0, demand_fn=None):
    """controller: 'ft' | 'dpft' | 'mp' (cyclic Max Pressure).
    mp_weights: 'fixed' (3.0/0.9 and 1) | 'tau' (tau_m / tau_ref) | 'none'.
    pi0_share: None uses the largest-capacity composition for empty cells (default of
    the revised model); a number uses that CAV share as the reference composition.
    ``capacity_weighted`` is kept for call compatibility and has no effect."""
    _CFG.update(dx=dx, vf=vf, L=L)
    net = scen.build_grid_4x4(include_turn_movements=True)
    lost = float(lost_time_s)
    if controller == "ft" and (lost > 0 or cycle_s != 60.0):
        # two equal phase slots per cycle: (cycle/2 - lost) green + lost clearance
        for node in net.nodes.values():
            for ph in node.phases:
                ph.green = cycle_s / 2 - lost
                ph.all_red = lost
    demand = Demand(seed=2)
    (demand_fn or C.add_grid_demand)(demand, net, cav_share=cav_share, scale=demand_scale,
                                     routing_assignment=routing, stochastic_theta=theta)
    if controller == "ft":
        sig = FixedSignalController()
    elif controller == "dpft":
        greens = C.demand_proportional_phase_greens(net, demand, cycle_s=cycle_s - 2 * lost, min_green_s=10.0)
        sig = DemandProportionalFixedTimeController(cycle_s=cycle_s, phase_green_by_id=greens,
                                                    yellow_s=0.0, all_red_s=lost)
    elif controller == "mp":
        # cyclic-phase Max Pressure (Le et al., 2015); same cycle C and lost time as FT/DPFT
        w = {"fixed": [3.0 / 0.9, 1.0], "tau": None, "none": None}[mp_weights]
        sig = CyclicMaxPressureController(cycle_s=cycle_s, eta=MP_ETA, lost_time_s=lost, min_green_s=MP_MIN_GREEN,
                                          use_class_weights=(mp_weights != "none"), class_weights=w)
    else:
        raise ValueError(controller)
    routing_ctl = IntervalRoutingController(demand, update_interval_s=30.0)
    return CTMSimulator(net, classes(cav_share, tau_cav, tau_hdv, L, pi0_share), demand, routing_ctl,
                        signal_controller=sig,
                        saturation_controller=MovementCompositionSaturationController(),
                        dt=dt, capture_routing_history=False,
                        empty_cell_composition=_empty_mode(pi0_share))


def measure(sim, max_clearance_min=240.0):
    m, ts, _ = C.run_and_measure(sim, max_clearance_s=max_clearance_min * 60.0)
    return dict(TTS=m.tts_veh_h, PA=m.pa_veh, CT=m.clearance_time_min, cleared=m.cleared,
                residual=m.max_abs_residual_veh), ts
