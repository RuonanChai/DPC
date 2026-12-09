#!/usr/bin/env python3
"""R16 Supplementary Fig. 9: frame-interval p95 cost of DPC over Spark-OD (ms).
Input (values copied, not recomputed): TMM_EVIDENCE_REBUILD_20261130/data/framecost_windows.csv (analysis/framecost_windows.py,
gputime/workload_matched_frames.py). Estimators: primary = median of condition medians (filled); auxiliary = median over pairs (hollow,
smaller). (a) Time windows after t0, all frames (primary) with the capture-excluded primary value as a cross. (b) Workload-matched
comparison over the whole session: frames without captures binned by active splats (0.25 M bins, >= 30 frames per trial-bin), arms paired
per bin; trial-bins are not independent trials. Points are categorical network configurations (RTT differs), not a bandwidth trend.
Usage: python3 fig_framecost.py OUTDIR"""
import sys, csv, json
sys.path.insert(0, sys.path[0]); from style import *
from matplotlib.lines import Line2D
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/TMM_EVIDENCE_REBUILD_20261130/data/framecost_windows.csv'
R = {(r['net'], r['window'], r['frames']): r for r in csv.DictReader(open(E))}
NETS = [('H20', '150 ms\n20 Mb/s'), ('B30', '80 ms\n30 Mb/s'), ('B50', '80 ms\n50 Mb/s'), ('B80', '80 ms\n80 Mb/s')]
f = lambda r, k: float(r[k])
fig, (a, b) = plt.subplots(1, 2, figsize=(COL, 1.95), gridspec_kw=dict(width_ratios=[1.55, 1], wspace=0.32), sharey=True)
WIN = [('whole', 'Whole session', 'o', DPC), ('first10s', 'First 10 s', 's', STRICT)]
for i, (net, lab) in enumerate(NETS):
    for j, (w, wl, mk, col) in enumerate(WIN):
        x = i + (j - 0.5) * 0.36
        p = R[(net, w, 'all_frames')]; q = R[(net, w, 'no_capture_frames')]
        a.plot([x], [f(p, 'primary_median_of_condition_medians')], marker=mk, color=col, ls='none', ms=4.0, zorder=3)
        a.plot([x + 0.11], [f(p, 'auxiliary_median_of_pairs')], marker=mk, color=col, mfc='white', ls='none', ms=2.8, mew=0.7, zorder=2)
        a.plot([x - 0.11], [f(q, 'primary_median_of_condition_medians')], marker='x', color=col, ls='none', ms=3.2, mew=0.8, zorder=2)
    m = R[(net, 'workload_matched_bins', 'no_capture_frames')]
    b.plot([i], [f(m, 'primary_median_of_condition_medians')], marker='^', color=GREY, ls='none', ms=4.0)
    b.plot([i + 0.18], [f(m, 'auxiliary_median_of_pairs')], marker='^', color=GREY, mfc='white', ls='none', ms=2.8, mew=0.7)
    b.text(i, -1.6, f"{m['n_pairs']}", ha='center', va='top', fontsize=5.8, color=GREY)
    a.text(i, -1.6, f"n={R[(net, 'whole', 'all_frames')]['n_pairs']}", ha='center', va='top', fontsize=5.8, color=GREY)
for ax, lab in ((a, [l for _, l in NETS]), (b, ['150\n20', '80\n30', '80\n50', '80\n80'])):
    ax.axhline(0, color=GREY, lw=0.6, ls=(0, (3, 2))); ax.set_xticks(range(4)); ax.set_xticklabels(lab, fontsize=6.2); ax.tick_params(axis='x', length=0); ax.set_xlim(-0.6, 3.6)
a.set_ylim(-3.0, 13.5); a.set_ylabel('Frame-interval p95,\nDPC minus Spark-OD (ms)')
a.set_title('(a) Time windows', loc='left'); b.set_title('(b) Matched, trial-bins', loc='left')
h = [Line2D([], [], marker='o', color=DPC, ls='none', ms=4, label='whole session'), Line2D([], [], marker='s', color=STRICT, ls='none', ms=4, label='first 10 s'),
     Line2D([], [], marker='o', color='k', ls='none', ms=4, label='cond. medians'), Line2D([], [], marker='o', color='k', mfc='white', ls='none', ms=2.8, mew=0.7, label='over pairs'),
     Line2D([], [], marker='x', color='k', ls='none', ms=3.2, label='no capture frames')]
a.legend(handles=h, loc='upper left', ncol=1, fontsize=5.4, handletextpad=0.15, borderaxespad=0.1, labelspacing=0.2)
out = sys.argv[1] + '/supp_fig_framecost.pdf'; fig.savefig(out); print(out, sha(out))
json.dump({'/'.join(k): v for k, v in R.items()}, open(sys.argv[1] + '/supp_fig_framecost.values.json', 'w'), indent=1)
