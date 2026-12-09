#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
for c in "rac4-strict ac4" "rac4-partial ac4" "rac4-progs-adapt ac4" "strict ac4" "partial ac4" "progs-adapt ac4" "od ac4"; do set -- $c; $PY analysis/pairs.py u1 $1 $2 > results/u1_$1_vs_$2.txt 2>&1; done
$PY metrics/absolute_delta.py > results/absolute_delta.out 2>&1; python3 figures/make_figures_v2.py > results/figures_v2.out 2>&1; echo done > runs/cpu13.status
