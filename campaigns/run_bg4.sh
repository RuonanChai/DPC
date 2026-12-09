#!/bin/bash
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; N="env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node"; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
while pgrep -f "[r]un_v2.mjs queue_b2" >/dev/null; do sleep 5; done
$N harness/run_v3.mjs queue_cn7.jsonl cn7 >> runs/cn7.log 2>&1
if $PY metrics/canary_check.py cn7 > metrics/CANARY_cn7.out 2>&1; then echo CANARY_PASS >> runs/bg4.status
 $N harness/run_v3.mjs queue_b5.jsonl b5 >> runs/b5.log 2>&1
 $N harness/run_v3.mjs queue_b4.jsonl b4 >> runs/b4.log 2>&1
else echo CANARY_FAIL >> runs/bg4.status; fi
# idle machine: LPIPS for trials scored without it (old CSVs kept as *.nolpips.csv)
for s in abl abl2 b3 h1 h2 diag2 diag3 diag4 diag5 diag6; do [ -f results/${s}_TRIALS.csv ] && [ ! -f results/${s}_TRIALS.nolpips.csv ] && cp results/${s}_TRIALS.csv results/${s}_TRIALS.nolpips.csv; $PY -W ignore analysis/score.py $s >> results/lpips_backfill.out 2>&1; done
echo ALL_DONE >> runs/bg4.status
