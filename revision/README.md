# Revision experiments (IEEE Access resubmission)

Scripts that produce the new and updated results of the revised paper
*MIXSim: A multiclass first order traffic model with composition-dependent dynamics
for mixed-autonomy urban networks*. They reuse the package in `src/mixsim` and the
manuscript builders in `studies/common.py`.

Run from this folder after `pip install -e .` (and `pip install pandas`):

```bash
cd revision
bash run_all.sh            # everything (several hours on a laptop)
python e12_robustness.py fair   # or any single experiment
```

Results are written to `revision/out/` (not tracked).

| Script | Paper section | What it computes |
|---|---|---|
| `e1_degeneration_check.py` | Sec. V | MIXSim with one class vs. an independently written single-class CTM |
| `e16_state_metrics.py a` | Sec. V | RMSE of cell densities and flows between the two implementations |
| `e13_main_studies.py` | Sec. VI-B to VI-D | Main grid studies with the cyclic Max Pressure controller, no-lost-time baseline |
| `e2_e9_experiments.py e8` | Sec. VI-E, Fig. 8 | All combinations of CAV share and CAV time gap |
| `e16_state_metrics.py b` | Sec. VI-E | Equal demand-weighted time gap gives equal traffic states |
| `e11_heterogeneous_composition.py` | Sec. VI-F, Table 6 | Different CAV shares per OD pair vs. uniform share |
| `e16_state_metrics.py d` | Sec. VI-F | Link CAV shares, capacities and density RMSE of the heterogeneous cases |
| `e2_e9_experiments.py e7` | Sec. VI-E, Fig. 9 | Demand level |
| `e12_robustness.py fair` | Sec. VI-G, Table 7, Fig. 10 | 5 s lost time for cycle lengths 60, 90, 120 s, and the no-lost-time case |
| `e12_robustness.py lv asym corr` | Sec. VI-H, Table 8 | Standstill spacing, asymmetric demand, two-intersection corridor |
| `e2_e9_experiments.py e9` | Sec. VI-H, Table 8 | Literature-based parameter set |
| `e2_e9_experiments.py e2` | Sec. III-E | Whether the movement saturation constraint is binding |
| `e19_mp_min_green.py` | Sec. IV-E, Table 7, Fig. 7 | MP with and without the 10 s minimum green where it is active (lost time with C = 120 s, corridor at 0% CAV) |
| `e20_log_mp_greens.py <script> [args]` | Sec. IV-E | Logs the shortest MP green of every run of another script |
| `e14_discretization_seeds.py` | App. B-A, Fig. 13 | Three resolutions, five demand realizations, TTS |
| `e16_state_metrics.py e60` | App. B-A | Link density and outflow RMSE against the 50 m solution |
| `e2_e9_experiments.py e3`, `e16_state_metrics.py c`, `e17_maxsupply_check.py` | App. B-B | Composition of empty cells |

## Model settings used in the revised paper

- Max Pressure is `mixsim.CyclicMaxPressureController` (cyclic phase order, softmax green
  split with `eta = 0.02 1/veh`, class weights `tau_m / 0.9 s`), with the same cycle,
  lost time, and minimum green (`min_green_s = 10`, `rev_common.MP_MIN_GREEN`) as the
  fixed-time controllers. The minimum green is active only with 5 s lost time and
  C = 120 s and on the corridor at 0% CAV, where it changes TTS by less than 0.1%; in all
  other experiments the shortest MP green is at least 10.5 s.
- The receiving flow of an exactly empty cell is the largest capacity of any composition
  (`CTMSimulator(..., empty_cell_composition="max_capacity")`, the default). The reference
  composition (network-wide CAV share) is only the fallback composition of movements without
  vehicles. The previous behaviour is available with `empty_cell_composition="reference"`;
  `e17_maxsupply_check.py` shows that both give identical densities and flows in all networks
  of the paper, and `tools/validate_reference_results.py` passes with the new default.
