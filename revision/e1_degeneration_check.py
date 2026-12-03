"""E1 (Section V): degeneration check against an independent single-class CTM.

A textbook single-class CTM (Daganzo 1994/1995) is written here from scratch,
without importing any MIXSim code, for the isolated intersection. With 0% CAV
(or 100% CAV) MIXSim must reduce to this model with a fixed triangular FD.
"""
import numpy as np
import pandas as pd
from rev_common import make_isolated, measure


def standard_ctm(tau, *, L=5.0, vf=8.33, dx=100.0, dt=5.0, peak=850.0, green=50.0):
    Q = vf / (vf * tau + L)            # veh/s, fixed capacity
    w = L / tau                        # m/s, fixed backward wave speed
    N = dx / L                         # veh per cell at jam
    nc = 4
    # links: 0 = O1->N, 1 = O2->N, 2 = N->D3, 3 = N->D4
    n = np.zeros((4, nc)); b = np.zeros(2)

    def a(t):  # smooth trapezoid identical to the manuscript (veh/h)
        def ss(r):
            r = min(1, max(0, r)); return r * r * (3 - 2 * r)
        if t < 1200: return peak * ss(t / 1200)
        if t < 2400: return peak
        if t < 3600: return peak * (1 - ss((t - 2400) / 1200))
        return 0.0

    S = lambda x: np.minimum(vf * dt / dx * x, Q * dt)
    R = lambda x: np.minimum(Q * dt, w * dt / dx * (N - x))
    t, tot = 0.0, [0.0]
    while True:
        s, r = S(n), R(n)
        y = np.minimum(s[:, :-1], r[:, 1:])                      # interior
        if t < 3600:
            b += a(t) * dt / 3600
        entry = np.minimum(b, r[:2, 0])                          # origins
        ph1 = (t % (2 * green)) < green
        f13 = min(s[0, -1], r[2, 0]) if ph1 else 0.0             # signal
        f24 = min(s[1, -1], r[3, 0]) if not ph1 else 0.0
        exits = s[2:, -1]                                        # destinations
        out = np.zeros_like(n); inn = np.zeros_like(n)
        out[:, :-1] += y; inn[:, 1:] += y
        inn[:2, 0] += entry; b -= entry
        out[0, -1] += f13; inn[2, 0] += f13
        out[1, -1] += f24; inn[3, 0] += f24
        out[2:, -1] += exits
        n = n + inn - out
        t += dt
        tot.append(n.sum() + b.sum())
        if t >= 3600 and tot[-1] <= 1e-4:
            break
    tot = np.array(tot)
    return dict(TTS=tot.sum() * dt / 3600, PA=tot.max(), CT=(t - 3600) / 60), tot



if __name__ == "__main__":
    rows = []
    for share, tau in [(0.0, 3.0), (1.0, 0.9)]:
        ref, ref_ts = standard_ctm(tau)
        mx, ts = measure(make_isolated(share))
        mix_ts = (ts["physical_vehicles"] + ts["virtual_queue"]).to_numpy()
        k = min(len(mix_ts), len(ref_ts))
        rows.append(dict(case=f"{int(share*100)}% CAV (tau={tau}s)",
                         TTS_standardCTM=ref["TTS"], TTS_MIXSim=mx["TTS"],
                         PA_standardCTM=ref["PA"], PA_MIXSim=mx["PA"],
                         CT_standardCTM=ref["CT"], CT_MIXSim=mx["CT"],
                         max_abs_state_diff_veh=float(np.max(np.abs(mix_ts[:k] - ref_ts[:k])))))
    df = pd.DataFrame(rows)
    print(df.to_string(index=False))
    df.to_csv("out/e1_degeneration.csv", index=False)
