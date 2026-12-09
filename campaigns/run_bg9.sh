#!/bin/bash
# after run_bg8: canary uc3 for the dependency-closed SGSS-style arm, then U2b and RN3b
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; N="env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node"; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python; S=runs/bg9.status
while kill -0 1206708 2>/dev/null; do sleep 20; done
$N harness/run_v5.mjs queue_uc3.jsonl uc3 >> runs/uc3.log 2>&1; $PY metrics/arm_canary3.py > metrics/ARM_CANARY3.out 2>&1; R=$?; echo "ARM_CANARY3 $R" >> $S
[ $R = 0 ] || { echo STOP_CANARY3 >> $S; exit 1; }
$N harness/run_v5.mjs queue_u2b.jsonl u2b >> runs/u2b.log 2>&1; echo U2B_DONE >> $S
$N harness/run_real_v3.mjs queue_rn3b.jsonl rn3b >> runs/rn3b.log 2>&1; echo RN3B_DONE >> $S
echo ALL_DONE >> $S
