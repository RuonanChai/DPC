# DPC: Dependency-Consistent Progressive Commit for Web 3D Gaussian Splatting Streaming

Ruonan Chai, Xiangjie Huang, Peide Li, Ruilong Wu, Zili Meng, Wei Tsang Ooi, Dirk Kutscher

Code for the paper *From Bytes to Pixels: Dependency-Consistent Progressive Commit for Web 3D Gaussian Splatting
Streaming*: the DPC client, the PD-RAD asset converter, the baselines, the browser measurement harness and the evaluation
and plotting code.

## Overview

In Web 3DGS streaming, commit granularity, the amount of decoded data submitted to the GPU at a time, trades
transfer-induced waiting against client processing overhead. In Spark 2.0, which couples transfer, decoding and commit, a
large share of the payload received early belongs to chunks that are still incomplete and cannot be decoded, which delays
its use and, through the level-of-detail hierarchy, the requests that follow. DPC separates transfer granularity from commit
granularity. Prefix-Decodable RAD (PD-RAD) preserves the original LoD hierarchy and allows sub-blocks of a chunk to be
decoded independently; DPC commits sub-blocks as they arrive and retains drawable parents until their children become
resident. DPC is a patch of the Spark 2.0 renderer and is evaluated in Chrome against on-demand, lookahead, PRoGS-style and
SGSS-style baselines on emulated and real networks and on two clients.

| Paper | Code |
|---|---|
| DPC | `ac4` arm (AC4.1): `src/dpc/ac4_core.js`, module built by `src/dpc/build_ac41.py` |
| DPC, preceding build (ablation batches) | `src/dpc/build_ac4.py` |
| PD-RAD | `src/pdrad/repack_rac4.py` (internal name RAC4), `src/pdrad/radlib.py` |
| Spark-OD (OD) | `od` arm: the Spark build in `third_party/spark/` with experiment hooks disabled |
| OD-Opt | `od-opt`: `src/baselines/build_odopt.py` |
| PD-OD, PD-OD+E | `rac4-od-noenh`, `rac4-od`: the DPC module with its features disabled (`experiments/configs/arms_v6.json`) |
| LA-Strict, LA-Partial | `strict`, `partial` arms |
| PRoGS-style | `progs-adapt`: `src/baselines/build_rank.py`, `rank_orders.py` |
| SGSS-C, SGSS-R | `sgss-dep`, `sgss-res`: `src/baselines/build_sgss.py`, `chunk_parents.py`, `chunk_parent_weights.py`, `chunk_bounds.py` |
| H20, B80 | 150 ms / 20 Mb/s and 80 ms / 80 Mb/s emulated links (`experiments/configs/nets_v5.json`) |

## Repository structure

```
src/
  dpc/              DPC client core and module builds
  pdrad/            PD-RAD converter and losslessness checks
  baselines/        OD-Opt, PRoGS-style and SGSS-style builds and their sidecar generators
experiments/
  harness/          Playwright runners, test pages, network shaper and HTTP origin, camera traces
  configs/          arm, network and origin definitions
  queues/           trial queue of every batch
  preregistration/  preregistrations (frozen SHA-256) and amendments
  cross_platform/   self-contained harness of the second-client campaign
  real_network/     origin and asset checks for real-network runs
evaluation/
  metrics/          PSNR, SSIM and LPIPS scoring, real-network scoring, PD-RAD equivalence
  statistics/       paired differences, condition bootstrap, time windows, equal-received-bytes analysis, trial ledgers
  analysis/         lookahead, frame-cost, pipeline-idle and real-path analyses
  model/            transfer-and-commit model
  figures/          plotting code of the paper figures
  cross_platform/   second-client ingestion and cross-platform comparison
  gpu_time/, qc/    GPU frame time, canary gates
data/               per-trial tables, paired differences and analysis outputs; SGSS and PRoGS sidecars
scripts/            dependency check, working-directory setup, reproduction entry point
tests/              module-build and statistics checks with expected output
third_party/spark/  Spark 2.0 build used by every arm, with its license
```

## Installation

Requirements: Node.js 18 or later, Google Chrome, Python 3.10 or later. The working directory below uses POSIX paths
(Linux, macOS or WSL).

```
git clone https://github.com/RuonanChai/DPC.git && cd DPC
npm ci                                # Playwright 1.59.1 and three.js 0.180.0 (package-lock.json)
node scripts/setup_node_deps.mjs      # checks versions and the frozen hashes of three.js and Spark
```

Python requirements are split by task, because the statistics need numpy 2.x and the plotting code was run with
matplotlib 3.6.3 and numpy 1.x: `requirements/stats.txt` (statistics), `figures.txt` (plotting), `scoring.txt` (PSNR,
SSIM, LPIPS from captured frames) and `audit.txt` (model and analyses). For example:

