"""Real urban networks in TNTP format converted to MIXSim networks.

The networks come from the Transportation Networks for Research repository
(https://github.com/bstabler/TransportationNetworks), which hosts the TNTP test
problems used throughout the traffic assignment literature.  The four Berlin
district networks (Friedrichshain, Prenzlauer Berg, Mitte, Tiergarten) are
inner-city street networks with node coordinates and origin-destination trip
tables, provided by R. Moehring (TU Berlin), A. Schulz (MIT) and N. Stier-Moses
(Columbia), and used in Jahn et al., Operations Research 53(4), 2005.

Conversion rules (all documented in ``cities/README.md``):

* every street link keeps its length; links shorter than the minimum cell
  length allowed by the CFL condition are lengthened to that minimum;
* lanes = TNTP capacity / ``capacity_per_lane`` rounded, between 1 and 4;
* zone centroids become an origin terminal feeding an unsignalized zone hub
  and a destination terminal; centroid connectors keep their topology;
* Berlin: intersections with three or more incoming street approaches are
  signalized with two phases, obtained by grouping the approaches by their
  bearing; all other nodes are unsignalized.  OpenStreetMap cities: the
  junctions listed in ``*_signals.txt`` are signalized the same way;
* every approach may use every outgoing link except the U-turn (a U-turn is
  allowed only at a dead end, where it is the only way out);
* the trip table is used as the one-hour peak OD volume (optionally keeping
  only the largest OD pairs that cover a given share of trips, rescaled to
  the original total).
"""
from __future__ import annotations

import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from mixsim.network import Network  # noqa: E402
from mixsim.node_type import NodeType, TurnType  # noqa: E402

DATA = Path(__file__).resolve().parent / "data"

CITIES = {
    "friedrichshain": dict(folder="Berlin-Friedrichshain", prefix="friedrichshain-center",
                           title="Berlin Friedrichshain", coord_m=1609.344),
    "prenzlauerberg": dict(folder="Berlin-Prenzlauerberg-Center", prefix="berlin-prenzlauerberg-center",
                           title="Berlin Prenzlauer Berg", coord_m=1609.344),
    "mitte": dict(folder="Berlin-Mitte-Center", prefix="berlin-mitte-center",
                  title="Berlin Mitte", coord_m=1609.344),
    "tiergarten": dict(folder="Berlin-Tiergarten", prefix="berlin-tiergarten",
                       title="Berlin Tiergarten", coord_m=1609.344),
}

BERLIN = list(CITIES)


def register_osm_cities(root: Path = DATA) -> list[str]:
    """Add the networks built from OpenStreetMap by ``cities/osm_city.py`` (folders OSM-<name>)."""
    import json
    names = []
    for meta_file in sorted(root.glob("OSM-*/meta.json")):
        meta = json.loads(meta_file.read_text())
        name = meta["name"]
        CITIES[name] = dict(folder=meta_file.parent.name, prefix=name, title=meta.get("title", name), coord_m=1.0,
                            signals=f"{name}_signals.txt", meta=meta, root=root)
        names.append(name)
    return names


OSM = register_osm_cities()


@dataclass
class CityModel:
    name: str
    title: str
    network: Network
    od: list[tuple[str, str, float]]          # (origin node name, destination node name, veh/h)
    origin_link: dict[str, int]               # origin node name -> origin link id
    stats: dict = field(default_factory=dict)


def _rows(path: Path) -> list[list[str]]:
    out = []
    for line in path.read_text().splitlines():
        s = line.strip()
        if not s or s.startswith("~") or s.startswith("<"):
            continue
        out.append(s.replace(";", " ").split())
    return out


