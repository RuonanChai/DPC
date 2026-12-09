# DPC: Dependency-Consistent Progressive Commit for Web 3DGS Streaming

Code, configurations, preregistrations, processed data and figure sources for the paper
*From Bytes to Pixels: Dependency-Consistent Progressive Commit for Web 3D Gaussian Splatting Streaming*
(IEEE TMM submission, main text and Supplementary Material of 2026-12-08).

The scripts were run in a research directory on the measurement host and keep its paths; several are pinned by SHA-256 in the
preregistrations, so they are published unchanged. `repro/localize.py` creates a runnable working copy and rewrites those
paths. Apart from the redactions listed at the end, every file is byte-identical to the version that produced the paper.

## Names used in the code

| Paper | Code |
|---|---|
| DPC client | `ac4` arm, internal name AC4.1: `fork/ac4_core.js` + `fork/build_ac41.py` → `spark.dls-v5-ac41.module.js` |
| DPC, preceding build | `fork/build_ac4.py` → `spark.dls-v5-ac4.module.js` (batches `main`, `abl`, `smoke2`) |
| PD-RAD asset | internal name RAC4: `analysis/repack_rac4.py` (sub-block layer `analysis/repack_rac1.py`) |
| Spark-OD (OD) | `od` arm: the frozen Spark build on the original assets, experiment hooks disabled |
| OD-Opt | `od-opt` arm, `fork/build_odopt.py` |
| PD-OD, PD-OD+E | `rac4-od-noenh`, `rac4-od`: the DPC module with its features disabled by configuration (`harness/arms_v6.json`) |
| LA-Strict, LA-Partial | `strict`, `partial` (`rac4-strict`, `rac4-partial` on the repacked asset) |
| PRoGS-style | `progs-adapt`, `rac4-progs-adapt`; `fork/build_rank.py` |
| SGSS-C, SGSS-R | `sgss-dep`, `sgss-res` (and `rac4-` variants); `fork/build_sgss.py`, sidecars in `assets/sidecar/` |
| H20, B80 | 150 ms / 20 Mb/s and 80 ms / 80 Mb/s emulated links (`harness/nets_v5.json`) |

## Layout

| Path | Content |
|---|---|
| `vendor/spark/` | Frozen Spark 2.0 build used by every arm (SHA-256 `5e273c4e…`) and its MIT license |
| `fork/` | DPC client core and the build scripts of every renderer module |
| `harness/` | Playwright runners (`run*.mjs`), test pages, user-space network shaper and HTTP origin (`server*.mjs`), camera traces, arm, network and origin definitions, GPU-time harness |
| `queues/`, `campaigns/` | Trial queues of every batch (`queue_<batch>.jsonl`, `build_q_v4.py`) and the launch scripts that ran them on the measurement host |
| `prereg/` | Preregistrations with frozen hashes, and amendments |
| `analysis/`, `metrics/` | PD-RAD converter and losslessness checks, scoring (PSNR, SSIM, LPIPS), paired statistics, ledgers, real-network scoring |
| `audits/G_model/`, `professors/`, `gputime/` | Transfer-and-commit model, page and idle-gap analyses, GPU frame-time analysis |
| `supplementary/` | Analyses behind the Supplementary Material (`evidence_rebuild`, `r14_corrections`, `r15_merge`, `r16`, `equal_bytes`) |
| `figures/` | Figure scripts, plotted values and PDFs: `v6_net` (Figs. 1–5, 7), `v5_net` (Fig. 6), `supp` (Figs. 8–10) |
| `results/` | Per-trial tables (`<batch>_TRIALS.csv`), paired differences (`PAIRS_*.csv`, `*_vs_*.txt`), trial ledgers (`MASTER_ALL_TRIALS.csv`, `EXPERIMENT_TERMINAL_STATE.csv`), all baseline contrasts (`ABSOLUTE_DELTA_ALL_BASELINES.csv`) and `FINAL_CLAIM_EVIDENCE_MATRIX.csv` (each number in the paper with its source, statistic and sample size) |
| `portable/` | Self-contained harness used for the second-client (laptop) campaign; the easiest starting point on a new machine |
| `realnet/`, `external/work/` | Real-network origin checks; helper modules imported by the runners |
| `repro/` | Reproduction scripts (below) |

## Paper items and their code

