#!/bin/bash
# Stage 1-3 for the laptop hand-off. Scoring uses the identical scorer (score_portable = analysis/score.py with a configurable root).
set -e; E=/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
cd $E; mkdir -p results/laptop
$PY analysis/laptop/lap_ingest.py > results/laptop/stage1_ingest.out 2>&1
export DLS_ROOT=$E/laptop_handoff/work
for b in lmain lcos; do [ -d $DLS_ROOT/runs/$b ] && nice -n 10 $PY /home/ruonanchai/research/DLS/DLS_V5/LAPTOP_BUNDLE_20261127/analysis/score_portable.py $b > results/laptop/stage2_score_$b.out 2>&1 || true; done
unset DLS_ROOT
$PY analysis/laptop/lap_analyze.py > results/laptop/stage3_analyze.out 2>&1
echo done
