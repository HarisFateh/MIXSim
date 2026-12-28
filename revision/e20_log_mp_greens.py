"""Log the shortest green of every cyclic Max Pressure run of another revision script.

Wraps a revision script and appends to out/mp_greens_log.txt, for every MP
controller instance, each new shortest green as it occurs.  Used to check in
which experiments the 10 s minimum green of MP is active, e.g.

    python e20_log_mp_greens.py e12_robustness.py fair corr
"""
import sys, os, runpy
import numpy as np
sys.path.insert(0, os.getcwd()); import rev_common
from mixsim.cyclic_max_pressure import CyclicMaxPressureController as C
LOG = os.path.abspath("out/mp_greens_log.txt")
TAG = " ".join(sys.argv[1:])
_orig = C.update
def update(self, net, time_s, *, state=None, simulator=None):
    n0 = len(self.greens_log)
    _orig(self, net, time_s, state=state, simulator=simulator)
    if len(self.greens_log) > n0:
        g = min(min(x) for (_, _, x) in self.greens_log[n0:])
        cur = getattr(self, "_gmin_seen", np.inf)
        if g < cur:
            self._gmin_seen = g
            with open(LOG, "a") as f:
                f.write(f"{TAG}\t{id(self)}\t{os.getpid()}\tC={self.cycle_s}\tL={self.lost_time_s}\tg={g:.3f}\tt={time_s}\n")
C.update = update
script = sys.argv[1]
sys.argv = sys.argv[1:]
runpy.run_path(script, run_name="__main__")
