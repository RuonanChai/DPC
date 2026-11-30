#!/bin/bash
# Regenerate the figures that are computed from the published tables and compare them, rasterized, with the PDFs in the repository.
# Figs. 1, 2 and 5 of the paper need the raw per-request logs and captured frames, which are not in this repository.
# usage: repro/regenerate_figures.sh <workdir created by repro/localize.py>
set -euo pipefail; W=$(cd "$1" && pwd); F="$W/figures/v5_net"; mkdir -p "$W/figcheck/ref"
for f in fig_quality_time fig_baselines fig_operating fig_dpc_design; do cp "$F/$f.pdf" "$W/figcheck/ref/$f.pdf"; done
(cd "$F" && python3 make_v5_stats.py >/dev/null && python3 make_fig_design.py >/dev/null)
fail=0
for f in fig_quality_time fig_baselines fig_operating fig_dpc_design; do
  pdftoppm -r 150 -png "$W/figcheck/ref/$f.pdf" "$W/figcheck/ref_$f"; pdftoppm -r 150 -png "$F/$f.pdf" "$W/figcheck/new_$f"
  a=$(cat "$W"/figcheck/ref_$f*.png | sha256sum | cut -c1-16); b=$(cat "$W"/figcheck/new_$f*.png | sha256sum | cut -c1-16)
  if [ "$a" = "$b" ]; then echo "OK   $f (rasterized pages identical)"; else echo "DIFF $f"; fail=1; fi
done
exit $fail
