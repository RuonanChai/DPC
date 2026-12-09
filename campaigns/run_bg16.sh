#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125
until grep -q ALL_DONE runs/bg15.status 2>/dev/null; do sleep 10; done
node harness/lock_run.mjs "./run_cpu10.sh && python3 figures/make_figures.py > results/figures.out 2>&1" > results/lock_run10.out 2>&1; echo FINAL_SCORING_DONE >> runs/bg16.status