Batches: `u1b` main results and same-asset control; `opt` optimized on-demand baseline; `u1` lookahead and PRoGS-style;
`u2b` SGSS-style; `iv` held-out trajectories and networks; `bw`, `nets`, `b4`, `u0` bandwidth sweep, emulated links and loopback;
`abl`, `abl2`, `b3` ablations and sub-block size; `rn2`–`rn5`, `rne`, `rll`, `rlc` real networks; `lmain`, `lcos` second client;
`gt` GPU time. A trial enters the analysis only if `valid == True`.

| Item | Runner, queue | Metrics and statistics | Figure / table source |
|---|---|---|---|
| Fig. 1 received vs. committed payload | `harness/run_v3.mjs`, `queue_u1b` | `audits/G_model/extract.py` | `figures/v6_net/make_v6_trace.py` (raw logs) |
| Fig. 2 request waterfall | as Fig. 1 | `analysis/pairs.py` | `make_v6_trace.py`, `fig_waterfall_selection.json` (raw logs) |
| Fig. 3 DPC design | — | — | `figures/v6_net/make_fig_design_v6.py` |
| Table I main results | `run_v3.mjs`, `queue_u1b` | `analysis/score.py`, `pairs.py`, `window_sensitivity.py` | `results/u1b_*` |
| Fig. 4 PSNR over time, gain CDF | `run_v3.mjs` (u1b, u1, b4, u0), `run_v4.mjs` (iv), `run_v5.mjs` (u2b), `run_v7.mjs` (opt) | `score.py`, `pairs.py` | `figures/v6_net/make_v6_stats.py` |
| Fig. 5 captured frames | as Fig. 4; references by `run_v4.mjs` in reference mode (`queue_ivref`, `queue_refs_*`) | `metrics/fullref_qc.py` | `figures/v6_net/make_fig_visual_v6.py` (raw frames) |
| Fig. 6 DPC vs. every baseline | runners above | `metrics/absolute_delta.py` | `figures/v5_net/make_v5_stats.py` |
| Table II cross-platform | `portable/harness/run_laptop.mjs` | `analysis/laptop/lap_recheck.py` | `results/laptop/TABLE_II_RECHECK.json` |
| Fig. 7 operating region | `harness/run_dyn.mjs` (nets), `run_v6.mjs` (bw), `run_real*.mjs` (real networks) | `absolute_delta.py`, `metrics/score_real.py`, `metrics/real_arm_summary.py` | `make_v6_stats.py` |
| Sections II-B, V-B, V-D | — | `audits/G_model/`, `analysis/same_asset_commit.py`, `analysis/heterogeneity.py`, `professors/offline_prof.py` | — |
| Table III campaigns | `queues/`, `campaigns/`, `prereg/` | `metrics/terminal_state.py`, `terminal_roles.py` | `results/EXPERIMENT_TERMINAL_STATE.csv` |
| Table IV time windows | as Table I | `window_sensitivity.py` | `results/WINDOW_SENSITIVITY.csv` |
| Fig. 8 strict lookahead | `harness/run_v2.mjs` (b1, b2), `run_v3.mjs` (u1) | `supplementary/evidence_rebuild/analysis/strict_vs_od.py`, `fig_page_contribution.py`, `professors/page_usefulness.py` | `supplementary/r16/analysis/supp_r16/fig_lookahead.py` |
| Table V real paths | `run_real_v3.mjs`, `run_real_v4.mjs`, `run_real_v5.mjs` | `supplementary/evidence_rebuild/analysis/fig_dpc_core.py`, `supplementary/r15_merge/audit/evidence_r15/scripts/` | `metrics/REAL_NETWORK_TRIALS.csv` |
| Table VI laptop vs. Thor | `portable/` | `analysis/laptop/`, `audits/I_laptop/` | `results/laptop/` |
| Table VII emulated links | `run_dyn.mjs`, `run_v6.mjs` | `pairs.py`, `supplementary/evidence_rebuild/analysis/fig_framecost_bw.py` | `results/{nets,bw,b4}_*` |
| Fig. 9 frame cost | as Table I; GPU time: `harness/run_gpu.mjs`, `page_gpu.mjs`, `queue_gt` | `supplementary/evidence_rebuild/analysis/framecost_windows.py`, `gputime/workload_matched_frames.py`, `gputime/gt_summarize.py` | `supplementary/r16/analysis/supp_r16/fig_framecost.py` |
| Table VIII ablations | `run_dyn.mjs`, `fork/build_ac4.py`, `queue_abl*`, `queue_b3` | `pairs.py`, `supplementary/r16/analysis/er_r16/enh_mb_r16.py` | `results/{abl,abl2,b3}_*` |
| Fig. 10 model vs. measurement | — | `audits/G_model/model.py`, `supplementary/r15_merge/analysis/er_r15/model_checks.py` | `supplementary/r16/analysis/supp_r16/fig_model.py` |
| Supplementary E (PD-RAD, equal bytes) | `queue_rac4eq`, `queue_eq2` | `analysis/verify_rac4_lossless.py`, `metrics/rac4_equivalence.py`, `metrics/rac4_render_audit.py`, `metrics/eq2_analysis.py`, `supplementary/equal_bytes/eqb.py` | — |

