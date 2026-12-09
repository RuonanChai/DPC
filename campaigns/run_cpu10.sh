#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python; S=runs/cpu10.status
W=12 $PY -W ignore metrics/score_real.py rn_cos,rn_lan,rn2,rn3,rn3b,rn4,rn5,rlc,rne,rll > results/rne_score.out 2>&1; echo "real $?" >> $S
$PY metrics/rn3_pairs.py > results/rne_pairs.out 2>&1; echo "pairs $?" >> $S
$PY metrics/rac4_equivalence.py > results/rac4_equivalence.out 2>&1; echo "rac4eq $?" >> $S
$PY metrics/recompute_v2.py > results/recompute_v2.out 2>&1; $PY metrics/build_master.py > results/build_master.out 2>&1; $PY metrics/build_deliverables.py > results/build_deliverables.out 2>&1; cp TRIALS.csv MASTER_ALL_TRIALS.csv; cp MASTER_TRIALS.csv MASTER_ALL_METRICS.csv; cp PAIRS.csv CONDITION_LEVEL_RESULTS.csv; cp METRICS_COMPLETENESS.csv METRICS_COMPLETENESS_MATRIX.csv; echo "master $?" >> $S
$PY metrics/absolute_delta.py > results/absolute_delta.out 2>&1; echo "absdelta $?" >> $S
echo ALL_DONE >> $S
