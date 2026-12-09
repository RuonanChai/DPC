#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
$PY metrics/recompute_v2.py > results/recompute_v2.out 2>&1; $PY metrics/build_master.py > results/build_master.out 2>&1; $PY metrics/build_deliverables.py > results/build_deliverables.out 2>&1
cp TRIALS.csv MASTER_ALL_TRIALS.csv; cp MASTER_TRIALS.csv MASTER_ALL_METRICS.csv; cp PAIRS.csv CONDITION_LEVEL_RESULTS.csv; cp METRICS_COMPLETENESS.csv METRICS_COMPLETENESS_MATRIX.csv
echo done > runs/cpu6.status
