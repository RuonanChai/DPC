# Figures and tables of the main text: scripts and data

All paths are relative to the research directory (and to the root of the artifact repository, which keeps the same layout).
Scripts in `figures/v6_net/` write the PDF, a `*.values.json` file with every plotted value, and a `*.layout.json` sidecar used by
`figures/v6_net/make_layout_audit.py` (whitespace, smallest font, text overlaps, legend over data); results are in
`FIGURE_LAYOUT_AUDIT.csv`.

| Item | PDF | Script | Data |
|---|---|---|---|
| Fig. 1 Bytes to visibility | `figures/v6_net/fig_bytes.pdf` | `figures/v6_net/make_v6_trace.py` | raw logs `runs/u1b/*/{DONE,R,net}.json` (not in the repository; index in `evidence_packet_20261126/RAW_LOG_INDEX.txt`), chunk headers via `audits/G_model/extract.py`; first child request from `audits/G_model/TRIAL_MEASURES.csv`; plotted values `fig_bytes.values.json` |
| Fig. 2 Request waterfall | `figures/v6_net/fig_waterfall.pdf` | `figures/v6_net/make_v6_trace.py` | pair chosen from `results/PAIRS_u1b_od_vs_ac4.csv` by the fixed rule in `fig_waterfall_selection.json`; raw logs of that pair; plotted values `fig_waterfall.values.json` |
| Fig. 3 Design of DPC | `figures/v6_net/fig_dpc_design.pdf` | `figures/v6_net/make_fig_design_v6.py` | schematic; checked against `analysis/repack_rac1.py`, `analysis/repack_rac4.py`, `fork/ac4_core.js`, `fork/build_ac41.py` |
| Table I Main results | in `tmm_final/sections/04_experimental_methodology.tex` | `analysis/pairs.py`, `analysis/window_sensitivity.py` | `results/u1b_TRIALS.csv`; `results/u1b_*_vs_*.txt`; `results/WINDOW_SENSITIVITY.csv` |
| Fig. 4 PSNR over time and gain CDF | `figures/v6_net/fig_quality_time.pdf` | `figures/v6_net/make_v6_stats.py` | `results/{u1b,opt,u1,u2b,b4,iv,u0}_TRIALS.csv`, `results/PAIRS_*_od_vs_ac4.csv`, `metrics/REAL_NETWORK_TRIALS.csv`; values `fig_quality_time.values.json` |
| Fig. 5 Captured frames | `figures/v6_net/fig_visual.pdf` | `figures/v6_net/make_fig_visual_v6.py` | captures `runs/{u1b,u0}/*/cap_*.rgba` and references `runs/refs/*/ref_5000.rgba` (not in the repository); selection and zoom windows `fig_visual_selection.json` |
| Fig. 6 DPC against every baseline (locked) | `figures/v5_net/fig_baselines.pdf`, used unchanged (SHA-256 `d22df3ad…` in the paper) | `figures/v5_net/make_v5_stats.py` | `ABSOLUTE_DELTA_ALL_BASELINES.csv`; values in `figures/v5_net/v5_values.json` (`bar:*`) |
| Table II Second client | in `tmm_final/sections/05_evaluation_and_findings.tex` | `analysis/laptop/lap_recheck.py` | `laptop_handoff/work/results/lmain_TRIALS.csv`, `results/{u1b,opt,bw}_TRIALS.csv`; `results/laptop/TABLE_II_RECHECK.json` |
| Fig. 7 Operating region | `figures/v6_net/fig_operating.pdf` | `figures/v6_net/make_v6_stats.py` | `ABSOLUTE_DELTA_ALL_BASELINES.csv`; values and cell status `fig_operating.values.json` |

The v6 scripts copy the data code of the v5 scripts verbatim; `make_layout_audit.py` checks that the plotted values match the
v5 values (Figs. 4 and 7), that the selection rules give the same samples (Figs. 2 and 5) and that the data functions are
identical (Fig. 1).