Each `figures/v6_net` script writes the PDF, a `*.values.json` with every plotted value and a `*.layout.json` checked by
`make_layout_audit.py` (`results/FIGURE_LAYOUT_AUDIT.csv`). Fig. 6 is the locked PDF used in the paper (SHA-256 `d22df3ad…`).
Supplementary tables were typeset by hand from the outputs named above.

## Setup

Requirements: Node.js 18 or later; Google Chrome (the runners use Playwright's `channel: "chrome"`; the experiments used
Chrome 156 on Jetson Thor and Chrome 157 on Windows); Python 3.10 or 3.11; `pdftoppm` and `pdftotext` (poppler-utils).
The browser-free steps run on Linux, macOS or WSL; `repro/localize.py` writes POSIX paths and does not run on native Windows.

```
git clone https://github.com/RuonanChai/DPC.git && cd DPC
npm ci                                  # playwright 1.59.1, three 0.180.0, pinned in package-lock.json
node scripts/setup_node_deps.mjs        # checks versions and frozen hashes; links external/work/spark-main/node_modules
```

The Python code needs two environments, because the figures are reproduced with matplotlib 3.6.3 and numpy 1.x while the
statistics need numpy 2.x:

```
python3.11 -m venv .venv-fig   && .venv-fig/bin/pip install -r requirements/figures.txt    # python3 on PATH: builds, figures
python3.11 -m venv .venv-stats && .venv-stats/bin/pip install -r requirements/stats.txt    # PYTHON_STATS: paired statistics
```

`requirements/scoring.txt` (PSNR, SSIM, LPIPS from captured frames) and `requirements/audit.txt` (refitting the model in
`audits/G_model/`) are only needed with raw data.

## Reproduce without a browser

```
PATH="$PWD/.venv-fig/bin:$PATH" PYTHON_STATS="$PWD/.venv-stats/bin/python" repro/run_all.sh /tmp/dpc_work
```

`repro/localize.py` copies the clone to the new working directory, rewrites the paths of the original machine and links the
clone's `node_modules`. `repro/run_all.sh` then

1. rebuilds every renderer module from the vendored Spark build into `/tmp/dpc_work/build/` and checks the SHA-256 values
   in `repro/MODULE_SHA256.txt`;
2. reruns the paired statistics on the published trial tables and requires the paper's values exactly (Table I,
   Sections V-B and V-D, Table II);
3. regenerates Figs. 3, 4, 6, 7 and Supplementary Figs. 8–10 and compares them with the published PDFs
   (`repro/compare_figure.py`). Plotted values must be exactly equal wherever a values file exists. The pages are then
   classified as `IDENTICAL` (same raster), `FONT_ONLY` (same words at the same positions and every pixel outside the words
   identical, so only glyph rendering differs, for example with another version of the Arial font) or `CONTENT` (fails).

Expected output: `repro/EXPECTED_OUTPUT.txt`.

## Reproduce the experiments

1. **Working copy and assets.** `python3 repro/localize.py /tmp/dpc_run`, then place the four scenes in
   `/tmp/dpc_run/assets/native/`. They are the public Spark streaming examples: Hobbiton, Cozy Spaceship and Poland at
   `https://storage.googleapis.com/forge-dev-public/asundqui/rad/260219/tijerin_w6_hobbiton-lod.rad`,
   `https://storage.googleapis.com/forge-dev-public/asundqui/rad/260217/cozy-spaceship_2-lod.rad`,
   `https://storage.googleapis.com/forge-dev-public/asundqui/rad/260217/poland-lod.rad`; Coit Tower is
   `coit-40m-sh1-lod.rad` of Spark's `examples/streaming-lod`. Expected sizes: cozy 131,752,776 B, hobbiton 645,971,032 B,
   coit 1,280,517,688 B, poland 2,754,086,424 B. Assets are not redistributed here.
