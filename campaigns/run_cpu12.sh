#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; /home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/venv/bin/python analysis/verify_rac4_lossless.py cozy hobbiton coit poland > results/rac4_lossless.out 2>&1; echo "rc $?" > runs/cpu12.status
