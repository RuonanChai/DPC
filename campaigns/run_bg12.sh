#!/bin/bash
# FINAL chain (serial, single executor): RN5 -> C bandwidth -> B COS throttled -> wait cable -> preflight -> Ethernet LAN/COS -> B LAN throttled. No offline scoring until ALL_DONE.
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; N="env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node"; S=runs/bg12.status
until grep -q RN5_DONE runs/bg11.status 2>/dev/null; do sleep 15; done; echo RN5_SEEN >> $S
$N harness/run_v6.mjs queue_bw.jsonl bw >> runs/bw.log 2>&1; echo BW_DONE >> $S
DLS_IF=wlP1p1s0 $N harness/run_real_v5.mjs queue_rlc.jsonl rlc >> runs/rlc.log 2>&1; echo RLC_DONE >> $S
echo WAITING_FOR_CABLE >> $S; IF=""
until [ -n "$IF" ]; do for i in enP2p1s0 mgbe0_0 mgbe1_0 mgbe2_0 mgbe3_0; do [ "$(cat /sys/class/net/$i/carrier 2>/dev/null)" = 1 ] && IF=$i && break; done; [ -n "$IF" ] || sleep 10; done
echo "CARRIER $IF $(date -u +%T)" >> $S; for k in $(seq 1 45); do ip -4 -br addr show $IF | grep -q "[0-9]\.[0-9]" && break; sleep 2; done; sleep 10
./run_eth.sh $IF || { echo ETH_STOPPED >> $S; exit 1; }
DLS_IF=$IF $N harness/run_real_v5.mjs queue_rll.jsonl rll >> runs/rll.log 2>&1; echo RLL_DONE >> $S
echo ALL_DONE >> $S
