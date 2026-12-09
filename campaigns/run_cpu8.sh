#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; python3 figures/make_figures.py > results/figures.out 2>&1; echo "rc $?" > runs/cpu8.status
