#!/bin/bash
# CPU-only scoring while no physical trial runs; run_bg6.sh waits for it
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
[ -f metrics/PIXEL_IMPROVEMENT.float32_v1.csv ] || cp PIXEL_IMPROVEMENT.csv metrics/PIXEL_IMPROVEMENT.float32_v1.csv
SCORE_WORKERS=4 nice -n 10 $PY -W ignore analysis/score.py b2 > results/b2_score.out 2>&1
W=4 nice -n 10 $PY metrics/pixel_v1.py > results/pixel_v1_recompute.out 2>&1
echo CPU1_DONE >> runs/cpu1.status
