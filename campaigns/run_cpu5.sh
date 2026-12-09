#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
$PY metrics/rn3_pairs.py > results/rn5_pairs.out 2>&1
for c in "od ac4" "od rac4-od-noenh" "rac4-od-noenh ac4"; do set -- $c; $PY analysis/pairs.py bw $1 $2 > results/bw_$1_vs_$2.txt 2>&1; done
for c in "progs-adapt ac4" "rac4-progs-adapt ac4" "partial ac4"; do set -- $c; $PY analysis/pairs.py u1 $1 $2 > results/u1_$1_vs_$2.txt 2>&1; done
echo done > runs/cpu5.status