```
python3 -m venv .venv-stats && .venv-stats/bin/pip install -r requirements/stats.txt
```

The scripts keep the paths of the research directory in which the experiments ran; most of them are pinned by SHA-256 in
the preregistrations and are published unchanged. `scripts/make_workdir.py` creates a working directory with that layout
(`scripts/layout.tsv` maps every file), rewrites the paths and links `node_modules`. The commands below run inside it.

```
python3 scripts/make_workdir.py /tmp/dpc
```

## Data Preparation

The four scenes are the public Spark streaming examples and are not redistributed. Place them in `/tmp/dpc/assets/native/`:

| Scene | Source | Size (bytes) |
|---|---|---|
| Hobbiton | `https://storage.googleapis.com/forge-dev-public/asundqui/rad/260219/tijerin_w6_hobbiton-lod.rad` | 645,971,032 |
| Cozy Spaceship | `https://storage.googleapis.com/forge-dev-public/asundqui/rad/260217/cozy-spaceship_2-lod.rad` | 131,752,776 |
| Poland | `https://storage.googleapis.com/forge-dev-public/asundqui/rad/260217/poland-lod.rad` | 2,754,086,424 |
| Coit Tower | `coit-40m-sh1-lod.rad` in Spark's `examples/streaming-lod` | 1,280,517,688 |

Convert to PD-RAD, check that the conversion is lossless, and build the renderer modules:

```
cd /tmp/dpc
python3 analysis/repack_rac4.py cozy coit hobbiton poland      # writes assets/rac4/ (expected hashes: realnet/rac4_sha256.txt)
python3 analysis/verify_rac4_lossless.py
repro/verify_builds.sh /tmp/dpc                                 # writes build/ and checks repro/MODULE_SHA256.txt
```

## Usage

Every trial runs in a fresh Chrome profile at 1280×720, one trial at a time. A runner takes a queue and a batch name and
writes `runs/<batch>/`:

```
cd /tmp/dpc
node harness/run_v3.mjs queue_u1b.jsonl u1b                    # main results and same-asset control
node harness/run_v6.mjs queue_bw.jsonl bw                      # bandwidth sweep
```

These runners are Linux-only (they read `/proc` and take a machine-wide lock). Network emulation is a user-space shaper in
front of a loopback origin (`harness/server_dyn.mjs`, profiles in `harness/nets_v5.json`); real-network runs
(`harness/run_real_v*.mjs`) need an HTTP origin with byte-range support (`harness/origins_v3.json`).

The second-client harness in `experiments/cross_platform/` runs on Windows or Linux directly from the clone:

```
mkdir -p experiments/cross_platform/fork
cp /tmp/dpc/build/spark.dls-v5-ac41.module.js /tmp/dpc/build/spark.od-opt.module.js experiments/cross_platform/fork/
node scripts/setup_node_deps.mjs --laptop-config      # then set assets_native and assets_rac4 in laptop.config.json
cd experiments/cross_platform
node harness/verify_setup.mjs
node harness/run_laptop.mjs queues/queue_lrefs.jsonl refs
node harness/run_laptop.mjs queues/queue_lmain.jsonl lmain && python analysis/laptop_gates.py runs/lmain
```

## Evaluation

Each captured frame is compared with a reference rendered from the full asset; arms are then paired within each condition
(median of condition medians, two-stage condition bootstrap):

```
cd /tmp/dpc
python3 analysis/score.py u1b                  # PSNR, SSIM, LPIPS per trial -> results/u1b_TRIALS.csv
python3 analysis/pairs.py u1b od ac4           # paired differences of DPC over OD and 95% interval
python3 analysis/window_sensitivity.py         # alternative time windows
cd figures/v6_net && python3 make_v6_stats.py  # plotting (requirements/figures.txt)
```

