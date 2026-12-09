#!/bin/bash
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; N="env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node"
$N harness/run_v3.mjs queue_u1b.jsonl u1b >> runs/u1b.log 2>&1
echo U1B_DONE >> runs/bg7.status
