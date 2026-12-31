# MIXSim on real city networks

This folder applies MIXSim to four real inner-city street networks of Berlin
(Friedrichshain, Prenzlauer Berg, Mitte and Tiergarten) and to four city
centres built from OpenStreetMap (San Francisco, Athens, Barcelona, Shanghai). It repeats the numerical
study of the IEEE Access paper (CAV penetration, CAV time gap, demand level,
spatially heterogeneous composition, lost time) on these networks and adds a
cross-city comparison.

## Why these networks

The networks come from the
[Transportation Networks for Research](https://github.com/bstabler/TransportationNetworks)
repository. They are real street networks of central Berlin districts with node
coordinates, link lengths, capacities and an origin-destination trip table. They
were provided by R. Möhring (TU Berlin), A. Schulz (MIT) and N. Stier-Moses
(Columbia) and used in Jahn, Möhring, Schulz and Stier-Moses, "System-optimal
routing of traffic flows with user constraints in networks with congestion",
*Operations Research* 53(4), 600-616, 2005.

Other networks in the same repository are less suited to a signalized urban
model. Sioux Falls has stylised coordinates and very long links, Anaheim is
dominated by freeways, the Barcelona file has no usable capacities, and Chicago
and the full Berlin centre are too large for a cell model at a 2 s step.

**Licence of the data:** the repository states that the data sets are for
academic research purposes only. Cite the Jahn et al. paper and the
Transportation Networks repository when you use them.

| network | zones | street nodes | signalized | links | cells | OD pairs used | trips/h at base |
|---|---|---|---|---|---|---|---|
| Friedrichshain | 23 | 201 | 37 | 546 | 1634 | 233 of 506 | 16 808 (1.5x) |
| Prenzlauer Berg | 38 | 314 | 29 | 787 | 2258 | 528 of 1406 | 20 825 (1.25x) |
| Mitte | 36 | 361 | 58 | 907 | 2447 | 546 of 1260 | 17 223 (1.5x) |
| Tiergarten | 26 | 333 | 35 | 792 | 2276 | 205 of 644 | 21 510 (2.0x) |

## How a TNTP network becomes a MIXSim network (`tntp.py`)

* **Geometry.** Node coordinates are in miles (street length over straight-line
  distance is about 1.6 with miles and 1.0 with metres), so they are scaled by
  1609.344. Link lengths in the files are in metres and are kept.
* **Short links.** The cell length must be at least v_f dt (CFL) and the model
  uses a 2 s step, so links shorter than 28.3 m are lengthened to 28.3 m. The
  number of stretched links is reported (`stretched_links`). This affects 14 %
  of the street links in Friedrichshain and Prenzlauer Berg, 9 % in Mitte and
  29 % in Tiergarten, which has many very short links around complex junctions.
* **Lanes.** lanes = TNTP capacity / 900 veh/h per lane, rounded, between 1 and
  4. Capacity, storage and the MP weights scale with the number of lanes.
* **Zones.** Each zone has an origin link (4 lanes) feeding an unsignalized hub,
  connectors from the hub to the street nodes it is linked to, and connectors
  from those street nodes to a destination sink. Through traffic cannot pass a
  zone.
* **Signals.** A street node with three or more incoming street approaches is
  signalized with two phases. Approaches are split into two groups by their
  bearing (opposite approaches go together), and zone connectors join the
  nearest group. A node whose split leaves one group empty stays unsignalized.
  The real signal plans are not in the data, so this is an assumption.
* **Turns.** Every approach may use every outgoing link except the U-turn. At a
  dead end the U-turn is the only way out and is allowed (`dead_end_uturns`).
* **Demand.** The trip table is the hourly OD volume. Only the largest OD pairs
  that carry 80 % of the trips are kept and rescaled to the original total, so
  the number of commodities stays manageable. Each OD follows the same smooth
  1 h trapezoid as in the paper. A base multiplier per city
  (`experiments.BASE_SCALE`) makes the 0 % CAV case congested but clearing.

The traffic parameters are the literature-based set of the paper (the E9
study requested by Reviewer 1): v_f = 50 km/h, L = 7 m, tau_HDV = 1.3 s,
tau_CAV = 0.9 s. The paper's reference grid uses tau_HDV = 3.0 s instead.
Further settings: dt = 2 s, C = 60 s, MP eta = 0.02 with a 10 s minimum green,
dynamic shortest-path routing updated every 30 s.

## Experiments (`experiments.py`, 352 runs)

| id | question | runs per city |
|---|---|---|
| E1 | CAV share 0/25/50/75/100 % under FT, DPFT and MP | 15 |
| E2 | CAV time gap 0.6/1.3/1.8/2.6 s (0.9 s is in E1) at 25-100 % CAV, MP | 16 |
| E3 | demand 0.6/0.8/1.2/1.4 x base at 0/50/100 % CAV, FT and MP | 24 |
| E4 | spatial mix at 50 % CAV overall: west/east, inner/outer, long/short trips, FT and MP | 6 |
| E5 | 5 s lost time per phase change, C = 60/90/120 s, 0/50/100 % CAV, FT, DPFT, MP | 27 |

In E4 the trips are split into two halves of equal volume: trips from the
western origin zones, trips from the zones nearest the centre, or the longest
trips. That half is 100 % CAV and the other half is all HDV, so the network
share is exactly 50 % in every case.

## Running on Roihu

```bash
unzip mixsim_cities_package.zip && cd mixsim
bash cities/roihu/setup_env.sh          # once: creates .venv with MIXSim
mkdir -p logs
sbatch cities/roihu/run_array.sbatch    # 44 array tasks x 8 runs, 1 CPU each
squeue --me                             # follow progress
bash cities/roihu/collect.sh            # when done: tables, figures, zip to /users/harism/
```

The project (`--account=project_2023069`, MIXSim) and the time limit are set at the top
of `run_array.sbatch`. A finished run is never repeated, so an interrupted array
can be resubmitted as it is, and `check_missing.py` prints the indices of runs
that are still missing.

## Cities from OpenStreetMap (San Francisco, Athens, Barcelona, Shanghai)

These four have no TNTP data with usable capacities and trip tables, so
`osm_city.py` builds them from OpenStreetMap and writes them in the same TNTP
format. One converter serves both data sources.

| city | area | source of signals |
|---|---|---|
| San Francisco | Downtown, Union Square and SoMa | OSM `traffic_signals` |
| Athens | centre: Syntagma, Omonia, Monastiraki | OSM `traffic_signals` |
| Barcelona | Eixample (the Cerdà grid) | OSM `traffic_signals` |
| Shanghai | Huangpu and Jing'an around People's Square | OSM where mapped, else inferred (see below) |

What is real and what is synthetic:

* **Real (OSM):** streets inside a 2-3 km box (trunk to residential roads,
  motorways excluded), one-way streets, lengths, lanes per direction (from
  `lanes` / `lanes:forward`, else a default per road class) and traffic
  signal locations. Junctions closer than 12 m are merged. A junction where
  streets cross is signalized when an OSM signal lies within 30 m of it. In a
  one-way grid such as the Eixample, a crossing has only two approaches, so a
  crossing counts when two approaches come from different directions. If
  fewer than a quarter of the crossings have a mapped signal (common in
  China), junctions where two tertiary or larger roads meet are signalized
  instead, and `meta.json` records `signal_source: inferred`.
* **Synthetic:** the travel demand. OSM has no trip tables. Zones are 12
  gates where streets leave the box, grouped by direction, and 16 interior
  zones from k-means on the junctions. Trips follow a gravity model with zone
  weights from the lane-km of nearby streets and a 1.2 km exponential distance
  decay. Through trips between gates are weighted by one half.
* **Calibrated:** `calibrate.py` runs each city at 11 demand levels (MP,
  0 % CAV) and picks the level whose TTS is closest to 1.9 times free flow
  among those that clear within 30 min. That matches the congestion level
  chosen by hand for Berlin.

So the four OSM cities test the model on real street layouts and real signal
locations, but their results do not describe real traffic in those cities.

Map data © OpenStreetMap contributors, ODbL 1.0.

### Running the OSM cities on Roihu

```bash
bash cities/roihu/build_osm.sh       # login node: downloads OSM, builds the 4 models (minutes)
bash cities/roihu/submit_osm.sh      # calibration array, then the 352 experiment runs
squeue --me
bash cities/roihu/collect.sh osm     # when done: zip to /users/harism/
```

## Outputs (`analyze.py`)

* `analysis/report.md`: every table of the study in one file.
* `analysis/tables/*.csv` and `*.tex`: one table per experiment, ready for LaTeX.
* `analysis/figures/*.pdf` and `*.png`: TTS against CAV share, change against
  0 % CAV, vehicles in the system over time, TTS split by class and origin
  queues, time-gap curves, demand curves and lost-time curves.
* `analysis/web/`: network geometry, replays (density and CAV share per cell
  every minute) and a run table for the project page.

## Limits to keep in mind

* Signal plans, turn bans and lane counts are inferred, not observed.
* The trip tables are static. The peak shape and the base multipliers are
  modelling choices.
* Stretched links make the shortest streets a little longer than they are.
* The networks are district cut-outs, so traffic that would cross the district
  boundary enters and leaves at the zones.
