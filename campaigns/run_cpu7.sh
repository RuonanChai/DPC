#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; PY=/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python
$PY metrics/absolute_delta.py > results/absolute_delta.out 2>&1; echo "rc $?" > runs/cpu7.status
