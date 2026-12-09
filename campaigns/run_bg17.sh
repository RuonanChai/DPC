#!/bin/bash
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125
env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node harness/run_v6.mjs queue_eq2.jsonl eq2 >> runs/eq2.log 2>&1; echo EQ2_DONE >> runs/bg17.status
