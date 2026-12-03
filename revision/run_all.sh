#!/usr/bin/env bash
# Reproduce all revision experiments. Run from the revision/ folder.
set -e
mkdir -p out
python e1_degeneration_check.py
python e13_main_studies.py
python e2_e9_experiments.py e2 e3 e7 e8 e9
python e11_heterogeneous_composition.py
python e12_robustness.py fair lv asym corr
python e14_discretization_seeds.py
python e16_state_metrics.py a b c d e60
python e17_maxsupply_check.py
