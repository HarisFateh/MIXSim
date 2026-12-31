"""Experiment design for the real city networks.

Every job is one MIXSim run.  The design mirrors the numerical study of the
IEEE Access paper and applies it to real city networks: the four Berlin
districts (TNTP data) and the cities built from OpenStreetMap by
``cities/osm_city.py``:

E1  CAV penetration x signal control      shares 0-100 %, FT / DPFT / MP
E2  CAV time gap x CAV penetration        tau_CAV 0.6-2.6 s, MP
E3  demand level x CAV penetration        0.6-1.4 x the base demand, FT / MP
E4  spatially heterogeneous composition   three spatial splits of a 50 % share, FT / MP
E5  phase-switching lost time and cycle   5 s per phase change, C = 60/90/120 s, FT / DPFT / MP

``python cities/experiments.py [--set berlin|osm|all]`` prints the number of jobs.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import tntp  # noqa: E402

BERLIN = list(tntp.BERLIN)
SHARES = [0.0, 0.25, 0.5, 0.75, 1.0]

# Base demand multiplier of the trip table per city, chosen so that the 0 % CAV
# case under MP is clearly congested but clears (see cities/README.md).  For
# the OpenStreetMap cities it comes from cities/calibrate.py (base_scales.json).
BASE_SCALE = {"friedrichshain": 1.5, "prenzlauerberg": 1.25, "mitte": 1.5, "tiergarten": 2.0}
BASE_FILE = HERE / "base_scales.json"


def cities(which: str = "berlin") -> list[str]:
    osm = list(tntp.OSM)
    return {"berlin": BERLIN, "osm": osm, "all": BERLIN + osm}[which]


def base_scale(city: str) -> float:
    if city in BASE_SCALE:
        return BASE_SCALE[city]
    if not BASE_FILE.exists():
        import calibrate
        calibrate.select_all()
    return float(json.loads(BASE_FILE.read_text())[city]["base_scale"])


def jobs(which: str = "berlin") -> list[dict]:
    out = []

    def add(**kw):
        kw.setdefault("tau_cav", 0.9)
        kw.setdefault("demand", 1.0)
        kw.setdefault("lost", 0.0)
        kw.setdefault("cycle", 60.0)
        kw.setdefault("het", None)
        kw.setdefault("frames", False)
        out.append(kw)

    for city in cities(which):
        for ctl in ("ft", "dpft", "mp"):
            for s in SHARES:
                add(exp="E1", city=city, share=s, ctl=ctl, frames=True)
        for tau in (0.6, 1.3, 1.8, 2.6):
            for s in SHARES[1:]:
                add(exp="E2", city=city, share=s, ctl="mp", tau_cav=tau)
        for dem in (0.6, 0.8, 1.2, 1.4):
            for s in (0.0, 0.5, 1.0):
                for ctl in ("ft", "mp"):
                    add(exp="E3", city=city, share=s, ctl=ctl, demand=dem)
        for het in ("west", "inner", "long"):
            for ctl in ("ft", "mp"):
                add(exp="E4", city=city, share=0.5, ctl=ctl, het=het, frames=True)
        for cyc in (60.0, 90.0, 120.0):
            for s in (0.0, 0.5, 1.0):
                for ctl in ("ft", "dpft", "mp"):
                    add(exp="E5", city=city, share=s, ctl=ctl, lost=5.0, cycle=cyc)
    for i, j in enumerate(out):
        j["id"] = i
    return out


def job_name(j: dict) -> str:
    parts = [j["exp"], j["city"], j["ctl"], f"s{int(round(j['share'] * 100)):03d}", f"tau{j['tau_cav']:.1f}",
             f"d{j['demand']:.1f}", f"L{int(j['lost'])}", f"C{int(j['cycle'])}"]
    if j["het"]:
        parts.append(j["het"])
    return "_".join(parts)


if __name__ == "__main__":
    J = jobs(sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "berlin")
    from collections import Counter
    print(json.dumps(Counter(j["exp"] for j in J), indent=1), "total", len(J))
