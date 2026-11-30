# DPC: Dependency-Consistent Progressive Commit for Web 3DGS Streaming

Code, configurations, preregistrations, processed data, analysis scripts and figure sources for the paper
*From Bytes to Pixels: Dependency-Consistent Progressive Commit for Web 3D Gaussian Splatting Streaming*.

The repository is a curated subset of the research directory in which the experiments ran. Files keep their original
relative paths, so every path named in the scripts, the preregistrations and `FINAL_CLAIM_EVIDENCE_MATRIX.csv` resolves here.
Apart from the redactions listed in `REDACTIONS.md`, the files are byte-identical to the versions that produced the paper.

## Names used in the code

| Paper | Code |
|---|---|
| DPC client | `ac4` arm, internal name AC4.1; `fork/ac4_core.js` and `fork/build_ac41.py` build `spark.dls-v5-ac41.module.js` |
| PD-RAD asset | internal name RAC4; `analysis/repack_rac4.py` (sub-block layer `analysis/repack_rac1.py`) |
| Spark-OD (OD) | `od` arm: the frozen Spark build on the original assets, experiment hooks disabled |
| OD-Opt | `od-opt` arm; `fork/build_odopt.py` |
| PD-OD, PD-OD+E | `rac4-od-noenh`, `rac4-od`: the DPC module with its features disabled by configuration (`harness/arms_v6.json`) |
| LA-Strict, LA-Partial | `strict`, `partial` (and `rac4-strict`, `rac4-partial` on the repacked asset) |
| PRoGS-style | `progs-adapt`, `rac4-progs-adapt`; `fork/build_rank.py` |
| SGSS-C, SGSS-R | `sgss-dep`, `sgss-res` (and `rac4-` variants); `fork/build_sgss.py` |
| H20, B80 | 150 ms / 20 Mb/s and 80 ms / 80 Mb/s emulated links (`harness/nets_v5.json`) |

## Layout

| Path | Content |
|---|---|
| `vendor/spark/` | Frozen Spark 2.0 build used by every arm (SHA-256 `5e273c4e…`) and its MIT license |
| `fork/` | DPC client core and the build scripts of every renderer module |
| `analysis/radlib.py`, `analysis/repack_*.py`, `analysis/verify_*.py` | PD-RAD converter, 16,384-splat re-chunking, losslessness checks |
| `harness/`, `external/work/` | Measurement harness: Playwright runner, page, user-space network shaper and HTTP origin, camera traces, network and arm definitions, real-network runner |
| `portable/` | Self-contained harness used for the second-client (laptop) campaign; the easiest starting point on a new machine |
| `prereg/` | Preregistrations with frozen hashes, and amendments |
| `analysis/`, `metrics/`, `audits/G_model/`, `analysis/laptop/` | Scoring (PSNR, SSIM, LPIPS), paired statistics, transfer and commit model, second-client analysis |
| `results/` | Per-trial tables (`<batch>_TRIALS.csv`), paired differences (`PAIRS_*.csv`) and their summaries (`*_vs_*.txt`) |
| `MASTER_ALL_TRIALS.csv`, `EXPERIMENT_TERMINAL_STATE.csv`, `ABSOLUTE_DELTA_ALL_BASELINES.csv` | Ledgers of every trial and of every baseline contrast |
| `FINAL_CLAIM_EVIDENCE_MATRIX.csv` | Each number in the paper with its source file, statistic and sample size |
| `figures/v6_net/` | Scripts, plotted values and PDFs of Figs. 1–5 and 7 of the paper, and the layout audit (`FIGURE_LAYOUT_AUDIT.csv`) |
| `figures/v5_net/` | Script of the locked Fig. 6 (`make_v5_stats.py`, `fig_baselines.pdf`) and the earlier versions of the other figures |
| `FIGURE_DATA_MAP.md` | Each figure and table of the paper with its script and data files |
| `analysis/same_asset_commit.py`, `analysis/heterogeneity.py` | Section V-B commit organization of DPC and PD-OD from the raw logs, and Section V-D condition-level heterogeneity (outputs in `results/SAME_ASSET_COMMIT.csv`, `results/HETEROGENEITY*.{csv,txt}`); the first needs the raw logs, the second runs on the published tables |
| `repro/` | Reproduction scripts (below) |

Main batches: `u1b` main results and same-asset control (Table I); `opt` optimized on-demand baseline; `u1` lookahead and
PRoGS-style baselines; `u2b` SGSS-style baselines; `iv` held-out trajectories and networks; `bw`, `nets`, `u0` bandwidth
sweep and loopback; `abl`, `abl2`, `b3` ablations and sub-block size; `rn3`, `rn4`, `rn5`, `rne`, `rll`, `rlc` real networks
(`metrics/REAL_NETWORK_TRIALS.csv`); `lmain`, `lcos` second client (`laptop_handoff/work/results/`, `results/laptop/`).
A trial enters the analysis only if `valid == True`.