2. **PD-RAD.** In `/tmp/dpc_run`: `python3 analysis/repack_rac4.py cozy coit hobbiton poland` (writes `assets/rac4/`) and
   `python3 analysis/verify_rac4_lossless.py`; expected SHA-256 in `realnet/rac4_sha256.txt`. SGSS and PRoGS sidecars are
   published in `assets/sidecar/` (generators `analysis/chunk_parents.py`, `chunk_parent_weights.py`, `chunk_bounds.py`,
   `rank_orders.py`).
3. **Modules.** `repro/verify_builds.sh /tmp/dpc_run` writes every renderer module to `/tmp/dpc_run/build/`.
4. **Browser runs, portable harness (Windows or Linux; used for the second client).** In the clone:
   ```
   mkdir -p portable/fork && cp /tmp/dpc_run/build/spark.dls-v5-ac41.module.js /tmp/dpc_run/build/spark.od-opt.module.js portable/fork/
   node scripts/setup_node_deps.mjs --laptop-config      # writes portable/laptop.config.json with absolute paths
   ```
   set `assets_native` and `assets_rac4` in `portable/laptop.config.json` (and `cos_base` for cloud runs), then in `portable/`:
   ```
   node harness/verify_setup.mjs                          # must print "ok": true
   node harness/run_laptop.mjs queues/queue_lrefs.jsonl refs
   node harness/run_laptop.mjs queues/queue_lcanary.jsonl lcanary && python analysis/laptop_gates.py runs/lcanary
   ```
   On Windows, run steps 1 to 3 in WSL with a working directory on the Windows file system (for example `/mnt/c/dpc_run`).
5. **Browser runs, main-host runners (Linux only: they read `/proc` and take a machine-wide lock).** In `/tmp/dpc_run`, a
   runner takes a queue and a batch name, for example `node harness/run_v6.mjs queues/queue_bw.jsonl bw`; the table above
   names the runner of every batch and `campaigns/` records the exact sequence used, including the scoring steps.
   Network emulation is a user-space shaper in front of a loopback origin (`harness/server_dyn.mjs`, profiles in
   `harness/nets_v5.json`); real-network runs need an HTTP server with byte-range support (`harness/origins_v3.json`).

All runs use a 1280×720 viewport, a fresh browser profile per trial and one trial at a time.

## Reproducibility limitations

- **Raw data.** Captured frames (about 140 GB) and raw per-request logs (about 7.6 GB) are not publicly released; they are
  retained by the authors. This repository holds the per-trial and per-condition tables derived from them
  (`results/MASTER_ALL_TRIALS.csv` lists every trial). Figs. 1, 2 and 5, the window-level frame-cost and page-contribution
  analyses and rescoring from frames therefore cannot be rerun from this repository; their scripts and plotted values are
  included.
- **Missing historical versions.** A few files recorded in the preregistrations by hash were later edited in place and the
  preregistered versions were not kept: `harness/arms_ext.json` versions `c6a1a9ad…` (batches `abl`, `abl2`, `b3`, `nets`,
  `h1`, `h2`) and `4dc78c8b…` (`b1`, `b2`, `rn2`), `harness/run_real.mjs` `137b36a5…` (the repository has `366f8fbf…`) and
  `harness/origins_v3.json` `df05da84…` (the repository has `b262c6fa…`). The build scripts of two modules (`od-nostore`,
  `b0479ee1…`, and an earlier v3 module, `8d8aafa9…`) and the scripts that produced `results/QC_INVARIANT_CHECK.json` and
  `gputime/GPU_TIME_PAIRED_RESULTS.csv` were not kept; `QC_INVARIANT_CHECK.json` was compiled by hand. The `u2b` runner
  (`harness/run_v5.mjs`) has no preregistered hash, as stated in Supplementary Section A.
- **Supplementary tables.** Supplementary Tables III–VIII were typeset by hand from the outputs named in the table above;
  no script writes them.
- **No independent browser-side reproduction yet.** The checks in `repro/` are browser-free. The browser campaigns have not
  been rerun from this repository on a separate machine; the second-client campaign (`portable/`, Table II) was run from the
  same code on a different machine. Chrome cannot be pinned through Playwright's `channel: "chrome"`; record the version used.

