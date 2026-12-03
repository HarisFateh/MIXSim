"""E16: state-based comparison metrics (density and flow RMSE over all cells/links and times).

(a) MIXSim vs independent single-class CTM (isolated intersection, 0% and 100% CAV)
(b) equal demand-weighted time gap: (50% CAV, 0.6 s) vs (100% CAV, 1.8 s), grid, MP
(c) composition of empty cells: pi0 = 0 and 1 vs the default (largest capacity), grid, MP
(d) heterogeneous vs homogeneous composition (same network-wide share), grid, FT and MP
(e) discretization: link density/outflow at 200 m and 100 m vs 50 m, grid, 5 demand seeds
    (e: 10 s windows, e60: 60 s cycle averages as reported in the paper)
"""
import json, os, sys
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import rev_common as R
from rev_common import make_grid, make_isolated, measure

OUT = os.path.join(os.path.dirname(__file__), "out", "e16_state_metrics.json")

# ---------------------------------------------------------------- extraction
def cell_density(sim):
    """[T, cells] density in veh/km."""
    L = np.asarray(sim.net.cell_length_m, float)
    return np.array([cs.sum(axis=1) / L * 1000.0 for cs in sim.history.cell_state])

def boundary_flows(sim):
    """dict key -> [T] flow in veh/h (entry, interior, movement, exit)."""
    h, dt = sim.history, sim.dt
    keys = set()
    for k in range(len(h.time_s)):
        keys |= {f"e{a}" for a in h.entry_flow[k]} | {f"i{a}" for a in h.interior_flow[k]}
        keys |= {f"m{a}" for a in h.movement_flow[k]} | {f"x{a}" for a in h.exit_flow[k]}
    out = {key: np.zeros(len(h.time_s)) for key in keys}
    for k in range(len(h.time_s)):
        for src, p in ((h.entry_flow, "e"), (h.interior_flow, "i"), (h.movement_flow, "m"), (h.exit_flow, "x")):
            for a, v in src[k].items():
                out[f"{p}{a}"][k] = v * 3600.0 / dt
    return out

def rmse_pair(simA, simB):
    dA, dB = cell_density(simA), cell_density(simB)
    T = min(len(dA), len(dB))
    rd = float(np.sqrt(np.mean((dA[:T] - dB[:T]) ** 2)))
    md = float(np.max(np.abs(dA[:T] - dB[:T])))
    fA, fB = boundary_flows(simA), boundary_flows(simB)
    keys = sorted(set(fA) | set(fB))
    z = np.zeros(T)
    D = np.array([(fA.get(k, z)[:T] if k in fA else z) - (fB.get(k, z)[:T] if k in fB else z) for k in keys])
    rf = float(np.sqrt(np.mean(D ** 2)))
    mf = float(np.max(np.abs(D)))
    return dict(rmse_density_vehkm=rd, max_density_vehkm=md, rmse_flow_vehh=rf, max_flow_vehh=mf,
                mean_density_vehkm=float(np.mean(dA[:T])), mean_flow_vehh=float(np.mean([np.mean(v[:T]) for v in fA.values()])))

# ---------------------------------------------------------------- (a)
def standard_ctm_states(tau, *, L=5.0, vf=8.33, dx=100.0, dt=5.0, peak=850.0, green=50.0):
    Q = vf / (vf * tau + L); w = L / tau; N = dx / L; nc = 4
    n = np.zeros((4, nc)); b = np.zeros(2)
    def a(t):
        def ss(r):
            r = min(1, max(0, r)); return r * r * (3 - 2 * r)
        if t < 1200: return peak * ss(t / 1200)
        if t < 2400: return peak
        if t < 3600: return peak * (1 - ss((t - 2400) / 1200))
        return 0.0
    S = lambda x: np.minimum(vf * dt / dx * x, Q * dt)
    Rr = lambda x: np.minimum(Q * dt, w * dt / dx * (N - x))
    t = 0.0
    dens = [n.flatten() / dx * 1000.0]
    flows = [np.zeros(4 * 3 + 2 + 2 + 2)]
    while True:
        s, r = S(n), Rr(n)
        y = np.minimum(s[:, :-1], r[:, 1:])
        if t < 3600: b += a(t) * dt / 3600
        entry = np.minimum(b, r[:2, 0])
        ph1 = (t % (2 * green)) < green
        f13 = min(s[0, -1], r[2, 0]) if ph1 else 0.0
        f24 = min(s[1, -1], r[3, 0]) if not ph1 else 0.0
        exits = s[2:, -1]
        out = np.zeros_like(n); inn = np.zeros_like(n)
        out[:, :-1] += y; inn[:, 1:] += y
        inn[:2, 0] += entry; b -= entry
        out[0, -1] += f13; inn[2, 0] += f13
        out[1, -1] += f24; inn[3, 0] += f24
        out[2:, -1] += exits
        n = n + inn - out; t += dt
        dens.append(n.flatten() / dx * 1000.0)
        flows.append(np.concatenate([y.flatten(), entry, [f13, f24], exits]) * 3600.0 / dt)
        if t >= 3600 and n.sum() + b.sum() <= 1e-4: break
    return np.array(dens), np.array(flows)

