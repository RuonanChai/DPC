#!/bin/bash
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; N="env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node"; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
while kill -0 912573 2>/dev/null || pgrep -f "analysis/[s]core.py" >/dev/null || pgrep -f "metrics/[p]ixel_v1.py" >/dev/null; do sleep 5; done
$N harness/run_v3.mjs queue_cn8.jsonl cn8 >> runs/cn8.log 2>&1
if $PY metrics/canary_check.py cn8 > metrics/CANARY_cn8.out 2>&1; then echo CANARY8_PASS >> runs/bg6.status; $N harness/run_v3.mjs queue_b5b.jsonl b5 >> runs/b5.log 2>&1; $N harness/run_v3.mjs queue_b4.jsonl b4 >> runs/b4.log 2>&1; else echo CANARY8_FAIL >> runs/bg6.status; fi
$N harness/run_v3.mjs queue_uc.jsonl uc >> runs/uc.log 2>&1
$PY metrics/arm_canary.py > metrics/ARM_CANARY.out 2>&1; R=$?; echo "ARM_CANARY $R" >> runs/bg6.status
if [ $R = 0 ]; then $N harness/run_real.mjs queue_rn2.jsonl rn2 >> runs/rn2.log 2>&1; $N harness/run_v3.mjs queue_u1.jsonl u1 >> runs/u1.log 2>&1; $N harness/run_v3.mjs queue_u0.jsonl u0 >> runs/u0.log 2>&1; fi
echo ALL_DONE >> runs/bg6.status
