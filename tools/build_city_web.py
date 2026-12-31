#!/usr/bin/env python3
"""Copy city results into the project page and write its index and thumbnails.

    python tools/build_city_web.py --web cities/analysis/web --analysis cities/analysis

Writes docs/data/cities/ (geometry, replays, runs.json, index.json, figures,
tables, report.md) and docs/assets/cities/<city>.png thumbnails for the home
page.  Existing cities are kept, so results of different batches can be added
one after the other.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ORDER = ["friedrichshain", "prenzlauerberg", "mitte", "tiergarten", "barcelona", "athens", "sanfrancisco", "shanghai"]
LABEL = {"friedrichshain": "Friedrichshain", "prenzlauerberg": "Prenzlauer Berg", "mitte": "Mitte", "tiergarten": "Tiergarten",
         "barcelona": "Barcelona", "athens": "Athens", "sanfrancisco": "San Francisco", "shanghai": "Shanghai"}
BERLIN_BASE = {"friedrichshain": 1.5, "prenzlauerberg": 1.25, "mitte": 1.5, "tiergarten": 2.0}


def thumbnail(geo: dict, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    N = geo["nodes"]
    fig, ax = plt.subplots(figsize=(4, 3), dpi=150)
    cols = ["#9FB3CD", "#6F8DB5", "#3F679C", "#0B2F6B"]
    for a, b, _, lanes in geo["links"]:
        if N[a]["n"][0] == "N" and N[b]["n"][0] == "N":
            ax.plot([N[a]["x"], N[b]["x"]], [N[a]["y"], N[b]["y"]], color=cols[min(3, int(round(lanes)) - 1)],
                    lw=0.5 + 0.45 * lanes, solid_capstyle="round")
    sx = [n["x"] for n in N if n["t"] == "S"]; sy = [n["y"] for n in N if n["t"] == "S"]
    ax.scatter(sx, sy, s=7, facecolor="white", edgecolor="#0B2F6B", lw=0.7, zorder=3)
    ax.set_aspect("equal"); ax.axis("off")
    fig.subplots_adjust(0.02, 0.02, 0.98, 0.98)
    fig.savefig(path, transparent=True)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--web", default=str(ROOT / "cities/analysis/web"))
    ap.add_argument("--analysis", default=str(ROOT / "cities/analysis"))
    a = ap.parse_args()
    web, ana = Path(a.web), Path(a.analysis)
    out = DOCS / "data/cities"
    out.mkdir(parents=True, exist_ok=True)
    (DOCS / "assets/cities").mkdir(parents=True, exist_ok=True)
    for d in sorted(p for p in web.iterdir() if p.is_dir()):
        if (out / d.name).exists():
            shutil.rmtree(out / d.name)
        shutil.copytree(d, out / d.name)
    # runs: merge with the runs already on the page (other batches)
    new = json.loads((web / "runs.json").read_text())
    cities_new = {r["city"] for r in new}
    old = json.loads((out / "runs.json").read_text()) if (out / "runs.json").exists() else []
    runs = [r for r in old if r["city"] not in cities_new] + new
    (out / "runs.json").write_text(json.dumps(runs, separators=(",", ":")))
    for sub in ("figures", "tables"):
        if (ana / sub).exists():
            (out / sub).mkdir(exist_ok=True)
            for f in (ana / sub).iterdir():
                shutil.copy(f, out / sub / f.name)
    if (ana / "report.md").exists():
        shutil.copy(ana / "report.md", out / "report.md")
    # index
    present = [c for c in ORDER if (out / c / "geometry.json").exists()]
    present += sorted(p.name for p in out.iterdir() if p.is_dir() and (p / "geometry.json").exists() and p.name not in ORDER)
    index = []
    for c in present:
        g = json.loads((out / c / "geometry.json").read_text())
        meta = g.get("meta") or {}
        osm = meta.get("source") == "OpenStreetMap"
        st = g["stats"]
        index.append(dict(id=c, label=LABEL.get(c, c.title()), title=g.get("title", c), group="osm" if osm else "berlin",
                          country=meta.get("country", "Germany"), demand="synthetic" if osm else "real",
                          signals=meta.get("signal_source", "inferred") if osm else "inferred",
                          base_scale=st.get("base_scale", BERLIN_BASE.get(c, 1.0)),
                          runs=sum(1 for r in runs if r["city"] == c)))
        thumbnail(g, DOCS / "assets/cities" / f"{c}.png")
    (out / "index.json").write_text(json.dumps(index, indent=1))
    print("cities on the page:", ", ".join(present))


if __name__ == "__main__":
    main()