## Not included

- Raw frames and logs (see above), scene assets and repacked assets, and built renderer modules (rebuilt by
  `repro/verify_builds.sh`).
- Manuscript sources and review material.

## Redactions

Infrastructure identifiers (a cloud-storage bucket host, LAN host addresses, an address prefix, local Windows paths and a Wi-Fi
name) were replaced by placeholders. The SHA-256 of the unredacted original, which is the value recorded in the
preregistrations where applicable:

| File | SHA-256 of original |
|---|---|
| `harness/run_real_v4.mjs` | `5160fc00fda2eb624335c0a515fa00dcc672e5471e67de764c42ade2730f1b86` |
| `harness/run_real_v5.mjs` | `3c3785b4ab111ac26c8c7ce3399bffb064d04eea48e3107f9d8354b07bf5227b` |
| `harness/origins.json` | `5c8fc1bb8b2e07efaf95afe927befb43602d28ab4d03dd581a956806bf8d777b` |
| `harness/origins_v2.json` | `bc2532e7e8299114f56c7e71f5794f733198f7c82199d41749be32f6b799046d` |
| `harness/origins_v3.json` | `b262c6faf15913fee5b6deecdcf37be61bb32b660e1c133d0e3f1c6ab0bf6c03` |
| `campaigns/run_cpu11.sh` | `702016377bc32e6016821419c1867d529dcf80bef50c4e9a7aa7b774e4ef3063` |
| `realnet/eth_preflight.sh` | `fc5b0ea1af748fbcd47ff7ec2693773bc00419254846cae1da5e34d2533ffd89` |
| `realnet/verify_native_origin.py` | `71cd38ac8e9c3dee4dc019e7d6856fa99390066429f11962ea97121aaaaa06ae` |
| `realnet/verify_rac4_origin.py` | `62ef4a798d9bc60a22f04bf5f0f0c3a761e85734479cbf49a5f508091ae5711c` |
| `metrics/absolute_delta.py` | `886c85ac436ed0dd5509539eede5859164e0f5fb8193c656ea1004b402a5575e` |
| `metrics/REAL_NETWORK_TRIALS.csv` | `6931f86f0703d30b5a6580dafee33defacdcbb54af0ec0faa7229109e7ff6aa8` |
| `results/MASTER_ALL_TRIALS.csv` | `d2a5f3957786f44ddd84707475cc0143cb743d3ba91b76035daf07dd85ccc313` |
| `results/ABSOLUTE_DELTA_ALL_BASELINES.csv` | `8e142d01e73bb326666fa16460001b9560157af72d98404cc50b2ad61f98b874` |
| `prereg/PREREG_LAPTOP.json`, `portable/prereg/PREREG_LAPTOP.json` | `f377ad331f3f115a0b7284d069d106beade0e34b9954f711ed1b0d98db62b82b` |
| `results/laptop/LAPTOP_INGEST_AUDIT.json` | `2cf3d2634acf3805c3741fafdc0b22b179a8e0c21f726989e92e05a23922b8cd` |
| `portable/laptop.config.example.json` | `99bfba1c8ef76b5016f0a79eb7b564466b2eabea4d017e124d552226ea14f203` |
| `audits/I_laptop/laptop_diagnosis.py` | Wi-Fi network name replaced |

## Third-party code

`vendor/spark/dist/spark.module.js` is the Spark 2.0 build used in all experiments, under the MIT License in
`vendor/spark/LICENSE` (Copyright World Labs Technologies, Inc.); it embeds three.js r180 (MIT) and Spark's WebAssembly
modules. It is not the npm `@sparkjsdev/spark@2.0.0` file: it was built from a local Spark 2.0 checkout and carries passive
instrumentation and experiment hooks (lookahead, Range coalescing, a prefetch cache) that are disabled unless a page sets
them; the `od` arm sets none of them. The DPC and baseline modules are produced by patching this file, and each build script
checks its SHA-256 first; modules built from it keep the Spark license. Playwright (Apache-2.0), three.js (MIT) and the Python
packages are installed from their registries, not redistributed.

## License

The code written by the DPC authors is under the MIT License (`LICENSE`). Third-party code keeps its own license and
copyright notice: `vendor/spark/` is under the MIT License of World Labs Technologies, Inc. (`vendor/spark/LICENSE`) and
embeds three.js (MIT, Three.js Authors); modules built from it carry these notices.
