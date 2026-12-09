#!/bin/bash
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; N="env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node"; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
while pgrep -f "[r]un_bg4.sh" >/dev/null; do sleep 10; done
$N harness/run_v3.mjs queue_uc.jsonl uc >> runs/uc.log 2>&1
$PY metrics/arm_canary.py > metrics/ARM_CANARY.out 2>&1; echo "ARM_CANARY $?" >> runs/bg5.status
if tail -1 runs/bg5.status | grep -q "ARM_CANARY 0"; then
 $N harness/run_real.mjs queue_rn2.jsonl rn2 >> runs/rn2.log 2>&1
 $N harness/run_v3.mjs queue_u1.jsonl u1 >> runs/u1.log 2>&1
 $N harness/run_v3.mjs queue_u0.jsonl u0 >> runs/u0.log 2>&1
fi
echo ALL_DONE >> runs/bg5.status
