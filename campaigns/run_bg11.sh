#!/bin/bash
export DISPLAY=:1 DLS_IF=wlP1p1s0; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125
env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node harness/run_real_v4.mjs queue_rn5.jsonl rn5 >> runs/rn5.log 2>&1
echo RN5_DONE >> runs/bg11.status