| Paper item | Batches (runner) | Evaluation and plotting code |
|---|---|---|
| Table I, Fig. 4 | `u1b`, `u1`, `b4`, `u0` (`run_v3`), `opt` (`run_v7`), `iv` (`run_v4`), `u2b` (`run_v5`) | `score.py`, `pairs.py`, `window_sensitivity.py`, `opt_*.py`, `make_v6_stats.py` |
| Figs. 1, 2 | `u1b` | `model/extract.py`, `pairs.py`, `make_v6_trace.py` |
| Fig. 3 | — | `make_fig_design_v6.py` |
| Fig. 5 | `u1b`, `u0`; references by `run_v4` | `fullref_qc.py`, `make_fig_visual_v6.py` |
| Fig. 6 | all baseline batches | `absolute_delta.py`, `make_v5_stats.py` |
| Fig. 7, Supplementary Tables V, VII | `nets` (`run_dyn`), `bw` (`run_v6`), `rn2`–`rn5`, `rne`, `rll`, `rlc` (`run_real*`) | `score_real.py`, `real_arm_summary.py`, `fig_dpc_core.py`, `t1_progs_realnet.py`, `fig_framecost_bw.py`, `make_v6_stats.py` |
| Table II, Supplementary Table VI | `lmain`, `lcos` (cross-platform harness) | `evaluation/cross_platform/lap_recheck.py` |
| Sections II-B, V-B, V-D | — | `evaluation/model/`, `same_asset_commit.py`, `heterogeneity.py`, `offline_prof.py` |
| Supplementary Fig. 8 | `b1`, `b2` (`run_v2`), `u1` | `strict_vs_od.py`, `fig_page_contribution.py`, `page_usefulness.py`, `fig_lookahead.py` |
| Supplementary Fig. 9 | `u1b`, `bw`; GPU time `gt` (`run_gpu`) | `framecost_windows.py`, `t2g_framecost.py`, `evaluation/gpu_time/`, `fig_framecost.py` |
| Supplementary Fig. 10 | — | `evaluation/model/model.py`, `model_checks.py`, `fig_model.py` |
| Supplementary Table VIII | `abl`, `abl2`, `b3` (`run_dyn`, preceding DPC build) | `pairs.py`, `enh_mb_r16.py` |
| Supplementary Section E | `rac4eq`, `eq2` | `verify_rac4_lossless.py`, `rac4_equivalence.py`, `rac4_render_audit.py`, `eq2_analysis.py`, `eqb.py` |

Queues are in `experiments/queues/`, preregistrations in `experiments/preregistration/`, and the per-trial and
per-condition tables in `data/results/` (`MASTER_ALL_TRIALS.csv` lists every trial; a trial enters the analysis only if
`valid == True`).

## Reproducibility

Without a browser, `scripts/reproduce.sh` rebuilds every renderer module and checks its SHA-256, and recomputes the main
statistics of the paper from the published trial tables (Table I, Sections V-B and V-D, Table II):

```
PYTHON_STATS="$PWD/.venv-stats/bin/python" scripts/reproduce.sh /tmp/dpc_check
```

Expected output: `tests/expected/EXPECTED_OUTPUT.txt`.

Limitations:

- Captured frames and raw per-request logs are not publicly released; they are retained by the authors. Scoring and the
  analyses that start from frames or logs (Figs. 1, 2 and 5, window-level frame cost, page contribution) cannot be rerun
  from this repository; their outputs are in `data/`.
- A few file versions recorded in the preregistrations were edited later and the recorded versions were not kept:
  `arms_ext.json` `c6a1a9ad…` and `4dc78c8b…`, `run_real.mjs` `137b36a5…` and `origins_v3.json` `df05da84…`. The build
  scripts of two auxiliary modules and the scripts that produced `QC_INVARIANT_CHECK.json` and
  `GPU_TIME_PAIRED_RESULTS.csv` were not kept.
- Supplementary Tables III–VIII were typeset by hand from the outputs listed above.
- The browser campaigns have not been reproduced independently from this repository. The experiments used Chrome 156 on
  Jetson Thor and Chrome 157 on Windows; Chrome is not pinned by Playwright's `channel: "chrome"`.
- Infrastructure identifiers (a storage bucket, LAN addresses, local paths) were replaced by placeholders in a few files
  (`run_real_v4.mjs`, `run_real_v5.mjs`, `origins*.json`, `experiments/real_network/*`, `absolute_delta.py`,
  `REAL_NETWORK_TRIALS.csv`, `MASTER_ALL_TRIALS.csv`, `ABSOLUTE_DELTA_ALL_BASELINES.csv`, `PREREG_LAPTOP.json`,
  `LAPTOP_INGEST_AUDIT.json`, `laptop.config.example.json`, `laptop_diagnosis.py`), so their hashes differ from those in
  the preregistrations.

## Citation

The paper has not been published yet. Please cite:

```bibtex
@misc{chai2026dpc,
  title  = {From Bytes to Pixels: Dependency-Consistent Progressive Commit for Web 3D Gaussian Splatting Streaming},
  author = {Chai, Ruonan and Huang, Xiangjie and Li, Peide and Wu, Ruilong and Meng, Zili and Ooi, Wei Tsang and Kutscher, Dirk},
  year   = {2026},
  note   = {Manuscript}
}
```

## License

The code written by the authors is released under the MIT License (`LICENSE`). `third_party/spark/` is the Spark 2.0 build
(MIT License, Copyright © 2025 World Labs Technologies, Inc.; it embeds three.js, MIT License, Three.js Authors), and the
renderer modules built from it carry these notices. It is not the npm `@sparkjsdev/spark@2.0.0` file: it was built from a
Spark 2.0 checkout and carries passive instrumentation and experiment hooks that are disabled unless a page sets them; the
`od` arm sets none of them.
