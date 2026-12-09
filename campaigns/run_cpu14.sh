#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
$PY metrics/build_deliverables.py > results/build_deliverables.out 2>&1; cp TRIALS.csv MASTER_ALL_TRIALS.csv; cp PAIRS.csv CONDITION_LEVEL_RESULTS.csv
./run_cpu11.sh >/dev/null 2>&1
echo done > runs/cpu14.status