def read_tntp(name: str):
    cfg = CITIES[name]
    d = cfg.get("root", DATA) / cfg["folder"]
    meta = {}
    for line in (d / f"{cfg['prefix']}_net.tntp").read_text().splitlines():
        m = re.match(r"<(.+?)>\s*(\S+)", line.strip())
        if m:
            meta[m.group(1).strip().upper()] = m.group(2)
    n_zones = int(meta["NUMBER OF ZONES"])
    links = []
    for r in _rows(d / f"{cfg['prefix']}_net.tntp"):
        if len(r) < 5 or not r[0].isdigit():
            continue
        links.append(dict(a=int(r[0]), b=int(r[1]), cap=float(r[2]), length=float(r[3])))
    coords = {}
    for r in _rows(d / f"{cfg['prefix']}_node.tntp"):
        if r and r[0].isdigit():
            coords[int(r[0])] = (float(r[1]) * cfg["coord_m"], float(r[2]) * cfg["coord_m"])
    od = {}
    origin = None
    for line in (d / f"{cfg['prefix']}_trips.tntp").read_text().splitlines():
        m = re.match(r"\s*Origin\s+(\d+)", line)
        if m:
            origin = int(m.group(1))
            continue
        if origin is None:
            continue
        for dest, val in re.findall(r"(\d+)\s*:\s*([0-9.eE+-]+)", line):
            v = float(val)
            if v > 0 and int(dest) != origin:
                od[(origin, int(dest))] = v
    return n_zones, links, coords, od


