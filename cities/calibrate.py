#!/usr/bin/env python3
"""Demand calibration for the OpenStreetMap cities.

OSM has no travel demand, so the synthetic trip table of each city is scaled
until the all-HDV case under Max Pressure is congested but still clears, the
same target used for the Berlin networks (TTS about 1.6 to 2.2 times its
free-flow value).

    python cities/calibrate.py --list                    # calibration runs
    python cities/calibrate.py --task 3 --ntask 12        # runs 3, 15, 27, ... (Slurm array)
    python cities/calibrate.py --select                   # write cities/base_scales.json

The free-flow TTS is estimated from the lightest run (scale 0.3), where
congestion is negligible, as TTS(0.3) / 0.3 per unit of demand.  Among the
runs that clear with a clearance time of at most 30 min, the base scale is the
one whose TTS ratio is closest to 1.9.
"""
from __future__ import annotations

import argparse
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

SCALES = [0.3, 0.6, 0.8, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
TARGET_RATIO = 1.9
OUT = HERE / "calibration"


def runs() -> list[tuple[str, float]]:
    return [(c, s) for c in X.cities("osm") for s in SCALES]


def run_one(city: str, scale: float) -> Path:
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{city}_s{scale:.2f}.json"
    if path.exists():
        return path
    t0 = time.time()
    sim = S.make_sim(city, 0.0, "mp", demand_scale=scale, history="light")
    n_demand = int(round(S.DEMAND_S / sim.dt))
    hist = sim.run(n_demand, flush_time_s=3 * 3600.0, flush_clearance_tol=1e-4)
    t = np.asarray(hist.time_s)
    total = np.array([sum(d.values()) for d in hist.link_vehicle_count]) + np.asarray(hist.virtual_queue_total)
    after = np.where((t >= S.DEMAND_S) & (total <= 1e-4))[0]
    cleared = bool(after.size)
    end = int(after[0]) if cleared else len(t) - 1
    rec = dict(city=city, scale=scale, TTS=float(total[: end + 1].sum() * sim.dt / 3600.0), PA=float(total[: end + 1].max()),
               CT=max(0.0, (float(t[end]) - S.DEMAND_S) / 60.0), cleared=cleared, runtime_s=round(time.time() - t0, 1))
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec))
    os.replace(tmp, path)
    return path


def select(city: str) -> dict:
    recs = {}
    for p in OUT.glob(f"{city}_s*.json"):
        r = json.loads(p.read_text())
        recs[r["scale"]] = r
    if 0.3 not in recs:
        raise SystemExit(f"{city}: the scale 0.3 run is missing, rerun the calibration")
    ff = recs[0.3]["TTS"] / 0.3
    for s, r in recs.items():
        r["ratio"] = r["TTS"] / (ff * s)
    ok = [r for r in recs.values() if r["cleared"] and r["CT"] <= 30.0 and r["scale"] >= 0.6]
    if ok:
        best = min(ok, key=lambda r: abs(r["ratio"] - TARGET_RATIO))
    else:  # nothing congested enough clears: take the largest scale that clears
        cl = [r for r in recs.values() if r["cleared"]]
        best = max(cl, key=lambda r: r["scale"])
    return dict(base_scale=best["scale"], ratio=round(best["ratio"], 3), TTS=round(best["TTS"], 1),
                CT=round(best["CT"], 1), runs={f"{s:.2f}": dict(TTS=round(r["TTS"], 1), ratio=round(r["ratio"], 3),
                                                              CT=round(r["CT"], 1), cleared=r["cleared"]) for s, r in sorted(recs.items())})


def select_all() -> dict:
    out = {c: select(c) for c in X.cities("osm")}
    tmp = X.BASE_FILE.with_suffix(f".{os.getpid()}.{time.time_ns()}.tmp")  # unique: array tasks may select at the same time
    tmp.write_text(json.dumps(out, indent=1))
    os.replace(tmp, X.BASE_FILE)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--task", type=int)
    ap.add_argument("--ntask", type=int, default=1)
    ap.add_argument("--select", action="store_true")
    a = ap.parse_args()
    R = runs()
    if a.list:
        for i, (c, s) in enumerate(R):
            print(i, c, s)
    if a.task is not None:
        for i in range(a.task, len(R), a.ntask):
            t0 = time.time()
            print(f"calibration {i}: {R[i]} -> {run_one(*R[i])} ({time.time() - t0:.0f} s)", flush=True)
    if a.select:
        for c, r in select_all().items():
            print(f"{c}: base scale {r['base_scale']} (TTS ratio {r['ratio']}, CT {r['CT']} min)")


if __name__ == "__main__":
    main()
