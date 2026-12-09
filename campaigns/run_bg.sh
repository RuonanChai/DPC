#!/bin/bash
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node harness/run.mjs $1 $2 >> runs/$2.log 2>&1
