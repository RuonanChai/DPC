#!/bin/bash
export DISPLAY=:1; cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; for p in "$@"; do q=${p%%:*}; o=${p##*:}; env -u HTTPS_PROXY -u HTTP_PROXY -u http_proxy -u https_proxy node harness/run_dyn.mjs $q $o >> runs/$o.log 2>&1; done