## Reproduce without a browser

Requirements: Python 3.10 or later with `numpy` 2.x and `matplotlib` 3.6 or later, and `pdftoppm` (poppler) for the figure comparison. If `numpy` 2.x and `matplotlib` live in different interpreters, point `PYTHON_STATS` at the one with `numpy` 2.x.

```
repro/run_all.sh /tmp/dpc_work
```

`repro/localize.py` copies the repository to the given directory and rewrites the absolute paths of the original machine.
The script then

1. rebuilds every renderer module from the vendored Spark build and checks the SHA-256 values in `repro/MODULE_SHA256.txt`;
2. reruns `analysis/pairs.py` on the published trial tables and compares the time-averaged PSNR gains and their 95%
   condition-bootstrap intervals with the paper (Table I, Section V-B), reruns `analysis/window_sensitivity.py`, which
   produced the reported held-out intervals and the [3,10] s window (Section V-D, Table I), and reruns
   `analysis/laptop/lap_recheck.py` for Table II;
3. regenerates Figs. 3, 4, 6 and 7 and compares them, rasterized, with the PDFs in `figures/v6_net/` and `figures/v5_net/`.

Figs. 1, 2 and 5 need the raw per-request logs and captured frames, which are not in this repository; their scripts
(`figures/v6_net/make_v6_trace.py`, `make_fig_visual_v6.py`), plotted values and selection rules are included.

## Reproduce the experiments

1. **Assets.** The four scenes are the public Spark streaming examples. Hobbiton, Cozy Spaceship and Poland:
   `https://storage.googleapis.com/forge-dev-public/asundqui/rad/260219/tijerin_w6_hobbiton-lod.rad`,
   `https://storage.googleapis.com/forge-dev-public/asundqui/rad/260217/cozy-spaceship_2-lod.rad`,
   `https://storage.googleapis.com/forge-dev-public/asundqui/rad/260217/poland-lod.rad`;
   Coit Tower is `coit-40m-sh1-lod.rad` of Spark's `examples/streaming-lod`. Expected sizes: cozy 131,752,776 B,
   hobbiton 645,971,032 B, coit 1,280,517,688 B, poland 2,754,086,424 B. Assets are not redistributed here.
2. **PD-RAD.** Create a working copy with `python3 repro/localize.py <workdir> --assets <dir with the .rad files>`, then
   `python3 analysis/repack_rac4.py cozy coit hobbiton poland` and `python3 analysis/verify_rac4_lossless.py`.
   The expected SHA-256 of the repacked files are in `realnet/rac4_sha256.txt`.
3. **Browser runs.** The experiments used Chrome 156 (Jetson Thor, ANGLE on Vulkan) and Chrome 157 (Windows laptop,
   ANGLE on Direct3D 11), Playwright 1.59.1 and three.js 0.180.0, a 1280×720 viewport and a fresh profile per trial.
   The portable harness in `portable/` (`harness/verify_setup.mjs`, `harness/run_laptop.mjs`, queue files in `queues/`,
   gates and scoring in `analysis/`) runs a preregistered queue end to end. Copy `portable/laptop.config.example.json` to `portable/laptop.config.json` and set the paths (`frozen_module` is `vendor/spark/dist/spark.module.js`), and copy the modules built by `repro/verify_builds.sh` (in `<workdir>/build/`) to `portable/fork/`.
   References are rendered first (`queue_lrefs.jsonl`), then the trials, then scoring.
   The main-client harness is `harness/run_v6.mjs` and `harness/run_v7.mjs`; it expects Playwright and three.js under
   `external/work/spark-main/node_modules`.

Network emulation is a user-space shaper in front of a loopback HTTP origin (`harness/server_dyn.mjs`, profiles in
`harness/nets_v5.json`). Real-network runs need an HTTP server with byte-range support and the assets; the origins used
are in `harness/origins_v3.json` with their hosts redacted.

## Not included

- Captured frames (about 140 GB) and raw per-request logs (about 7.6 GB). `MASTER_ALL_TRIALS.csv` and
  `EXPERIMENT_TERMINAL_STATE.csv` list every trial.
- Scene assets and repacked assets (see above).
- Manuscript sources and review material.

## Third-party code

`vendor/spark/dist/spark.module.js` is the Spark 2.0 build used in all experiments, distributed under the MIT License
in `vendor/spark/LICENSE` (Copyright World Labs Technologies, Inc.). It is not the npm `@sparkjsdev/spark@2.0.0` file:
it was built from a local Spark 2.0 checkout and carries passive instrumentation and experiment hooks (lookahead,
Range coalescing, a prefetch cache) that are disabled unless a page sets them; the `od` arm sets none of them.
The DPC and baseline modules are produced by patching this file, and each build script checks its SHA-256 first.

## License

`vendor/spark/` is under the MIT License. A license for the remaining files has not yet been attached by the authors.
