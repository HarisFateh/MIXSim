# Changelog

## 1.5.0 — cities from OpenStreetMap, Swedish project page

- `cities/osm_city.py`: city centres from OpenStreetMap (San Francisco, Athens, Barcelona, Shanghai) with real streets, one-way rules, lanes and traffic signals, written in TNTP format; demand from a gravity model, clearly marked as synthetic; `cities/calibrate.py` sets each city's demand level with the same congestion target as Berlin;
- city sets in the experiment runner (`--set berlin|osm|all`) and Roihu scripts for the OSM pipeline (`build_osm.sh`, `submit_osm.sh`);
- results of all eight cities (704 runs) on the project page, with the overview findings rewritten for eight cities; the OSM networks as downloaded and the calibration results are in the repository so the study can be reproduced (`cities/data/OSM-*`, ODbL);
- `calibrate.py`: array tasks no longer collide when writing `base_scales.json`;
- project page in English, Finnish and Swedish; `docs/berlin.html` becomes `docs/cities.html` (old links redirect) with cities loaded from `data/cities/index.json`, networks grouped by data source, a side-by-side compare mode in the replay and a city section on the home page; `tools/build_city_web.py` adds new results to the page.

## 1.4.0 — real city networks, multi-lane links, faster step

- `cities/`: four real Berlin district networks (Friedrichshain, Prenzlauer Berg, Mitte, Tiergarten) from the Transportation Networks for Research repository, a TNTP converter (`cities/tntp.py`), a 352-run study that repeats the paper's experiments on them (`cities/experiments.py`, `cities/run_city.py`), an analysis script that writes tables, figures and a report (`cities/analyze.py`), and Slurm scripts for CSC Roihu (`cities/roihu/`);
- links can have several lanes (`Network.add_link(..., lanes=...)`): storage, movement saturation flows and the Max Pressure weights scale with the number of lanes; single-lane networks are unchanged;
- route choice now uses link-to-destination costs over the movement graph, so routes never use a turn that has no movement (U-turns, banned turns, dead ends); networks in which every turn exists, including all networks of the paper, give the same routes as before; the ring-radial city of the website changes by less than 0.01 %;
- the simulation step, the routing matrix and Floyd-Warshall are vectorized, and `CTMSimulator(..., history="light")` stores only the state and totals; the step is about 3.5 times faster and all results of the paper are reproduced to two decimals;
- tests for lanes, light history, movement-consistent routes and the Berlin models;
- `docs/berlin.html`: project-page section for the Berlin study with an overview of the findings, a network gallery, cell-by-cell replays (density and CAV share, zoom and pan), interactive results for E1 to E5 and a controller ranking, and a sortable table of all 352 runs, in English and Finnish; `cities/analyze.py` adds a spatial-mix figure and a cross-city summary of the CAV benefit and controller ranking.

## 1.3.0 — website, logo, ring-radial city

- project website in `docs/` (GitHub Pages): interactive cell-by-cell replays of the 4x4 grid, the corridor, and a new ring-radial city network for three signal controllers and five CAV shares, an interactive composition-dependent fundamental diagram, results, and citation, in English and Finnish;
- new MIXSim logo, favicon, and README banner (`docs/assets/`);
- `mixsim.scenarios.build_ring_radial_city` and `examples/ring_radial_city.py`, a Helsinki-inspired ring-radial network with 12 signalized intersections (not part of the manuscript);
- `tools/build_website_data.py` regenerates the website replays;
- README and `CITATION.cff` cite the IEEE Access article (doi:10.1109/ACCESS.2026.3769548);
- grid replays of the three spatially heterogeneous compositions of Section VI-F and their homogeneous counterparts.

## 1.2.1 — minimum green for cyclic Max Pressure (IEEE Access final version)

- `CyclicMaxPressureController` takes an optional `min_green_s` (default `0`, no constraint): a phase whose softmax green would be shorter receives the minimum green, and the other phases share the remaining green time in proportion to their softmax shares;
- the revision scripts use `min_green_s = 10` s (`rev_common.MP_MIN_GREEN`), the same minimum green as the demand-proportional fixed-time controller, as in the final paper; the constraint is active only with 5 s lost time and a 120 s cycle and on the corridor at 0% CAV, where TTS changes by less than 0.1%, and all other results are unchanged;
- added `revision/e19_mp_min_green.py` (results with and without the minimum green) and `revision/e20_log_mp_greens.py` (shortest MP green of every run of a revision script);
- added a test for the minimum green.

## 1.2.0 — IEEE Access revision

- added `CyclicMaxPressureController`, a cyclic-phase Max Pressure controller (Le et al., 2015) with the same cycle, phase order, and lost time as the fixed-time controllers; this is the Max Pressure controller of the revised paper;
- the fundamental diagram of an exactly empty cell now uses the composition with the largest capacity by default (`empty_cell_composition="max_capacity"`), so the receiving flow of an empty cell never restricts the inflow below the capacity of the arriving vehicles; the reference composition is only kept as the fallback composition of movements without vehicles, which does not affect any flow; the previous behaviour remains available with `empty_cell_composition="reference"`, and the reference results and all networks of the paper give identical densities and flows with both settings;
- added `revision/` with the scripts that produce the new results of the revised paper (lost time and cycle length, discretization with five demand realizations, state-based RMSE metrics, heterogeneous composition, corridor, literature parameters);
- added tests for the cyclic Max Pressure controller and the empty-cell rule.

## 1.1.0 — travel-time routing revision

- replaced the heuristic occupied-storage routing penalty with an instantaneous state-based link travel-time estimate derived from the current composition-dependent triangular fundamental diagram;
- dynamic and stochastic route choice now use costs with physical units of seconds;
- retained free-flow costs for fixed shortest-path assignment;
- updated routing tests, documentation, manuscript mapping, and reference-result workflow.

## 1.0.0 — manuscript reproducibility release

- organized the public repository into `src/`, `examples/`, `studies/`, `tests/`, `tools/`, and `docs/`;
- added dedicated isolated-intersection and 4x4-grid HTML visualization examples that reuse the exact manuscript demand builders;
- removed development-oriented filename prefixes and renamed public scripts by scientific purpose;
- aligned stochastic-routing sensitivity with the manuscript (`theta = 0.01`);
- documented the held-fixed capacity-weighted Max Pressure baseline and isolated-intersection signal timing;
- standardized system metrics to total accumulation `A+B` and a `1e-4 veh` clearance threshold;
- validated the corrected isolated-intersection CT and grid CAV-penetration TTS/PA reference values;
- added configurable routing-history capture so batch studies avoid unnecessary visualization overhead while HTML examples retain routing playback;
- added multi-version CI, smoke tests for public scripts, and reference-result validation;
- retained only functionality used by the manuscript, public examples, and repository tests;
- removed obsolete MFD/NMFD, Green Wave, intermediate MPC/greedy, duplicate, generated, and cache artifacts.
