#!/bin/bash
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; N="env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node"
$N harness/run_dyn.mjs queue_b3.jsonl b3 >> runs/b3.log 2>&1
$N harness/run_v2.mjs queue_b1.jsonl b1 >> runs/b1.log 2>&1
$N harness/run_real.mjs queue_rn_COS_WIFI.jsonl rn_cos >> runs/rn_cos.log 2>&1
$N harness/run_real.mjs queue_rn_LAN_WIFI.jsonl rn_lan >> runs/rn_lan.log 2>&1
$N harness/run_v2.mjs queue_b2.jsonl b2 >> runs/b2.log 2>&1
