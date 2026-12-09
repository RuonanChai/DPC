#!/bin/bash
# scoring after all physical runs finished
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
for s in u3 iv u2b; do SCORE_WORKERS=12 $PY -W ignore analysis/score.py $s > results/${s}_score.out 2>&1; echo "$s $?" >> runs/cpu3.status; done
W=8 $PY -W ignore metrics/score_real.py rn_cos,rn_lan,rn2,rn3,rn3b > results/rn3_score.out 2>&1; echo "real $?" >> runs/cpu3.status
echo ALL_DONE >> runs/cpu3.status