def job_a(case):
    share, tau = case
    sim = make_isolated(share); measure(sim)
    dm = cell_density(sim)
    f = boundary_flows(sim)
    # MIXSim keys -> same order as standard_ctm flows: interior links 1..4 boundaries 1..3, entry 1,2, movements 1,2, exits 3,4
    T0 = len(dm)
    order = [f"i{l}:{b}" for l in (1, 2, 3, 4) for b in (1, 2, 3)] + ["e1", "e2"]
    mids = sorted(int(k[1:]) for k in f if k.startswith("m"))
    order += [f"m{m}" for m in mids] + ["x3", "x4"]
    fm = np.array([f.get(k, np.zeros(T0)) for k in order]).T
    dr, fr = standard_ctm_states(tau)
    T = min(len(dm), len(dr))
    return dict(case=f"{int(share*100)}% CAV",
                rmse_density_vehkm=float(np.sqrt(np.mean((dm[:T] - dr[:T]) ** 2))),
                max_density_vehkm=float(np.max(np.abs(dm[:T] - dr[:T]))),
                rmse_flow_vehh=float(np.sqrt(np.mean((fm[:T] - fr[:T]) ** 2))),
                max_flow_vehh=float(np.max(np.abs(fm[:T] - fr[:T]))),
                mean_density_vehkm=float(dm[:T].mean()), mean_flow_vehh=float(fm[:T].mean()))

# ---------------------------------------------------------------- (b), (c)
def job_b(_):
    A = make_grid(0.5, tau_cav=0.6, controller="mp", mp_weights="tau", capacity_weighted=False); measure(A)
    B = make_grid(1.0, tau_cav=1.8, controller="mp", mp_weights="tau", capacity_weighted=False); measure(B)
    return dict(case="tau_bar=1.8 s", **rmse_pair(A, B))

def job_c(a):
    share, pi0 = a
    A = make_grid(share, controller="mp"); measure(A)
    B = make_grid(share, controller="mp", pi0_share=pi0); measure(B)
    return dict(case=f"share={share}, pi0={pi0}", **rmse_pair(A, B))

# ---------------------------------------------------------------- (d)
def job_d(a):
    import e11_heterogeneous_composition as H
    name, ctl = a
    fn, share = H.CASES[name]
    hom = make_grid(share, controller=ctl, mp_weights="tau", capacity_weighted=False); measure(hom)
    orig = H.C.add_grid_demand
    H.C.add_grid_demand = H.hetero_demand(fn)
    try:
        het = make_grid(share, controller=ctl, mp_weights="tau", capacity_weighted=False)
    finally:
        H.C.add_grid_demand = orig
    measure(het)
    # link CAV share and link capacity (time average over loaded steps, by link)
    net = het.net; tau = np.array([3.0, 0.9]); vf, Lv = 8.33, 5.0
    shares, caps = {}, {}
    for l, cells in net.link_cells.items():
        X = np.array([cs[cells, :].sum(axis=0) for cs in het.history.cell_state])  # [T, class]
        tot = X.sum(axis=1); m = tot > 1.0
        if m.sum() < 10: continue
        p = X[m, 1].sum() / tot[m].sum()
        tb = (X[m] @ tau) / tot[m]
        shares[l] = float(p); caps[l] = float(np.mean(vf / (vf * tb + Lv)) * 3600)
    return dict(case=name, controller=ctl, network_share=share, **rmse_pair(het, hom),
                link_cav_share_min=min(shares.values()), link_cav_share_max=max(shares.values()),
                link_cap_min=min(caps.values()), link_cap_max=max(caps.values()))

# ---------------------------------------------------------------- (e)
def link_series(sim, window=10.0):
    h, dt, net = sim.history, sim.dt, sim.net
    step = int(round(window / dt))
    links = sorted(net.link_cells)
    length = {l: float(sum(net.cell_length_m[c] for c in net.link_cells[l])) for l in links}
    mfrom = {net.movement_index_to_id[m]: int(net.movement_from_link[m]) for m in range(net.n_movements)}
    T = len(h.time_s)
    dens = np.array([[h.cell_state[k][net.link_cells[l], :].sum() / length[l] * 1000.0 for l in links]
                     for k in range(0, T, step)])
    out = np.zeros((T, len(links))); idx = {l: i for i, l in enumerate(links)}
    for k in range(T):
        for mid, v in h.movement_flow[k].items(): out[k, idx[mfrom[mid]]] += v
        for l, v in h.exit_flow[k].items(): out[k, idx[l]] += v
    nwin = (T - 1) // step
    flow = np.array([out[1 + w * step: 1 + (w + 1) * step].sum(axis=0) / window * 3600.0 for w in range(nwin)])
    return dens, flow

