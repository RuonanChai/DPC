"""Frame-interval p95 cost of DPC over Spark-OD on the controlled bandwidth sweep (batch bw, Thor, 80 ms RTT,
30/50/80 Mb/s, Coit and Cozy with the stop-and-go trajectory, 3 interleaved pairs each).

Panel (a): every real pair difference, the two condition medians and both estimators fixed by D-019:
primary = median of condition medians, auxiliary = median over the six pairs. Whole-session p95 (score.py dt_p95).
Panel (b)-(c): association check for the Coit/Cozy heterogeneity with per-trial logs of the same batch: DPC commits
(ac_commits), splats drawn at 10 s and frames rendered. Association only; the batch varies scene, not one factor.
Outputs: figures/er_framecost_bw.pdf, data/framecost_bw_pairs.csv, data/framecost_bw_summary.csv.
"""
import sys, csv, collections, numpy as np
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/TMM_EVIDENCE_REBUILD_20261130/analysis')
from erlib import *

P, PATH = pairs('bw', 'od', 'ac4')
T = list(csv.DictReader(open(E + 'results/bw_TRIALS.csv')))
TR = {(r['arm'], r['scene'], r['trace'], r['net'], r['rep']): r for r in T if r['valid'] == 'True'}
rows, summ = [], []
for net in ('B30', 'B50', 'B80'):
    S = [r for r in P if r['net'] == net]
    cm, C = cond_medians(S, 'd_dt_p95')
    allp = [fnum(r['d_dt_p95']) for r in S]
    summ.append(dict(net=net, n_pairs=len(allp), n_conditions=len(cm),
                     primary_condition_level=round(float(np.median(list(cm.values()))), 4),
                     auxiliary_pair_level=round(float(np.median(allp)), 4),
                     **{f'cond_{k[0]}': round(v, 4) for k, v in cm.items()}))
    for r in S:
        rep = r['pair'].split('-r')[-1]
        a = TR.get(('ac4', r['scene'], r['trace'], net, rep)); o = TR.get(('od', r['scene'], r['trace'], net, rep))
        rows.append(dict(net=net, scene=r['scene'], trace=r['trace'], pair=r['pair'], d_dt_p95=fnum(r['d_dt_p95']),
                         od_dt_p95=fnum(r['b_dt_p95']), dpc_dt_p95=fnum(r['t_dt_p95']),
                         dpc_commits=fnum(a['ac_commits']) if a else np.nan,
                         dpc_drawn_10s=fnum(a['drawn_10000']) if a else np.nan, od_drawn_10s=fnum(o['drawn_10000']) if o else np.nan,
                         dpc_frames=fnum(a['frames']) if a else np.nan, od_frames=fnum(o['frames']) if o else np.nan,
                         dpc_decode_ms=fnum(a['ac_decode_ms']) if a else np.nan, dpc_mb_10s=fnum(a['mb_10s']) if a else np.nan))
with open(DATA + 'framecost_bw_pairs.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
keys = sorted({k for s in summ for k in s}, key=lambda k: list(summ[0]).index(k) if k in summ[0] else 99)
with open(DATA + 'framecost_bw_summary.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(summ)

fig, ax = plt.subplots(1, 3, figsize=(FULL, 2.05), gridspec_kw=dict(width_ratios=[1.25, 1, 1], wspace=0.38))
a = ax[0]; xs = {'B30': 0, 'B50': 1, 'B80': 2}
for r in rows:
    x = xs[r['net']] + (-0.12 if r['scene'] == 'coit' else 0.12)
    a.plot(x, r['d_dt_p95'], ls='none', marker=SC_MK[r['scene']], mfc='white', mec=SC_COL[r['scene']], ms=4.2, mew=0.9)
for s in summ:
    x = xs[s['net']]
    for sc, dx in (('coit', -0.12), ('cozy', 0.12)):
        a.plot([x + dx - 0.09, x + dx + 0.09], [s[f'cond_{sc}']] * 2, color=SC_COL[sc], lw=1.6)
    a.plot([x - 0.3, x + 0.3], [s['primary_condition_level']] * 2, color='black', lw=1.2)
    a.plot([x - 0.3, x + 0.3], [s['auxiliary_pair_level']] * 2, color='black', lw=1.0, ls=(0, (2, 1.5)))
a.set_xticks([0, 1, 2]); a.set_xticklabels(['30', '50', '80']); a.set_xlabel('Emulated link (Mb/s), 80 ms RTT')
a.set_ylabel('Frame p95, DPC $-$ OD (ms)'); a.axhline(0, color='#888888', lw=0.6)
from matplotlib.lines import Line2D
H = [Line2D([], [], ls='none', marker='o', mfc='white', mec=SC_COL['coit'], label='Coit pair'),
     Line2D([], [], ls='none', marker='s', mfc='white', mec=SC_COL['cozy'], label='Cozy pair'),
     Line2D([], [], color='black', lw=1.2, label='Median of conditions'),
     Line2D([], [], color='black', lw=1.0, ls=(0, (2, 1.5)), label='Median of 6 pairs')]
a.legend(handles=H, loc='upper center', bbox_to_anchor=(0.5, -0.27), ncol=2, fontsize=7.0, handlelength=1.6); a.set_title('(a) Whole-session p95 cost', loc='left')
for k, (key, lab) in enumerate((('dpc_commits', 'DPC commits per trial'), ('dpc_drawn_10s', 'DPC splats drawn at 10 s (M)'))):
    b = ax[k + 1]
    for r in rows:
        v = r[key] / (1e6 if key == 'dpc_drawn_10s' else 1)
        b.plot(v, r['dpc_dt_p95'], ls='none', marker=SC_MK[r['scene']], mfc=SC_COL[r['scene']] if r['net'] == 'B80' else 'white',
               mec=SC_COL[r['scene']], ms=4, mew=0.9)
    b.set_xlabel(lab); b.set_ylabel('DPC frame p95 (ms)')
    b.set_title('(b) Commits vs frame p95' if k == 0 else '(c) Drawn splats vs frame p95', loc='left')
ax[2].legend(handles=[Line2D([], [], ls='none', marker='o', mfc='white', mec='k', label='30/50 Mb/s'),
                      Line2D([], [], ls='none', marker='o', mfc='k', mec='k', label='80 Mb/s')], loc='upper left', fontsize=7.0)
save(fig, 'er_framecost_bw', [PATH, E + 'results/bw_TRIALS.csv'], __file__,
     'pairs, condition medians, median of condition medians (primary, D-019) and median of 6 pairs (auxiliary); per-trial association')
for s in summ: print(s)
import scipy.stats as ss
for key in ('dpc_commits', 'dpc_drawn_10s', 'dpc_frames', 'dpc_decode_ms', 'dpc_mb_10s'):
    x = np.array([r[key] for r in rows]); y = np.array([r['dpc_dt_p95'] for r in rows]); m = ~np.isnan(x)
    print(key, 'Spearman vs DPC p95 (18 trials, 6 conditions x 3)', round(ss.spearmanr(x[m], y[m])[0], 3),
          'Coit med', round(float(np.nanmedian([r[key] for r in rows if r['scene'] == 'coit'])), 1),
          'Cozy med', round(float(np.nanmedian([r[key] for r in rows if r['scene'] == 'cozy'])), 1))
