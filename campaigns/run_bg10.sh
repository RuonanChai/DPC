#!/bin/bash
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125
env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node harness/run_real_v3.mjs queue_rn4.jsonl rn4 >> runs/rn4.log 2>&1
echo RN4_DONE >> runs/bg10.status
