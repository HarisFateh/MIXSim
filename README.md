<a href="https://harisfateh.github.io/MIXSim/"><img src="docs/assets/banner.svg" alt="MIXSim" width="560"></a>

[![IEEE Access](https://img.shields.io/badge/IEEE%20Access-10.1109%2FACCESS.2026.3769548-00629B.svg)](https://doi.org/10.1109/ACCESS.2026.3769548)
[![Project page](https://img.shields.io/badge/project%20page-live%20replays-2F80ED.svg)](https://harisfateh.github.io/MIXSim/)
[![CI](https://github.com/HarisFateh/MIXSim/actions/workflows/ci.yml/badge.svg)](https://github.com/HarisFateh/MIXSim/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**[Project page and live replays](https://harisfateh.github.io/MIXSim/)** · **[Paper (IEEE Access)](https://doi.org/10.1109/ACCESS.2026.3769548)** · **[Tutorial](docs/two_intersection_tutorial.md)** · **[Reproduce the paper](docs/reproduce_manuscript.md)** · **[Cite](#citation)**

MIXSim is a **multiclass first order macroscopic traffic simulation framework** for mixed-autonomy signalized urban networks. Human-driven vehicles (HDVs) and Connected and Automated Vehicles (CAVs) are represented as separate classes within origin-destination commodities. The local class composition sets both the triangular fundamental diagram of every cell and the saturation flow of every signalized movement, coupled with routing and signal control (fixed time, demand-proportional fixed time, and cyclic Max Pressure).

The model and its numerical experiments are published in **IEEE Access**:

> M. Haris and C. Roncoli, "MIXSim: A multiclass first order traffic model with composition-dependent dynamics for mixed-autonomy urban networks," *IEEE Access*, 2026. doi: [10.1109/ACCESS.2026.3769548](https://doi.org/10.1109/ACCESS.2026.3769548)

<a href="https://harisfateh.github.io/MIXSim/#explore"><img src="docs/assets/preview.png" alt="Interactive replay on the MIXSim project page" width="820"></a>

<sub>Cell-by-cell replay of the ring-radial city network on the <a href="https://harisfateh.github.io/MIXSim/#explore">project page</a> (fixed-time control, 50% CAV).</sub>

This repository contains the simulation core, reproducible manuscript studies, interactive HTML visualization examples, automated tests, documentation, validated reference results, and the source of the project page.

## Installation

```bash
git clone https://github.com/HarisFateh/MIXSim.git
cd MIXSim
python -m pip install -e ".[dev]"
pytest -q
```

Python 3.10 or newer is required.

## Quick start

The two-intersection tutorial is the recommended first example:

```bash
python examples/two_intersection_tutorial.py --quick --skip-html
```

For the complete tutorial, including the standalone interactive HTML replay:

```bash
python examples/two_intersection_tutorial.py
```

The tutorial contains two signalized intersections with genuine OD-dependent route choices and demonstrates multiclass commodities, movement-specific saturation, virtual-origin queues, signal phases, routing fractions, conservation diagnostics, and browser-based playback.

See [docs/two_intersection_tutorial.md](docs/two_intersection_tutorial.md).

## Interactive HTML examples using the manuscript demand

Two dedicated visualization examples use the **same demand builders as the numerical studies**, avoiding duplicated or inconsistent demand definitions.

### Isolated intersection

```bash
python examples/isolated_intersection_visualization.py
```

This uses the manuscript one-hour isolated-intersection demand profile and signal plan. The generated replay is:

```text
outputs/isolated_intersection_visualization/isolated_intersection.html
```

### 4x4 grid

```bash
python examples/grid_network_visualization.py
```

This uses the manuscript one-hour grid OD demand, dynamic shortest-path routing, and the capacity-weighted Max Pressure baseline used in the CAV-penetration study. The generated replay is:

```text
outputs/grid_network_visualization/grid_network.html
```

See [docs/html_visualizations.md](docs/html_visualizations.md) for options and file-size guidance.

### Ring-radial city

```bash
python examples/ring_radial_city.py --cav-share 0.5 --controller mp
```

A Helsinki-inspired network with six arterials, an inner and an outer ring, and 12 signalized intersections (`mixsim.scenarios.build_ring_radial_city`). It is used for the city replays on the project page and is not part of the manuscript.

### Real city networks (Berlin)

```bash
python cities/run_city.py --list          # the 352 runs of the city study
python cities/run_city.py --job 12        # one run: Friedrichshain, MP, 50 % CAV
python cities/analyze.py                  # tables, figures and report from the results
```

Four inner-city street networks of Berlin (Friedrichshain, Prenzlauer Berg, Mitte, Tiergarten) from the [Transportation Networks for Research](https://github.com/bstabler/TransportationNetworks) repository, converted to multi-lane MIXSim networks with inferred two-phase signals. The study repeats the paper's experiments on them, and its results are on the [city page](https://harisfateh.github.io/MIXSim/cities.html) of the project page. Four more city centres (San Francisco, Athens, Barcelona, Shanghai) can be built from OpenStreetMap with real streets and signals and synthetic demand. See [cities/README.md](cities/README.md) for the conversion rules, the experiments and the Slurm scripts for CSC Roihu. The data are for academic research only.

## Project page

The project page in `docs/` is a static page (`docs/index.html`) with replays generated by MIXSim. To regenerate the replay data and preview the site locally:

```bash
python tools/build_website_data.py
python -m http.server --directory docs 8000
```

## Reproducible numerical studies

| Study | Script |
|---|---|
| Isolated intersection: CAV penetration | `studies/isolated_intersection_cav_penetration.py` |
| 4x4 grid: CAV penetration | `studies/grid_cav_penetration.py` |
| 4x4 grid: CAV time gap | `studies/grid_cav_time_gap.py` |
| 4x4 grid: mixed autonomy × signal control | `studies/grid_signal_control_comparison.py` |
| Demand-profile figures | `studies/generate_demand_profiles.py` |
| Fundamental-diagram figures | `studies/figures/composition_dependent_fd.py`, `studies/figures/fd_sensitivity.py` |

Quick smoke tests:

```bash
python studies/isolated_intersection_cav_penetration.py --quick
python studies/grid_cav_penetration.py --quick
python studies/grid_cav_time_gap.py --quick
python studies/grid_signal_control_comparison.py --quick
```

Full reproduction instructions are in [docs/reproduce_manuscript.md](docs/reproduce_manuscript.md).

## Metric convention

All reported system-level metrics use physical network accumulation `A(t)` plus virtual-origin queues `B(t)`:

```text
TST = dt/3600 * sum_t [A(t) + B(t)]
PA  = max_t [A(t) + B(t)]
CT  = first post-demand state with A(t) + B(t) <= 1e-4 veh
```

Validated numerical targets are stored in `reference_results/`.

## Validation

Continuous integration runs on Python 3.10, 3.11, and 3.12. Local fast validation is:

```bash
python -m pip install -e ".[dev]"
python -m pip check
pytest -q
python -m compileall -q src examples studies tools
python examples/isolated_intersection_visualization.py --quick --output-dir outputs/ci_isolated_visual
python examples/grid_network_visualization.py --quick --output-dir outputs/ci_grid_visual
```

After running the full numerical studies:

```bash
python tools/validate_reference_results.py
```

See [RELEASE_VALIDATION.md](RELEASE_VALIDATION.md) for the release validation record and [REPRODUCIBILITY_NOTES.md](REPRODUCIBILITY_NOTES.md) for reproducibility decisions.

## Repository structure

```text
src/mixsim/          simulation library
examples/            tutorials and interactive HTML visualization examples
studies/             reproducible manuscript studies and figure scripts
cities/              real Berlin networks, city study, analysis and Roihu scripts
tests/               automated unit and regression tests
tools/               reference-result validation utilities
docs/                project page (index.html, data/, assets/), tutorials, model mapping, and reproduction notes
reference_results/   validated manuscript table values
```

Generated outputs, caches, build products, and virtual environments are excluded by `.gitignore`.

## Citation

If you use MIXSim in your research, please cite the IEEE Access article:

**Muhammad Haris and Claudio Roncoli,**
*MIXSim: A multiclass first order traffic model with composition-dependent dynamics for mixed-autonomy urban networks,*
IEEE Access, 2026. doi: [10.1109/ACCESS.2026.3769548](https://doi.org/10.1109/ACCESS.2026.3769548)

```bibtex
@article{haris2026mixsim,
  author  = {Haris, Muhammad and Roncoli, Claudio},
  title   = {{MIXSim}: A multiclass first order traffic model with composition-dependent dynamics for mixed-autonomy urban networks},
  journal = {IEEE Access},
  year    = {2026},
  doi     = {10.1109/ACCESS.2026.3769548}
}
```

The preprint is available as [arXiv:2610.23714](https://arxiv.org/abs/2610.23714).

## License

MIXSim is released under the MIT License. See [LICENSE](LICENSE).
