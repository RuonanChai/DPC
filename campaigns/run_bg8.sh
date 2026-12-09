#!/bin/bash
# chain after U1b + LAN copy. No physical trial while CPU scoring/bounds run.
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; N="env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node"; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python; S=runs/bg8.status
until grep -q U1B_DONE runs/bg7.status 2>/dev/null && grep -q DEPLOY_DONE realnet/deploy_lan.log 2>/dev/null; do sleep 10; done
SCORE_WORKERS=10 $PY -W ignore analysis/score.py u1b > results/u1b_score.out 2>&1; echo "SCORE_U1B $?" >> $S
$PY analysis/chunk_bounds.py > results/chunk_bounds.out 2>&1; R=$?; echo "BOUNDS $R" >> $S; [ $R = 0 ] || { echo STOP_BOUNDS >> $S; exit 1; }
python3 build_q_v4.py > results/build_q_v4.out 2>&1; R=$?; echo "QUEUES $R" >> $S; [ $R = 0 ] || { echo STOP_QUEUES >> $S; exit 1; }
$N harness/run_v4.mjs queue_uc2.jsonl uc2 >> runs/uc2.log 2>&1; $PY metrics/arm_canary2.py > metrics/ARM_CANARY2.out 2>&1; R1=$?; echo "ARM_CANARY2 $R1" >> $S
mkdir -p runs/cn9; cp -rn runs/cn7/ref-v3-cozy-orbit_hold runs/cn9/; $N harness/run_v4.mjs queue_cn9.jsonl cn9 >> runs/cn9.log 2>&1; $PY metrics/canary_check.py cn9 > metrics/CANARY_cn9.out 2>&1; R2=$?; echo "CANARY9 $R2" >> $S
[ $R1 = 0 ] && [ $R2 = 0 ] || { echo STOP_CANARY >> $S; exit 1; }
tail -1 realnet/verify_LAN_after.out | grep -q "^DEPLOYABLE" && { echo "LAN DEPLOYABLE" >> $S; $N harness/run_real_v2.mjs queue_rn3lan.jsonl rn3 >> runs/rn3.log 2>&1; echo RN3LAN_DONE >> $S; } || echo "LAN NOT DEPLOYABLE" >> $S
$N harness/run_real_v2.mjs queue_rn3cos.jsonl rn3 >> runs/rn3.log 2>&1; echo RN3COS_DONE >> $S
$N harness/run_v4.mjs queue_u2.jsonl u2 >> runs/u2.log 2>&1; echo U2_DONE >> $S
$N harness/run_v4.mjs queue_u3.jsonl u3 >> runs/u3.log 2>&1; echo U3_DONE >> $S
$N harness/run_v4.mjs queue_ivref.jsonl refs >> runs/ivref.log 2>&1; $N harness/run_v4.mjs queue_iv.jsonl iv >> runs/iv.log 2>&1; echo IV_DONE >> $S
echo ALL_DONE >> $S
