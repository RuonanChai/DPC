"""fig_overhead.pdf — client frame cost vs bandwidth, from formal batches u1b (H20) and bw (B30/B50/B80), arms od, rac4-od-noenh, ac4.
Three summaries of the frame-interval p95 difference vs OD: whole session (as in all reported tables), first 10 s (quality window),
and workload-matched (same active-splat bin; gputime/WORKLOAD_MATCHED_FRAMES.csv). Medians over pairs/trial-bins; bars = IQR."""
import json, glob, os, collections, csv
import numpy as np, matplotlib
matplotlib.use('pdf'); import matplotlib.pyplot as plt
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'
P = collections.defaultdict(dict)
for batch in ('u1b', 'bw'):
    for f in glob.glob(f'{E}/runs/{batch}/*/R.json'):
        d = json.load(open(os.path.dirname(f) + '/DONE.json'))
        if d['arm'] not in ('od', 'rac4-od-noenh', 'ac4') or d.get('error'): continue
        F = json.load(open(f))['frames']; full = [x[1] for x in F[1:]]; w = [x[1] for x in F if 0 < x[0] <= 10000 and x[8] == 0]
        P[(batch, d['scene'], d['trace'], d['net'], d['rep'])][d['arm']] = (np.percentile(full, 95), np.percentile(w, 95))
WM = list(csv.DictReader(open(f'{E}/gputime/WORKLOAD_MATCHED_FRAMES.csv')))
NETS = ['H20', 'B30', 'B50', 'B80']; LAB = ['20 Mb/s\n150 ms', '30 Mb/s\n80 ms', '50 Mb/s\n80 ms', '80 Mb/s\n80 ms']
fig, axs = plt.subplots(1, 2, figsize=(7.16, 2.5), sharey=True)
for ax, (arm, title) in zip(axs, (('ac4', '(a) Proposed $-$ OD'), ('rac4-od-noenh', '(b) Repacked asset, on-demand $-$ OD'))):
    for j, (kind, col, mk) in enumerate((('whole session', '#4c72b0', 'o'), ('first 10 s', '#55a868', 's'), ('workload-matched', '#c44e52', '^'))):
        med, lo, hi = [], [], []
        for net in NETS:
            if kind == 'workload-matched':
                d = [float(r['d_p95']) for r in WM if r['net'] == net and r['contrast'] == f'{arm}-od']
            else:
                i = 0 if kind == 'whole session' else 1
                d = [v[arm][i] - v['od'][i] for k, v in P.items() if k[3] == net and arm in v and 'od' in v]
            med.append(np.median(d)); lo.append(np.percentile(d, 25)); hi.append(np.percentile(d, 75))
        x = np.arange(len(NETS)) + (j - 1) * 0.22
        ax.errorbar(x, med, yerr=[np.array(med) - lo, np.array(hi) - med], fmt=mk, color=col, ms=4, capsize=2, lw=1, label=kind)
    ax.axhline(0, color='k', lw=0.6); ax.set_xticks(range(len(NETS))); ax.set_xticklabels(LAB, fontsize=7); ax.set_title(title, fontsize=8); ax.tick_params(labelsize=7); ax.grid(axis='y', lw=0.3)
axs[0].set_ylabel('$\\Delta$ frame-interval p95 (ms)', fontsize=8); axs[1].legend(fontsize=6.5, frameon=False, loc='upper left')
fig.text(0.5, -0.02, 'Emulated links; median and IQR over 32 (20 Mb/s) or 6 (others) pairs, or over trial-bins (workload-matched).', ha='center', fontsize=6.5)
fig.tight_layout(); fig.savefig(f'{E}/figures/fig_overhead.pdf', bbox_inches='tight'); print('ok')
