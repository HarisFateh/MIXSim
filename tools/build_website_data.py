#!/usr/bin/env python3
"""Simulate the replays shown on the MIXSim website and write docs/data/.

For each network (4x4 grid and two-intersection corridor of the paper, and the
ring-radial city of examples/ring_radial_city.py), each signal controller
(FT, DPFT, MP) and each CAV share (0, 25, 50, 75, 100 %), the cell densities and
CAV shares are stored once per minute, together with the network time series
and the performance measures.  Usage:

    python tools/build_website_data.py [--processes N]
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "revision", ROOT / "examples"):
    sys.path.insert(0, str(p))

OUT = ROOT / "docs" / "data"
SHARES = (0.0, 0.25, 0.5, 0.75, 1.0)
CONTROLLERS = ("ft", "dpft", "mp")
NETWORKS = ("grid", "corridor", "city")
FRAME_S = 60.0


def make(network, share, controller):
    if network == "city":
        from ring_radial_city import build_city_simulation
        return build_city_simulation(share, controller)
    import rev_common as R
    if network == "grid":
        return R.make_grid(share, controller=controller, mp_weights="tau")
    import e12_robustness as E
    return E.make_corridor(share, controller)


def geometry(sim):
    net = sim.raw_network
    ids = sorted(net.nodes)
    nodes = [dict(n=net.nodes[i].node_name, x=round(float(net.nodes[i].x), 1), y=round(float(net.nodes[i].y), 1),
                  t=net.nodes[i].node_type.name[0]) for i in ids]
    index = {i: k for k, i in enumerate(ids)}
    c = sim.net
    links = []
    for lid in sorted(net.links):
        l = net.links[lid]
        links.append([index[l.from_node], index[l.to_node], [int(x) for x in c.link_cells[lid]]])
    return dict(nodes=nodes, links=links, n_cells=int(c.n_cells))


def run(job):
    from studies.common import run_and_measure
    network, share, controller = job
    sim = make(network, share, controller)
    m, ts, hist = run_and_measure(sim, max_clearance_s=4 * 3600.0)
    stride = int(round(FRAME_S / sim.dt))
    t = np.asarray(hist.time_s)
    end_t = float(ts["time_s"].iloc[-1])
    keep = [k for k in range(0, len(t), stride) if t[k] <= end_t + 1e-9]
    L_km = np.asarray(sim.net.cell_length_m, float) / 1000.0
    dens, cav = [], []
    for k in keep:
        cs = np.asarray(hist.cell_state[k], float)  # cells x classes [veh]
        tot = cs.sum(axis=1)
        d = np.clip(np.rint(tot / L_km / 200.0 * 255.0), 0, 255).astype(np.uint8)
        share_c = np.where(tot > 1e-6, cs[:, 1] / np.maximum(tot, 1e-12), np.nan)
        s8 = np.where(np.isnan(share_c), 255, np.clip(np.rint(share_c * 250.0), 0, 250)).astype(np.uint8)
        dens.append(d); cav.append(s8)
    total = (ts["physical_vehicles"].astype(float) + ts["virtual_queue"].astype(float)).to_numpy()
    tsec = ts["time_s"].astype(float).to_numpy()
    sel = [i for i in range(len(tsec)) if i % stride == 0]
    rec = dict(network=network, share=share, controller=controller,
               TTS=round(m.tts_veh_h, 2), PA=round(m.pa_veh, 1), CT=round(m.clearance_time_min, 2), cleared=m.cleared,
               frame_s=FRAME_S, n_frames=len(keep),
               density=base64.b64encode(np.stack(dens).tobytes()).decode(),
               cav=base64.b64encode(np.stack(cav).tobytes()).decode(),
               system=[round(float(total[i]), 1) for i in sel],
               queue=[round(float(ts["virtual_queue"].iloc[i]), 1) for i in sel])
    return network, geometry(sim), rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--processes", type=int, default=None)
    ap.add_argument("--networks", nargs="*", default=list(NETWORKS))
    a = ap.parse_args()
    jobs = [(n, s, c) for n in a.networks for c in CONTROLLERS for s in SHARES]
    OUT.mkdir(parents=True, exist_ok=True)
    meta_path = OUT / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {"networks": {}}
    with Pool(a.processes, maxtasksperchild=1) as pool:
        for network, geom, rec in pool.imap_unordered(run, jobs):
            (OUT / network).mkdir(exist_ok=True)
            name = f"{rec['controller']}_{int(round(rec['share'] * 100))}.json"
            (OUT / network / name).write_text(json.dumps(rec, separators=(",", ":")))
            entry = meta["networks"].setdefault(network, {"geometry": geom, "runs": {}})
            entry["geometry"] = geom
            entry["runs"][name[:-5]] = {k: rec[k] for k in ("TTS", "PA", "CT", "cleared")}
            print(network, name, rec["TTS"], rec["n_frames"], flush=True)
            meta_path.write_text(json.dumps(meta, separators=(",", ":")))


if __name__ == "__main__":
    main()
