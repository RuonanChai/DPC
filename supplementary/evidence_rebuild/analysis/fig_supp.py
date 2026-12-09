"""Fig. 8 of the r12 Supplementary (single column). (a) Whole-session frame-p95 cost of DPC over Spark-OD on the bandwidth
sweep: every pair, both estimators of D-019. (b) Per-condition quality gain against frame-p95 cost on every emulated link.
Sources: data/framecost_bw_pairs.csv (fig_framecost_bw.py) and results/PAIRS_<batch>_od_vs_ac4.csv."""
import sys, csv, numpy as np
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/TMM_EVIDENCE_REBUILD_20261130/analysis')
from erlib import *
from matplotlib.lines import Line2D
P = list(csv.DictReader(open(DATA + 'framecost_bw_pairs.csv'))); S = list(csv.DictReader(open(DATA + 'framecost_bw_summary.csv')))
fig, ax = plt.subplots(1, 2, figsize=(COL, 1.72), gridspec_kw=dict(width_ratios=[1, 1.15], wspace=0.42))
a = ax[0]; xs = {'B30': 0, 'B50': 1, 'B80': 2}
for r in P:
    a.plot(xs[r['net']] + (-0.13 if r['scene'] == 'coit' else 0.13), float(r['d_dt_p95']), ls='none', marker=SC_MK[r['scene']],
           mfc='white', mec=SC_COL[r['scene']], ms=3.4, mew=0.8)
for s in S:
    x = xs[s['net']]
    a.plot([x - 0.32, x + 0.32], [float(s['primary_condition_level'])] * 2, color='black', lw=1.1)
    a.plot([x - 0.32, x + 0.32], [float(s['auxiliary_pair_level'])] * 2, color='black', lw=0.9, ls=(0, (2, 1.5)))
a.set_xticks([0, 1, 2]); a.set_xticklabels(['30', '50', '80']); a.set_xlabel('Link (Mb/s), 80 ms')
a.set_ylabel('$\\Delta$ frame p95 (ms)'); a.axhline(0, color='#888888', lw=0.5); a.set_title('(a)', loc='left'); a.set_ylim(-1.5, 26)
a.legend(handles=[Line2D([], [], color='black', lw=1.1, label='cond.'), Line2D([], [], color='black', lw=0.9, ls=(0, (2, 1.5)), label='pairs')],
         loc='upper left', fontsize=7.0, handlelength=1.3, labelspacing=0.15, borderaxespad=0.2)
b = ax[1]; NETS = [('b4', 'H5', '5'), ('iv', 'IVM', '10'), ('iv', 'IVV', '6-28'), ('b4', 'VAR', '5-30'), ('u1b', 'H20', '20'), ('bw', 'B30', '30'),
                    ('bw', 'B50', '50'), ('bw', 'B80', '80'), ('u0', 'N0', 'loop')]
srcs = []
for j, (bt, n, lab) in enumerate(NETS):
    rows, p = pairs(bt, 'od', 'ac4', [n]); srcs.append(p); q, _ = cond_medians(rows, 'd_auc_psnr'); c, _ = cond_medians(rows, 'd_dt_p95')
    hi = n in ('H5', 'IVM', 'IVV', 'VAR', 'H20')
    for k in q:
        b.plot(c[k], q[k], ls='none', marker='o' if hi else ('s' if n != 'N0' else 'X'), mfc='white' if hi else ('#777777' if n != 'N0' else 'black'),
               mec='black', ms=3.0, mew=0.6)
b.axhline(0, color='#888888', lw=0.5); b.axvline(0, color='#888888', lw=0.5)
b.set_xlabel('$\\Delta$ frame p95 (ms)'); b.set_ylabel('$\\Delta$PSNR (dB)'); b.set_title('(b)', loc='left')
b.legend(handles=[Line2D([], [], ls='none', marker='o', mfc='white', mec='black', ms=3, label='5-28 Mb/s'),
                  Line2D([], [], ls='none', marker='s', mfc='#777777', mec='black', ms=3, label='30-80'),
                  Line2D([], [], ls='none', marker='X', mfc='black', mec='black', ms=3, label='loopback')],
         loc='lower left', fontsize=7.0, handletextpad=0.1, labelspacing=0.15, borderaxespad=0.2)
save(fig, 'sup_fig8', [DATA + 'framecost_bw_pairs.csv', DATA + 'framecost_bw_summary.csv'] + srcs, __file__,
     '(a) pairs, median of condition medians (solid) and median of pairs (dashed); (b) condition medians of paired differences')
