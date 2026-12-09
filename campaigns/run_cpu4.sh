#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
SCORE_WORKERS=12 $PY -W ignore analysis/score.py bw > results/bw_score.out 2>&1; echo "bw $?" >> runs/cpu4.status
W=12 $PY -W ignore metrics/score_real.py rn_cos,rn_lan,rn2,rn3,rn3b,rn4,rn5,rlc > results/rn5_score.out 2>&1; echo "real $?" >> runs/cpu4.status
echo ALL_DONE >> runs/cpu4.status
