#!/bin/bash
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; S=runs/bg15.status
while pgrep -f "[r]un_bg13.sh" >/dev/null; do sleep 10; done
env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node harness/run_v6.mjs queue_rac4eq.jsonl rac4eq >> runs/rac4eq.log 2>&1; echo RAC4EQ_DONE >> $S
echo ALL_DONE >> $S
