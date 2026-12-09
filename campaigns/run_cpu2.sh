#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
for s in u1 b4 u0; do SCORE_WORKERS=10 nice -n 5 $PY -W ignore analysis/score.py $s > results/${s}_score.out 2>&1; echo "$s $?" >> runs/cpu2.status; done
nice -n 5 $PY -W ignore metrics/score_real.py rn_cos,rn_lan,rn2 > results/rn2_score.out 2>&1; echo "real $?" >> runs/cpu2.status
echo ALL_DONE >> runs/cpu2.status