def link_series_avg(sim, window=60.0):
    h, dt, net = sim.history, sim.dt, sim.net
    step = int(round(window / dt))
    links = sorted(net.link_cells)
    length = {l: float(sum(net.cell_length_m[c] for c in net.link_cells[l])) for l in links}
    mfrom = {net.movement_index_to_id[m]: int(net.movement_from_link[m]) for m in range(net.n_movements)}
    T = len(h.time_s); idx = {l: i for i, l in enumerate(links)}
    dens = np.array([[h.cell_state[k][net.link_cells[l], :].sum() / length[l] * 1000.0 for l in links] for k in range(T)])
    out = np.zeros((T, len(links)))
    for k in range(T):
        for mid, v in h.movement_flow[k].items(): out[k, idx[mfrom[mid]]] += v
        for l, v in h.exit_flow[k].items(): out[k, idx[l]] += v
    nwin = (T - 1) // step
    D = np.array([dens[1 + w * step: 1 + (w + 1) * step].mean(axis=0) for w in range(nwin)])
    F = np.array([out[1 + w * step: 1 + (w + 1) * step].sum(axis=0) / window * 3600.0 for w in range(nwin)])
    return D, F

def job_e60(a):
    import e14_discretization_seeds as E
    share, ctrl, seed = a
    res = {}
    for dx, dt in E.RES:
        sim = make_grid(share, controller=ctrl, dx=dx, dt=dt, demand_fn=E.demand_fn_for(seed))
        measure(sim)
        res[dx] = link_series_avg(sim)
    ref_d, ref_f = res[50.0]
    row = dict(cav_share=share, controller=ctrl, seed=seed)
    for dx in (200.0, 100.0):
        d, f = res[dx]
        T = min(len(d), len(ref_d))
        row[f"rmse_density_{int(dx)}"] = float(np.sqrt(np.mean((d[:T] - ref_d[:T]) ** 2)))
        row[f"rmse_flow_{int(dx)}"] = float(np.sqrt(np.mean((f[:T] - ref_f[:T]) ** 2)))
    row["mean_density_50"] = float(ref_d[ref_d > 1e-3].mean())
    row["mean_flow_50"] = float(ref_f[ref_f > 1e-3].mean())
    return row

def job_e(a):
    import e14_discretization_seeds as E
    share, ctrl, seed = a
    res = {}
    for dx, dt in E.RES:
        sim = make_grid(share, controller=ctrl, dx=dx, dt=dt, demand_fn=E.demand_fn_for(seed))
        measure(sim)
        res[dx] = link_series(sim)
    ref_d, ref_f = res[50.0]
    row = dict(cav_share=share, controller=ctrl, seed=seed)
    for dx in (200.0, 100.0):
        d, f = res[dx]
        T = min(len(d), len(ref_d)); Tf = min(len(f), len(ref_f))
        row[f"rmse_density_{int(dx)}"] = float(np.sqrt(np.mean((d[:T] - ref_d[:T]) ** 2)))
        row[f"rmse_flow_{int(dx)}"] = float(np.sqrt(np.mean((f[:Tf] - ref_f[:Tf]) ** 2)))
    loaded = ref_d > 1e-3
    row["mean_density_50"] = float(ref_d[loaded].mean())
    row["mean_flow_50"] = float(ref_f[ref_f > 1e-3].mean())
    return row

if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    parts = sys.argv[1:] or ["a", "b", "c", "d", "e", "e60"]
    res = json.load(open(OUT)) if os.path.exists(OUT) else {}
    with Pool() as pool:
        if "a" in parts: res["a"] = pool.map(job_a, [(0.0, 3.0), (1.0, 0.9)])
        if "b" in parts: res["b"] = pool.map(job_b, [0])
        if "c" in parts: res["c"] = pool.map(job_c, [(s, p) for s in (0.25, 0.5, 0.75) for p in (0.0, 1.0)])
        if "d" in parts:
            import e11_heterogeneous_composition as H
            res["d"] = pool.map(job_d, [(n, c) for n in H.CASES for c in ("ft", "mp")])
        if "e" in parts:
            res["e"] = pool.map(job_e, [(s, c, k) for s in (0.25, 0.5, 0.75) for c in ("ft", "dpft", "mp") for k in (1, 2, 3, 4, 5)])
        if "e60" in parts:
            res["e60"] = pool.map(job_e60, [(s, c, k) for s in (0.25, 0.5, 0.75) for c in ("ft", "dpft", "mp") for k in (1, 2, 3, 4, 5)])
        json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k in parts}, indent=1)[:6000])
