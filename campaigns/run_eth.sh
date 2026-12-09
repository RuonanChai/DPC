#!/bin/bash
# usage: ./run_eth.sh <wired-if>. Runs only after the preflight passes.
IF=${1:?wired interface}; export DISPLAY=:1 DLS_IF=$IF; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125
realnet/eth_preflight.sh $IF > realnet/eth_preflight.out 2>&1 || { echo ETH_PREFLIGHT_FAIL >> runs/eth.status; exit 1; }; echo ETH_PREFLIGHT_PASS >> runs/eth.status
N="env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node"
$N harness/run_real_v4.mjs queue_rne_lan.jsonl rne >> runs/rne.log 2>&1; echo RNE_LAN_DONE >> runs/eth.status
$N harness/run_real_v4.mjs queue_rne_cos.jsonl rne >> runs/rne.log 2>&1; echo RNE_COS_DONE >> runs/eth.status
echo ALL_DONE >> runs/eth.status