def build_city(
    name: str,
    *,
    vf_mps: float = 13.89,
    vehicle_length_m: float = 7.0,
    dt_s: float = 2.0,
    min_time_gap_s: float = 0.6,
    target_cell_m: float = 60.0,
    capacity_per_lane: float = 900.0,
    od_coverage: float = 0.8,
    cycle_s: float = 60.0,
) -> CityModel:
    n_zones, links, coords, od = read_tntp(name)
    cfg = CITIES[name]
    sigset = None
    if cfg.get("signals"):  # signals mapped in OpenStreetMap (or inferred there from road classes)
        sig_file = cfg.get("root", DATA) / cfg["folder"] / cfg["signals"]
        sigset = {int(t) for t in sig_file.read_text().split()}
    w_max = vehicle_length_m / min_time_gap_s
    min_cell = max(vf_mps, w_max) * dt_s * 1.02
    net = Network()

    # ---- nodes
    street_nodes = sorted({l["a"] for l in links} | {l["b"] for l in links})
    zones = [z for z in range(1, n_zones + 1)]
    is_zone = lambda n: n <= n_zones  # noqa: E731
    name_of = {}
    for n in street_nodes:
        if is_zone(n):
            continue
        x, y = coords[n]
        name_of[n] = f"N{n}"
        net.add_node(NodeType.UNSIGNALIZED, x, y, f"N{n}")  # type fixed below
    for z in zones:
        x, y = coords[z]
        net.add_node(NodeType.ORIGIN, x - 15.0, y + 15.0, f"O{z}")
        net.add_node(NodeType.UNSIGNALIZED, x, y, f"Z{z}")
        net.add_node(NodeType.DESTINATION, x + 15.0, y - 15.0, f"D{z}")

    def add(u, v, length, lanes):
        n = max(1, int(round(length / target_cell_m)))
        while n > 1 and length / n < min_cell:
            n -= 1
        length = max(length, min_cell * n)
        return net.add_link(u, v, length_m=length, n_cells=n, free_flow_speed_mps=vf_mps,
                            wave_speed_mps=vehicle_length_m / 3.0, jam_density_vpm=1.0 / vehicle_length_m,
                            capacity_vps=0.5, lanes=lanes)

    stretched = 0
    link_kind = {}
    origin_link = {}
    for z in zones:
        lk = add(f"O{z}", f"Z{z}", min_cell, 4)
        origin_link[f"O{z}"] = lk.link_id
        link_kind[lk.link_id] = "origin"
    for l in links:
        a, b = l["a"], l["b"]
        if is_zone(a) and is_zone(b):
            continue
        if is_zone(a) or is_zone(b):  # centroid connector
            p, q = coords[a], coords[b]
            d = min(300.0, max(min_cell, math.hypot(p[0] - q[0], p[1] - q[1])))
            u = f"Z{a}" if is_zone(a) else name_of[a]
            v = f"D{b}" if is_zone(b) else name_of[b]
            lk = add(u, v, d, 3)
            link_kind[lk.link_id] = "connector"
            continue
        length = l["length"]
        if length < min_cell:
            stretched += 1
        lanes = int(min(4, max(1, round(l["cap"] / capacity_per_lane))))
        lk = add(name_of[a], name_of[b], max(length, min_cell), lanes)
        link_kind[lk.link_id] = "street"

    # ---- signals and movements
    nodes = net.nodes
    incoming = {nid: [] for nid in nodes}
    outgoing = {nid: [] for nid in nodes}
    for lid, lk in net.links.items():
        outgoing[lk.from_node].append(lid)
        incoming[lk.to_node].append(lid)

    def bearing(lid):
        lk = net.links[lid]
        a, b = nodes[lk.from_node], nodes[lk.to_node]
        return math.atan2(b.y - a.y, b.x - a.x)

    n_sig = 0
    n_dead_end = 0
    for nid, node in nodes.items():
        if node.node_type in (NodeType.ORIGIN, NodeType.DESTINATION):
            continue
        ins, outs = incoming[nid], outgoing[nid]
        street_in = [l for l in ins if link_kind[l] == "street"]
        if sigset is None:
            signalized = node.node_name.startswith("N") and len(street_in) >= 3
        else:  # degenerate phase splits (approaches on one axis) are reverted below
            signalized = node.node_name.startswith("N") and int(node.node_name[1:]) in sigset and len(street_in) >= 2
        groups = {0: [], 1: []}
        if signalized:
            node.node_type = NodeType.SIGNALIZED
            n_sig += 1
            # two phases: approaches grouped by axis (bearing modulo 180 deg)
            ang = np.array([2.0 * bearing(l) for l in street_in])
            vec = np.c_[np.cos(ang), np.sin(ang)]
            # axis of the strongest approach, then split by sign of the projection
            ref = vec[0]
            proj = vec @ ref
            phase_of = {l: (0 if p >= 0 else 1) for l, p in zip(street_in, proj)}
            if len(set(phase_of.values())) == 1:  # all approaches on one axis: split by the orthogonal axis
                orth = np.array([-ref[1], ref[0]])
                pr2 = vec @ orth
                phase_of = {l: (0 if p >= 0 else 1) for l, p in zip(street_in, pr2)}
            for l in ins:
                if l not in phase_of:  # connector: nearest axis among the street approaches
                    a2 = 2.0 * bearing(l)
                    v2 = np.array([math.cos(a2), math.sin(a2)])
                    best = max(street_in, key=lambda s: float(np.dot(v2, np.array([math.cos(2 * bearing(s)), math.sin(2 * bearing(s))]))))
                    phase_of[l] = phase_of[best]
        for fl in ins:
            exits = [tl for tl in outs if net.links[tl].to_node != net.links[fl].from_node]
            if not exits:  # dead end: turning back is the only way out
                exits = list(outs)
                n_dead_end += 1
            for tl in exits:
                mv = net.add_movement(f"L{fl}_to_L{tl}", nid, fl, tl, TurnType.STRAIGHT)
                if signalized:
                    groups[phase_of[fl]].append(mv.movement_id)
        if signalized:
            for g, mvs in groups.items():
                if mvs:
                    net.add_phase(nid, f"{node.node_name}_p{g}", mvs, green=cycle_s / 2, yellow=0.0, all_red=0.0)
            if not groups[0] or not groups[1]:  # degenerate: keep it unsignalized
                node.node_type = NodeType.UNSIGNALIZED
                node.phases.clear()
                n_sig -= 1

    # ---- demand: largest OD pairs covering od_coverage of trips, rescaled to the total
    pairs = sorted(od.items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in pairs)
    kept, cum = [], 0.0
    for (o, d), v in pairs:
        if cum >= od_coverage * total:
            break
        kept.append(((o, d), v)); cum += v
    scale = total / cum
    od_list = [(f"O{o}", f"D{d}", v * scale) for (o, d), v in kept]

    stats = dict(zones=n_zones, street_nodes=len(name_of), signalized=n_sig,
                 links=len(net.links), street_links=sum(1 for k in link_kind.values() if k == "street"),
                 cells=sum(len(l.cells) for l in net.links.values()), movements=len(net.movements),
                 od_pairs_total=len(od), od_pairs_kept=len(od_list), trips_total=round(total, 1),
                 stretched_links=stretched, dead_end_uturns=n_dead_end, min_cell_m=round(min_cell, 1), dt_s=dt_s)
    return CityModel(name=name, title=CITIES[name]["title"], network=net, od=od_list,
                     origin_link=origin_link, stats=stats)


if __name__ == "__main__":
    for c in CITIES:
        m = build_city(c)
        print(c, m.stats)
