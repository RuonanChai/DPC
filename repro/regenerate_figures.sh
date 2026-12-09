#!/bin/bash
# Regenerate the figures that are computed from the published tables and compare them with the PDFs in the repository.
#   paper Figs. 3, 4, 7: figures/v6_net (make_fig_design_v6.py, make_v6_stats.py)
#   paper Fig. 6 (locked) and the earlier v5 versions: figures/v5_net (make_v5_stats.py, make_fig_design.py)
#   Supplementary Figs. 8-10: supplementary/r16/analysis/supp_r16, compared with figures/supp
# Figs. 1, 2 and 5 need the raw per-request logs and captured frames, which are not in this repository.
# repro/compare_figure.py separates the outcomes: plotted values must be exactly equal where a values file exists (no
# tolerance); IDENTICAL = same raster; FONT_ONLY = same text at the same positions and identical pixels outside the text,
# i.e. only glyph rendering differs (another Arial version); CONTENT or VALUES fail the check.
# usage: repro/regenerate_figures.sh <workdir created by repro/localize.py>   (python3 must have matplotlib 3.6.3, scipy, Pillow)
set -euo pipefail; W=$(cd "$1" && pwd); R="$W/figcheck/ref"; mkdir -p "$R" "$W/figcheck/supp"
CMP="python3 $W/repro/compare_figure.py"
for f in fig_quality_time fig_baselines fig_operating fig_dpc_design; do cp "$W/figures/v5_net/$f.pdf" "$R/v5_net_$f.pdf"; done
for f in fig_quality_time fig_operating fig_dpc_design; do cp "$W/figures/v6_net/$f.pdf" "$R/v6_net_$f.pdf"; done
for f in fig_quality_time fig_operating; do cp "$W/figures/v6_net/$f.values.json" "$R/v6_net_$f.values.json"; done
cp "$W/figures/v5_net/v5_values.json" "$R/v5_net_v5_values.json"
(cd "$W/figures/v5_net" && python3 make_v5_stats.py >/dev/null 2>&1 && python3 make_fig_design.py >/dev/null 2>&1)
(cd "$W/figures/v6_net" && python3 make_v6_stats.py >/dev/null 2>&1 && python3 make_fig_design_v6.py >/dev/null 2>&1)
fail=0
report() {  # label tag ref new [values ref new]
  local label="$1" tag="$2"; shift 2; local out
  if out=$($CMP "$@" 2>&1); then echo "OK   $label ($tag; $out)"; else echo "FAIL $label ($tag; $out)"; fail=1; fi; }
report v6_net/fig_dpc_design "paper Fig. 3" "$R/v6_net_fig_dpc_design.pdf" "$W/figures/v6_net/fig_dpc_design.pdf"
report v6_net/fig_quality_time "paper Fig. 4" "$R/v6_net_fig_quality_time.pdf" "$W/figures/v6_net/fig_quality_time.pdf" \
  --values "$R/v6_net_fig_quality_time.values.json" "$W/figures/v6_net/fig_quality_time.values.json"
report v5_net/fig_baselines "paper Fig. 6" "$R/v5_net_fig_baselines.pdf" "$W/figures/v5_net/fig_baselines.pdf" \
  --values "$R/v5_net_v5_values.json" "$W/figures/v5_net/v5_values.json"
report v6_net/fig_operating "paper Fig. 7" "$R/v6_net_fig_operating.pdf" "$W/figures/v6_net/fig_operating.pdf" \
  --values "$R/v6_net_fig_operating.values.json" "$W/figures/v6_net/fig_operating.values.json"
for f in fig_quality_time fig_operating fig_dpc_design; do
  report "v5_net/$f" "earlier version" "$R/v5_net_$f.pdf" "$W/figures/v5_net/$f.pdf"; done
S="$W/figcheck/supp"
for spec in fig_lookahead:8 fig_framecost:9 fig_model:10; do
  f=${spec%%:*}; n=${spec#*:}
  if ! (cd "$W/supplementary/r16/analysis/supp_r16" && python3 "$f.py" "$S" >/dev/null 2>&1); then echo "FAIL supp/$f (Supplementary Fig. $n; script error)"; fail=1; continue; fi
  report "supp/$f" "Supplementary Fig. $n" "$W/figures/supp/supp_$f.pdf" "$S/supp_$f.pdf" \
    --values "$W/figures/supp/supp_$f.values.json" "$S/supp_$f.values.json"
done
exit $fail
