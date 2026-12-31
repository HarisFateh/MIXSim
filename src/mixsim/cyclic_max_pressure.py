"""Cyclic-phase Max Pressure controller (Le et al., 2015, Transportation Research
Part C 58, 431-450), adapted to multiclass traffic.

At the start of every cycle of length ``C`` and for every signalized node, each
phase ``s`` receives the weight

    w_s = sum_{l in I_s} [ Q(l) - sum_k q(l, k) Q(k) ],

where ``Q(.)`` is the class-weighted number of vehicles on the whole link and
``q(l, k)`` is the turning fraction from link ``l`` to link ``k`` estimated from
the movement flows realized during the previous cycle (equal split before any
flow has been observed).  The green time of phase ``s`` is

    g_s = (C - L^c) exp(eta w_s) / sum_s' exp(eta w_s'),

with ``L^c`` the total lost time per cycle (number of phases times the lost time
per phase change).  An optional minimum green ``g_min`` can be imposed: every
phase whose green would be shorter than ``g_min`` receives ``g_min``, and the
other phases share the remaining green time in proportion to their softmax
shares (repeated until no green is below ``g_min``).  When no green computed by
the softmax is shorter than ``g_min``, the constraint has no effect.  Phases are served in a fixed order, each followed by its
lost time, so the controller has the same cycle, phase order, and lost time as
the fixed-time controllers.  Class weights are ``beta_m = tau_m / tau_ref``; with
``tau_ref`` equal to the nominal CAV time gap, the weight acts as a passenger car
equivalent based on the time gap.  Service rates are equal for all links in the
networks of the paper and are therefore omitted.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .signal_controller import SignalController, _overlap_duration_mod_cycle


@dataclass
class CyclicMaxPressureController(SignalController):
    """Cyclic-phase Max Pressure with softmax green split.

    Parameters
    ----------
    cycle_s:
        Cycle length ``C`` [s].
    eta:
        Softmax parameter [1/veh]; ``eta -> 0`` gives equal greens (fixed time).
    lost_time_s:
        Lost time after every phase [s].
    use_class_weights:
        Weight vehicles by class (``beta_m``); otherwise every vehicle counts 1.
    class_weights:
        Explicit class weights; if ``None``, ``tau_m / tau_ref_s`` is used.
    tau_ref_s:
        Reference time gap for the class weights [s].
    min_green_s:
        Minimum green per phase [s]; ``0`` (default) imposes none.  The revised
        paper uses ``10`` s, the same minimum green as the demand-proportional
        fixed-time controller.
    """

    cycle_s: float = 60.0
    eta: float = 0.02
    lost_time_s: float = 0.0
    use_class_weights: bool = True
    class_weights: list | None = None
    tau_ref_s: float = 0.9
    min_green_s: float = 0.0

    _cycle_start: float = field(default=-np.inf)
    _plan: dict = field(default_factory=dict)
    _flow_acc: dict = field(default_factory=dict)
    _turn: dict = field(default_factory=dict)
    greens_log: list = field(default_factory=list)

    # ------------------------------------------------------------------ helpers
    def _accumulate_flows(self, net, simulator) -> None:
        h = simulator.history.movement_flow
        if not h:
            return
        for mid, f in h[-1].items():
            m = net.movement_id_to_index[mid]
            self._flow_acc[m] = self._flow_acc.get(m, 0.0) + f

    def _update_turning_fractions(self, net) -> None:
        by_link: dict[int, list[int]] = {}
        for m in range(net.n_movements):
            by_link.setdefault(int(net.movement_from_link[m]), []).append(m)
        for movements in by_link.values():
            total = sum(self._flow_acc.get(m, 0.0) for m in movements)
            for m in movements:
                if total > 1e-9:
                    self._turn[m] = self._flow_acc.get(m, 0.0) / total
                elif m not in self._turn:
                    self._turn[m] = 1.0 / len(movements)
        self._flow_acc = {}

    @staticmethod
    def _link_count(net, x_class, link, w) -> float:
        x = x_class[net.link_cells[int(link)], :].sum(axis=0)
        return float(np.dot(w, x)) if w is not None else float(np.sum(x))

    def _phase_weight(self, net, phase, x_class, w) -> float:
        movements = np.where(net.phase_movement_mask[phase])[0]
        score = 0.0
        for link in sorted({int(net.movement_from_link[m]) for m in movements}):
            out = [m for m in range(net.n_movements) if int(net.movement_from_link[m]) == link]
            downstream = sum(
                self._turn.get(m, 1.0 / len(out)) * self._link_count(net, x_class, net.movement_to_link[m], w)
                for m in out
            )
            lanes = getattr(net, "cell_lanes", None)
            s_l = float(lanes[net.link_last_cell[link]]) if lanes is not None else 1.0  # s(l): saturation relative to one lane
            score += s_l * (self._link_count(net, x_class, link, w) - downstream)
        return score

    def split_green(self, available: float, shares: np.ndarray) -> np.ndarray:
        """Green durations from the softmax shares with the minimum green."""
        shares = np.asarray(shares, dtype=float)
        greens = available * shares
        gmin = float(self.min_green_s)
        if gmin <= 0.0:
            return greens
        if available < len(shares) * gmin - 1e-9:
            raise ValueError("cycle_s minus lost time is shorter than the minimum greens")
        fixed = np.zeros(len(shares), dtype=bool)
        while True:
            low = (greens < gmin - 1e-9) & ~fixed
            if not low.any():
                return greens
            fixed |= low
            greens[fixed] = gmin
            free = ~fixed
            if free.any():
                rest = available - gmin * fixed.sum()
                greens[free] = rest * shares[free] / shares[free].sum()

    # ---------------------------------------------------------------- interface
    def update(self, net, time_s, *, state=None, simulator=None):
        if simulator is None or state is None:
            return
        self._accumulate_flows(net, simulator)
        if time_s < self._cycle_start + self.cycle_s - 1e-9:
            return
        self._cycle_start = float(time_s)
        self._update_turning_fractions(net)
        x_class = simulator.class_state_from_commodity(state)
        w = None
        if self.use_class_weights:
            if self.class_weights is not None:
                w = np.asarray(self.class_weights, dtype=float)
            else:
                w = np.asarray(simulator.time_gap_s, dtype=float) / float(self.tau_ref_s)
        for node, phases in net.node_phases.items():
            if not phases:
                continue
            ws = np.array([self._phase_weight(net, p, x_class, w) for p in phases])
            z = self.eta * (ws - ws.max())
            shares = np.exp(z) / np.exp(z).sum()
            available = self.cycle_s - len(phases) * self.lost_time_s
            if available <= 0:
                raise ValueError("cycle_s must exceed the total lost time per cycle")
            greens = self.split_green(available, shares)
            plan, t = [], 0.0
            for p, g in zip(phases, greens):
                plan.append((int(p), t, t + float(g)))
                t += float(g) + self.lost_time_s
            self._plan[node] = plan
            self.greens_log.append((time_s, node, [round(float(g), 2) for g in greens]))

    def movement_green_duration(self, net, movement_index, time_s, dt):
        node = int(net.movement_node_id[movement_index])
        if not net.node_phases.get(node):
            return float(dt)
        plan = self._plan.get(node)
        if plan is None:
            return 0.0
        intervals = [(a, b) for p, a, b in plan if net.phase_movement_mask[p, movement_index] and b > a]
        t0 = float(time_s) - self._cycle_start
        return _overlap_duration_mod_cycle(t0, t0 + float(dt), self.cycle_s, intervals)

    def movement_is_green(self, net, movement_index, time_s):
        return self.movement_green_duration(net, movement_index, time_s, 1e-6) > 0.0
