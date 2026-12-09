#!/bin/bash
# resume Ethernet once ANY wired port has an IPv4 address (no network configuration is changed here)
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; S=runs/bg13.status; IF=""
until [ -n "$IF" ]; do for i in enP2p1s0 mgbe0_0 mgbe1_0 mgbe2_0 mgbe3_0; do ip -4 -br addr show $i 2>/dev/null | grep -q "[0-9]\.[0-9]" && IF=$i && break; done; [ -n "$IF" ] || sleep 10; done
echo "IPV4 $(ip -4 -br addr show $IF) $(date -u +%T)" >> $S; sleep 15
./run_eth.sh $IF || { echo ETH_STOPPED >> $S; exit 1; }
DLS_IF=$IF env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node harness/run_real_v5.mjs queue_rll.jsonl rll >> runs/rll.log 2>&1; echo RLL_DONE >> $S
echo ALL_DONE >> $S
