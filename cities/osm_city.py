#!/usr/bin/env python3
"""Build city networks from OpenStreetMap and write them in TNTP format.

Run once on a machine with internet access (the Roihu login node is fine)::

    python cities/osm_city.py --all            # all cities in OSM_CITIES
    python cities/osm_city.py --city barcelona
    python cities/osm_city.py --osm-file area.osm --city test  # offline, from an .osm file

Each city goes to ``cities/data/OSM-<city>/`` with the same four files the
Berlin networks use (``*_net.tntp``, ``*_node.tntp``, ``*_trips.tntp``) plus
``*_signals.txt`` and ``meta.json``, so ``tntp.build_city`` treats both alike.

What comes from OpenStreetMap
* the drivable street network inside a bounding box (trunk to residential
  roads, motorways excluded), with directions and lengths;
* lanes per direction from the ``lanes`` / ``lanes:forward`` tags, or a
  default per road class when the tag is missing;
* traffic signals: a junction where streets cross (three or more approaches,
  or two approaches from different directions, as in a grid of one-way
  streets) is signalized when an OSM ``traffic_signals`` node lies within
  30 m of it.  Where OSM has almost no signals mapped
  (fewer than a quarter of the junctions with three or more approaches), the
  junctions where at least two tertiary or larger roads meet are signalized
  instead and ``meta.json`` says so.

What is synthetic
* OSM has no travel demand.  Zones are (a) gates where streets leave the
  box, grouped by direction, and (b) interior zones from k-means on the
  street junctions.  Trips follow a gravity model: zone weights from the
  lane-km of streets around the zone (gates: lanes of the cut streets), and
  an exponential distance decay with a 1.2 km scale.  The total is scaled
  later (``cities/calibrate.py``) so that the all-HDV case is congested but
  clears, as for Berlin.

Map data (c) OpenStreetMap contributors, ODbL 1.0.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"

# (south, west, north, east) in degrees; about 2-3 km across, comparable to the Berlin districts
OSM_CITIES = {
    "sanfrancisco": dict(title="San Francisco Downtown and SoMa", country="USA",
                         bbox=(37.7745, -122.4185, 37.7985, -122.3925)),
    "athens": dict(title="Athens city centre", country="Greece",
                   bbox=(37.9680, 23.7180, 37.9895, 23.7460)),
    "barcelona": dict(title="Barcelona Eixample", country="Spain",
                      bbox=(41.3830, 2.1520, 41.4010, 2.1760)),
    "shanghai": dict(title="Shanghai Huangpu and Jing'an", country="China",
                     bbox=(31.2190, 121.4580, 31.2420, 121.4850)),
}

ROAD_CLASSES = ["trunk", "primary", "secondary", "tertiary", "unclassified", "residential"]
DEFAULT_LANES = {"trunk": 2, "primary": 2, "secondary": 2, "tertiary": 1, "unclassified": 1, "residential": 1}
MAJOR = {"trunk", "primary", "secondary", "tertiary"}
CAPACITY_PER_LANE = 900.0
TRIPS_PER_JUNCTION = 40.0   # initial demand level, rescaled by the calibration
DECAY_M = 1200.0
N_GATES = 12
N_INTERIOR = 16
MAX_JUNCTIONS = 520


def _cls(h):
    if isinstance(h, list):
        h = h[0]
    h = str(h).replace("_link", "")
    return h if h in DEFAULT_LANES else None


def _num(v):
    if isinstance(v, list):
        v = v[0]
    try:
        return float(str(v).split(";")[0])
    except (TypeError, ValueError):
        return None


def lanes_per_direction(d) -> int:
    cls = _cls(d.get("highway"))
    oneway = str(d.get("oneway", "False")).lower() in ("true", "yes", "1")
    fwd = _num(d.get("lanes:forward")) if not d.get("reversed") else _num(d.get("lanes:backward"))
    tot = _num(d.get("lanes"))
    if fwd:
        n = fwd
    elif tot:
        n = tot if oneway else math.ceil(tot / 2)
    else:
        n = DEFAULT_LANES.get(cls, 1)
    return int(min(4, max(1, round(n))))


def kmeans(X, k, w=None, iters=60, seed=1):
    rng = np.random.default_rng(seed)
    w = np.ones(len(X)) if w is None else np.asarray(w, float)
    C = X[rng.choice(len(X), size=k, replace=False, p=w / w.sum())]
    for _ in range(iters):
        lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
        newC = np.array([np.average(X[lab == j], axis=0, weights=w[lab == j]) if np.any(lab == j) else C[j] for j in range(k)])
        if np.allclose(newC, C):
            break
        C = newC
    return C, lab


def load_graph(name, cfg, osm_file=None):
    """Unsimplified graph first, so that signal nodes on the streets are seen, then simplified."""
    import osmnx as ox
    ox.settings.log_console = False
    ox.settings.useful_tags_way = list(set(ox.settings.useful_tags_way) | {"lanes", "lanes:forward", "lanes:backward", "oneway"})
    ox.settings.useful_tags_node = list(set(ox.settings.useful_tags_node) | {"highway", "traffic_signals"})
    flt = '["highway"~"^(' + "|".join(c + "|" + c + "_link" for c in ROAD_CLASSES) + ')$"]'
    if osm_file:
        G = ox.graph_from_xml(osm_file, simplify=False, retain_all=True)
        keep = [(u, v, k) for u, v, k, d in G.edges(keys=True, data=True) if _cls(d.get("highway")) is None]
        G.remove_edges_from(keep)
        G.remove_nodes_from([n for n in list(G.nodes) if G.degree(n) == 0])
    else:
        s, w, n, e = cfg["bbox"]
        buf = 0.004  # about 300-450 m: streets that leave the box are kept so that gates can be found
        G = ox.graph_from_bbox((w - buf, s - buf, e + buf, n + buf), custom_filter=flt, simplify=False,
                               retain_all=False, truncate_by_edge=True)
    signals_ll = [(d["x"], d["y"]) for _, d in G.nodes(data=True) if "traffic_signals" in str(d.get("highway"))]
    G = ox.simplify_graph(G)
    return G, signals_ll


def build(name, cfg, osm_file=None, out_root=DATA):
    import osmnx as ox
    import pyproj
    G, signal_pts_ll = load_graph(name, cfg, osm_file)
    Gp = ox.project_graph(G)
    crs = Gp.graph["crs"]
    tf = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    sig_xy = np.array([tf.transform(x, y) for x, y in signal_pts_ll]).reshape(-1, 2)
    Gc = ox.consolidate_intersections(Gp, tolerance=12, rebuild_graph=True, dead_ends=True, reconnect_edges=True)

    # core box in projected coordinates
    if osm_file and not cfg.get("bbox"):
        xs = np.array([d["x"] for _, d in Gc.nodes(data=True)]); ys = np.array([d["y"] for _, d in Gc.nodes(data=True)])
        span = max(xs.max() - xs.min(), ys.max() - ys.min())
        core = (xs.min() + 0.08 * span, ys.min() + 0.08 * span, xs.max() - 0.08 * span, ys.max() - 0.08 * span)
    else:
        import geopandas as gpd
        from shapely.geometry import box
        s, w, n, e = cfg["bbox"]
        core = gpd.GeoSeries([box(w, s, e, n)], crs="EPSG:4326").to_crs(crs).total_bounds

    def inside(d):
        return core[0] <= d["x"] <= core[2] and core[1] <= d["y"] <= core[3]

    classes = list(ROAD_CLASSES)
    while True:
        edges = {}
        for u, v, k, d in Gc.edges(keys=True, data=True):
            c = _cls(d.get("highway"))
            if c is None or c not in classes or u == v:
                continue
            lanes = lanes_per_direction(d)
            length = float(d.get("length", 0.0))
            if (u, v) in edges:  # parallel edges: keep one, add lanes
                e0 = edges[(u, v)]
                e0["lanes"] = min(4, e0["lanes"] + lanes); e0["length"] = min(e0["length"], length)
                if classes.index(c) < classes.index(e0["cls"]):
                    e0["cls"] = c
            else:
                edges[(u, v)] = dict(lanes=lanes, length=length, cls=c)
        nodes_in = {n for n, d in Gc.nodes(data=True) if inside(d)}
        core_edges = {k: e for k, e in edges.items() if k[0] in nodes_in and k[1] in nodes_in}
        # largest strongly connected part of the core network
        import networkx as nx
        H = nx.DiGraph(); H.add_edges_from(core_edges)
        comp = max(nx.strongly_connected_components(H), key=len) if len(H) else set()
        n_junc = sum(1 for n in comp if H.in_degree(n) + H.out_degree(n) >= 5)
        if n_junc <= MAX_JUNCTIONS or len(classes) <= 4:
            break
        dropped = classes.pop()  # too big: drop the smallest road class and try again
        print(f"  {name}: {n_junc} junctions, dropping '{dropped}' roads")
    street = {k: e for k, e in core_edges.items() if k[0] in comp and k[1] in comp}
    # gates: streets that cross the box boundary, attached to their inside node
    cut = {}
    for (u, v), e in edges.items():
        if (u in comp) != (v in comp) and (u in nodes_in or v in nodes_in):
            inn = u if u in comp else v
            if inn in comp:
                cut.setdefault(inn, 0)
                cut[inn] += e["lanes"]
    pos = {n: (Gc.nodes[n]["x"], Gc.nodes[n]["y"]) for n in comp}
    x0 = min(p[0] for p in pos.values()); y0 = min(p[1] for p in pos.values())
    P = {n: (p[0] - x0, p[1] - y0) for n, p in pos.items()}
    cx = np.mean([p[0] for p in P.values()]); cy = np.mean([p[1] for p in P.values()])

    # ---- zones
    gate_nodes = sorted(cut)
    zones = []  # dict(xy, nodes, weight, kind)
    if gate_nodes:
        ang = np.array([math.atan2(P[n][1] - cy, P[n][0] - cx) for n in gate_nodes])
        k = min(N_GATES, len(gate_nodes))
        C, lab = kmeans(np.c_[np.cos(ang), np.sin(ang)], k, w=[cut[n] for n in gate_nodes])
        for j in range(k):
            mem = [n for n, l in zip(gate_nodes, lab) if l == j]
            if not mem:
                continue
            mx = np.mean([P[n][0] for n in mem]); my = np.mean([P[n][1] for n in mem])
            r = math.hypot(mx - cx, my - cy) or 1.0
            zones.append(dict(xy=(mx + 80 * (mx - cx) / r, my + 80 * (my - cy) / r), nodes=mem,
                              weight=2.0 * sum(cut[n] for n in mem), kind="gate"))
    lane_km = {n: 0.0 for n in comp}
    for (u, v), e in street.items():
        lane_km[u] += 0.5 * e["lanes"] * e["length"] / 1000; lane_km[v] += 0.5 * e["lanes"] * e["length"] / 1000
    deg = {n: 0 for n in comp}
    for (u, v) in street:
        deg[u] += 1; deg[v] += 1
    junctions = [n for n in comp if deg[n] >= 3]
    X = np.array([P[n] for n in junctions])
    k = min(N_INTERIOR, max(4, len(junctions) // 12))
    C, lab = kmeans(X, k, w=[lane_km[n] + 1e-3 for n in junctions])
    for j in range(k):
        mem = [n for n, l in zip(junctions, lab) if l == j]
        if not mem:
            continue
        c = C[j]
        near = sorted(mem, key=lambda n: (P[n][0] - c[0]) ** 2 + (P[n][1] - c[1]) ** 2)[:2]
        zones.append(dict(xy=(float(c[0]), float(c[1])), nodes=near, weight=sum(lane_km[n] for n in mem), kind="interior"))

    # ---- signals
    import networkx as nx
    approaches = {n: [] for n in comp}
    major_in = {n: 0 for n in comp}
    for (u, v), e in street.items():
        approaches[v].append(math.atan2(P[v][1] - P[u][1], P[v][0] - P[u][0]))
        if e["cls"] in MAJOR:
            major_in[v] += 1

    def crossing(angles):
        """Three or more approaches, or two approaches that are not on one axis (two streets crossing)."""
        if len(angles) >= 3:
            return True
        if len(angles) == 2:
            return math.cos(2 * (angles[0] - angles[1])) < 0.0  # axes more than 45 deg apart
        return False

    cand = [n for n in comp if crossing(approaches[n])]
    sig_osm = set()
    if len(sig_xy):
        for n in cand:
            p = np.array(pos[n])
            if np.min(np.hypot(*(sig_xy - p).T)) <= 30.0:
                sig_osm.add(n)
    if cand and len(sig_osm) >= 0.25 * len(cand):
        signals, signal_source = sig_osm, "osm"
    else:
        signals, signal_source = {n for n in cand if major_in[n] >= 2}, "inferred"

    # ---- numbering and files (zones 1..Z, junctions Z+1..)
    Z = len(zones)
    nid = {n: Z + 1 + i for i, n in enumerate(sorted(comp, key=lambda n: (round(P[n][1]), round(P[n][0]))))}
    links = []
    for (u, v), e in sorted(street.items(), key=lambda kv: (nid[kv[0][0]], nid[kv[0][1]])):
        links.append((nid[u], nid[v], e["lanes"] * CAPACITY_PER_LANE, max(e["length"], 1.0)))
    for z, zn in enumerate(zones, start=1):
        for n in zn["nodes"]:
            d = math.hypot(zn["xy"][0] - P[n][0], zn["xy"][1] - P[n][1])
            links.append((z, nid[n], 9999.0, d)); links.append((nid[n], z, 9999.0, d))
    # gravity demand
    W = np.array([zn["weight"] for zn in zones], float)
    XY = np.array([zn["xy"] for zn in zones])
    D = np.hypot(XY[:, None, 0] - XY[None, :, 0], XY[:, None, 1] - XY[None, :, 1])
    T = W[:, None] * W[None, :] * np.exp(-D / DECAY_M)
    np.fill_diagonal(T, 0.0)
    gate = np.array([zn["kind"] == "gate" for zn in zones])
    T[np.ix_(gate, gate)] *= 0.5  # through traffic weighted down
    total = TRIPS_PER_JUNCTION * len(junctions)
    T *= total / T.sum()

    folder = out_root / f"OSM-{name}"
    folder.mkdir(parents=True, exist_ok=True)
    pre = name
    with open(folder / f"{pre}_net.tntp", "w") as f:
        f.write(f"<NUMBER OF ZONES> {Z}\n<NUMBER OF NODES> {Z + len(comp)}\n<FIRST THRU NODE> {Z + 1}\n<NUMBER OF LINKS> {len(links)}\n<END OF METADATA>\n\n")
        f.write("~\tinit_node\tterm_node\tcapacity\tlength\tfree_flow_time\tb\tpower\tspeed\ttoll\tlink_type\t;\n")
        for a, b, cap, ln in links:
            f.write(f"\t{a}\t{b}\t{cap:.1f}\t{ln:.2f}\t0\t0.15\t4\t0\t0\t1\t;\n")
    with open(folder / f"{pre}_node.tntp", "w") as f:
        f.write("node\tX\tY\t;\n")
        for z, zn in enumerate(zones, start=1):
            f.write(f"{z}\t{zn['xy'][0]:.2f}\t{zn['xy'][1]:.2f}\t;\n")
        for n, i in sorted(nid.items(), key=lambda kv: kv[1]):
            f.write(f"{i}\t{P[n][0]:.2f}\t{P[n][1]:.2f}\t;\n")
    with open(folder / f"{pre}_trips.tntp", "w") as f:
        f.write(f"<NUMBER OF ZONES> {Z}\n<TOTAL OD FLOW> {T.sum():.1f}\n<END OF METADATA>\n\n")
        for i in range(Z):
            f.write(f"Origin\t{i + 1}\n")
            f.write("".join(f"{j + 1} : {T[i, j]:.3f}; " for j in range(Z) if T[i, j] > 1e-3) + "\n\n")
    (folder / f"{pre}_signals.txt").write_text("\n".join(str(nid[n]) for n in sorted(signals, key=nid.get)) + "\n")
    # lon/lat of the local origin for maps
    lon0, lat0 = pyproj.Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform(x0, y0)
    meta = dict(name=name, title=cfg.get("title", name), country=cfg.get("country", ""), bbox=cfg.get("bbox"),
                source="OpenStreetMap", license="ODbL 1.0, (c) OpenStreetMap contributors", built=str(date.today()),
                crs=str(crs), origin_lonlat=[lon0, lat0], road_classes=classes, signal_source=signal_source,
                junctions=len(junctions), signals=len(signals), osm_signal_nodes=len(signal_pts_ll),
                zones=Z, gates=int(gate.sum()), interior_zones=int((~gate).sum()), street_links=len(street),
                trips_initial=round(float(T.sum()), 1), demand="synthetic gravity model", decay_m=DECAY_M)
    (folder / "meta.json").write_text(json.dumps(meta, indent=1))
    print(f"  {name}: {len(comp)} nodes, {len(junctions)} junctions, {len(street)} street links, "
          f"{len(signals)} signals ({signal_source}), {Z} zones ({int(gate.sum())} gates) -> {folder}")
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--city", action="append", default=[])
    ap.add_argument("--osm-file", default=None)
    ap.add_argument("--out", default=str(DATA))
    a = ap.parse_args()
    names = list(OSM_CITIES) if a.all else a.city
    for n in names:
        cfg = OSM_CITIES.get(n, dict(title=n))
        build(n, cfg, a.osm_file, Path(a.out))


if __name__ == "__main__":
    main()
