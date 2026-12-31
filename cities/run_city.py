#!/usr/bin/env python3
"""Run MIXSim city jobs and store one compact JSON result per job.

    python cities/run_city.py --job 12               # one job by index
    python cities/run_city.py --array-task 3 --per-task 4   # jobs 12-15 (Slurm array)
    python cities/run_city.py --list                 # print all jobs
    python cities/run_city.py --set osm --count      # number of jobs for the OpenStreetMap cities

Results go to ``cities/results/<city>/<job name>.json`` (or ``--out``).  A job
whose result exists is skipped, so an interrupted batch can be resubmitted.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "src")]

import experiments as X  # noqa: E402
import scenarios as S  # noqa: E402

MAX_CLEARANCE_S = 3 * 3600.0
FRAME_S = 60.0


def geometry(sim) -> dict:
    net = sim.raw_network
    ids = sorted(net.nodes)
    index = {i: k for k, i in enumerate(ids)}
    nodes = [dict(n=net.nodes[i].node_name, x=round(float(net.nodes[i].x), 1), y=round(float(net.nodes[i].y), 1),
                  t=net.nodes[i].node_type.name[0]) for i in ids]
    links = [[index[l.from_node], index[l.to_node], [int(c) for c in sim.net.link_cells[lid]],
              float(sim.net.cell_lanes[sim.net.link_cells[lid][0]])] for lid, l in sorted(net.links.items())]
    return dict(nodes=nodes, links=links, n_cells=int(sim.net.n_cells))


def run_job(j: dict, out_dir: Path) -> Path:
    city_dir = out_dir / j["city"]
    city_dir.mkdir(parents=True, exist_ok=True)
    path = city_dir / f"{X.job_name(j)}.json"
    if path.exists():
        return path
    t0 = time.time()
    scale = X.base_scale(j["city"]) * j["demand"]
    sim = S.make_sim(j["city"], j["share"], j["ctl"], tau_cav=j["tau_cav"], demand_scale=scale,
                     lost_time_s=j["lost"], cycle_s=j["cycle"], het=j["het"], history="light")
    n_demand = int(round(S.DEMAND_S / sim.dt))
    hist = sim.run(n_demand, flush_time_s=MAX_CLEARANCE_S, flush_clearance_tol=1e-4)
    dt = sim.dt
    t = np.asarray(hist.time_s)
    phys = np.array([sum(d.values()) for d in hist.link_vehicle_count])
    queue = np.asarray(hist.virtual_queue_total)
    total = phys + queue
    after = np.where((t >= S.DEMAND_S) & (total <= 1e-4))[0]
    cleared = bool(after.size)
    end = int(after[0]) if cleared else len(t) - 1
    sl = slice(0, end + 1)
    entered = float(sum(sum(d.values()) for d in hist.entry_flow[sl]))
    exited = float(sum(sum(d.values()) for d in hist.exit_flow[sl]))
    cls = np.stack(hist.cell_state[: end + 1])           # time x cells x classes [veh]
    L_km = np.asarray(sim.net.cell_length_m) / 1000.0
    lanes = np.asarray(sim.net.cell_lanes)
    tts_cls = (cls.sum(axis=1) * dt / 3600.0).sum(axis=0)  # physical TTS per class [veh h]
    # free flow time of the vehicles that completed their trips is not tracked per vehicle here;
    # the delay proxy is TTS minus the free flow travel time of the physical vehicles
    link_cells = sim.net.link_cells
    link_ids = sorted(link_cells)
    veh_link = np.stack([cls[:, link_cells[l], :].sum(axis=(1, 2)) for l in link_ids], axis=1)  # time x links
    link_len = np.array([float(np.sum(np.asarray(sim.net.cell_length_m)[link_cells[l]])) for l in link_ids])
    link_lanes = np.array([float(lanes[link_cells[l][0]]) for l in link_ids])
    link_dens = veh_link / (link_len[None, :] / 1000.0) / link_lanes[None, :]  # veh/km/lane
    stride = int(round(FRAME_S / dt))
    rec = dict(
        job=j, name=X.job_name(j), demand_scale=scale, dt=dt,
        TTS=float(total[sl].sum() * dt / 3600.0), PA=float(total[sl].max()),
        CT=max(0.0, (float(t[end]) - S.DEMAND_S) / 60.0), cleared=cleared,
        TTS_queue=float(queue[sl].sum() * dt / 3600.0),
        TTS_hdv_phys=float(tts_cls[0]), TTS_cav_phys=float(tts_cls[1]),
        entered=entered, exited=exited,
        max_residual=float(np.max(np.abs(np.asarray(hist.residual[sl])))),
        series=dict(t_min=[round(float(x) / 60.0, 2) for x in t[sl][::stride]],
                    system=[round(float(x), 2) for x in total[sl][::stride]],
                    queue=[round(float(x), 2) for x in queue[sl][::stride]]),
        links=dict(mean_density=[round(float(x), 2) for x in link_dens.mean(axis=0)],
                   max_density=[round(float(x), 2) for x in link_dens.max(axis=0)],
                   veh_hours=[round(float(x), 3) for x in (veh_link.sum(axis=0) * dt / 3600.0)]),
        runtime_s=round(time.time() - t0, 1), n_commodities=int(sim.n_commodities), n_cells=int(sim.net.n_cells),
    )
    if j.get("frames"):
        keep = list(range(0, end + 1, stride))
        tot = cls[keep].sum(axis=2)
        dens = np.clip(np.rint(tot / L_km[None, :] / lanes[None, :] / (1000.0 / S.L_V) * 255.0), 0, 255).astype(np.uint8)
        with np.errstate(invalid="ignore", divide="ignore"):
            sh = np.where(tot > 1e-6, cls[keep][:, :, 1] / np.maximum(tot, 1e-12), np.nan)
        mix = np.where(np.isnan(sh), 255, np.clip(np.rint(sh * 250.0), 0, 250)).astype(np.uint8)
        rec["frames"] = dict(frame_s=FRAME_S, n=len(keep), density=base64.b64encode(dens.tobytes()).decode(),
                             cav=base64.b64encode(mix.tobytes()).decode())
        geo = city_dir / "geometry.json"
        if not geo.exists():
            meta = dict(S.CITIES[j["city"]].get("meta") or dict(source="TNTP (Jahn et al. 2005)", country="Germany"))
            geo.write_text(json.dumps(dict(geometry(sim), stats=dict(S.city_model(j["city"]).stats, base_scale=X.base_scale(j["city"])),
                                           title=S.city_model(j["city"]).title, meta=meta), separators=(",", ":")))
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, separators=(",", ":")))
    os.replace(tmp, path)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=int, nargs="*")
    ap.add_argument("--array-task", type=int, default=None)
    ap.add_argument("--per-task", type=int, default=1)
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--count", action="store_true", help="print the number of jobs and exit")
    ap.add_argument("--set", default="berlin", choices=["berlin", "osm", "all"], help="which cities (job ids are per set)")
    a = ap.parse_args()
    J = X.jobs(a.set)
    if a.count:
        print(len(J))
        return
    if a.list:
        for j in J:
            print(j["id"], X.job_name(j))
        return
    ids = a.job or []
    if a.array_task is not None:
        ids = list(range(a.array_task * a.per_task, min(len(J), (a.array_task + 1) * a.per_task)))
    for i in ids:
        t0 = time.time()
        p = run_job(J[i], Path(a.out))
        print(f"job {i} {X.job_name(J[i])} -> {p} ({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
