#!/bin/bash
# Regenerate the figures that are computed from the published tables and compare them, rasterized, with the PDFs in the repository.
#   paper Figs. 3, 4, 7: figures/v6_net (make_fig_design_v6.py, make_v6_stats.py)
#   paper Fig. 6 (locked) and the earlier v5 versions: figures/v5_net (make_v5_stats.py, make_fig_design.py)
# Figs. 1, 2 and 5 need the raw per-request logs and captured frames, which are not in this repository.
# usage: repro/regenerate_figures.sh <workdir created by repro/localize.py>
set -euo pipefail; W=$(cd "$1" && pwd); mkdir -p "$W/figcheck/ref"
check() {  # dir name
  local D="$W/figures/$1"; local f="$2"; cp "$D/$f.pdf" "$W/figcheck/ref/$1_$f.pdf"; }
for f in fig_quality_time fig_baselines fig_operating fig_dpc_design; do check v5_net $f; done
for f in fig_quality_time fig_operating fig_dpc_design; do check v6_net $f; done
(cd "$W/figures/v5_net" && python3 make_v5_stats.py >/dev/null 2>&1 && python3 make_fig_design.py >/dev/null 2>&1)
(cd "$W/figures/v6_net" && python3 make_v6_stats.py >/dev/null 2>&1 && python3 make_fig_design_v6.py >/dev/null 2>&1)
fail=0
for spec in v6_net:fig_dpc_design:3 v6_net:fig_quality_time:4 v5_net:fig_baselines:6 v6_net:fig_operating:7 v5_net:fig_quality_time:- v5_net:fig_operating:- v5_net:fig_dpc_design:-; do
  d=${spec%%:*}; r=${spec#*:}; f=${r%%:*}; n=${r#*:}
  pdftoppm -r 150 -png "$W/figcheck/ref/${d}_$f.pdf" "$W/figcheck/ref_${d}_$f"; pdftoppm -r 150 -png "$W/figures/$d/$f.pdf" "$W/figcheck/new_${d}_$f"
  a=$(cat "$W"/figcheck/ref_${d}_$f*.png | sha256sum | cut -c1-16); b=$(cat "$W"/figcheck/new_${d}_$f*.png | sha256sum | cut -c1-16)
  tag=$([ "$n" = "-" ] && echo "earlier version" || echo "paper Fig. $n")
  if [ "$a" = "$b" ]; then echo "OK   $d/$f ($tag; rasterized pages identical)"; else echo "DIFF $d/$f ($tag)"; fail=1; fi
done
# Supplementary Figs. 8-10 (supplementary/r16/analysis/supp_r16), compared with the submitted PDFs in figures/supp
S="$W/figcheck/supp"; mkdir -p "$S"
for spec in fig_lookahead:8 fig_framecost:9 fig_model:10; do
  f=${spec%%:*}; n=${spec#*:}
  if ! (cd "$W/supplementary/r16/analysis/supp_r16" && python3 "$f.py" "$S" >/dev/null 2>&1); then echo "FAIL supp/$f (Supplementary Fig. $n; script error)"; fail=1; continue; fi
  v=$(cmp -s "$S/supp_$f.values.json" "$W/figures/supp/supp_$f.values.json" && echo "values identical" || echo "values differ")
  pdftoppm -r 150 -png "$W/figures/supp/supp_$f.pdf" "$W/figcheck/ref_supp_$f"; pdftoppm -r 150 -png "$S/supp_$f.pdf" "$W/figcheck/new_supp_$f"
  a=$(cat "$W"/figcheck/ref_supp_$f*.png | sha256sum | cut -c1-16); b=$(cat "$W"/figcheck/new_supp_$f*.png | sha256sum | cut -c1-16)
  if [ "$a" = "$b" ] && [ "$v" = "values identical" ]; then echo "OK   supp/$f (Supplementary Fig. $n; $v, rasterized pages identical)"
  elif [ "$v" = "values identical" ]; then echo "OK   supp/$f (Supplementary Fig. $n; $v, raster differs: font or renderer)"
  else echo "DIFF supp/$f (Supplementary Fig. $n; $v)"; fail=1; fi
done
exit $fail
