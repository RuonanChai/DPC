"""v5 figures from frozen tables (no new trials):
fig_quality_time: median PSNR over time for every scheme at 150 ms / 20 Mb/s, (a) original asset, (b) same repacked asset, and
  (c) CDF of per-condition gains over OD across network regimes;
fig_baselines: DPC minus every baseline on three metrics (PSNR, first image, frame p95), paired condition medians with 95% CI;
fig_operating: heat map of the PSNR gain over each baseline on every emulated network and real path, plus the frame p95 cost."""
import csv, collections, json, numpy as np, sys, matplotlib
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/figures/v5_net')
from netstyle import plt, E, OUT, FAM, fam, style, HATCH_REP, COL, FULL, cond_gains, ecdf, box
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
CPS = [500, 1000, 1500, 2000, 3000, 4000, 5000, 6500, 8000, 10000]
LOG = {}
def curve(batch, arm):
    C = collections.defaultdict(list)
    for r in csv.DictReader(open(f'{E}results/{batch}_TRIALS.csv')):
        if r['valid'] == 'True' and r['arm'] == arm: C[(r['scene'], r['trace'])].append([float(r[f'psnr_{c}']) for c in CPS])
    assert len(C) == 16, (batch, arm, len(C))
    return np.median(np.array([np.median(v, axis=0) for v in C.values()]), 0)
ORIG = [('u1b', 'od'), ('opt', 'od-opt'), ('u1', 'strict'), ('u1', 'partial'), ('u1', 'progs-adapt'), ('u2b', 'sgss-dep'), ('u2b', 'sgss-res'), ('u1b', 'ac4')]
REP = [('u1b', 'rac4-od-noenh'), ('u1b', 'rac4-od'), ('u1', 'rac4-strict'), ('u1', 'rac4-partial'), ('u1', 'rac4-progs-adapt'), ('u2b', 'rac4-sgss-dep'), ('u2b', 'rac4-sgss-res'), ('u1b', 'ac4')]
fig, axs = plt.subplots(1, 3, figsize=(FULL, 1.64), gridspec_kw={'width_ratios': [1, 1, 1.12]})
t = np.array(CPS) / 1000
for ax, S, title in ((axs[0], ORIG, '(a) Original asset'), (axs[1], REP, '(b) Same repacked asset')):
    for b, a in S:
        st = style(a); y = curve(b, a); LOG[f'{b}:{a}'] = [round(float(v), 2) for v in y]
        ax.plot(t, y, color=st['color'], ls=st['ls'], marker=st['marker'], mfc=st['mfc'], mec=st['color'], lw=st['lw'], zorder=5 if a == 'ac4' else 3)
    ax.set_title(title, loc='left'); ax.set_xlabel('Time (s)'); ax.set_xlim(0.3, 10.2); ax.set_ylim(14, 30); box(ax)
axs[0].set_ylabel('PSNR (dB)')
H = [Line2D([], [], color=FAM[k][1], ls=FAM[k][2], marker=FAM[k][3], lw=1.7 if k == 'ac4' else 1.1, label=FAM[k][0]) for k in FAM]
fig.legend(handles=H, loc='upper center', bbox_to_anchor=(0.5, 1.0), ncol=10, fontsize=6.4, handlelength=2.0, columnspacing=0.9)
def real_gains(runs):
    R = [r for r in csv.DictReader(open(E + 'metrics/REAL_NETWORK_TRIALS.csv')) if r['run'] in runs and r.get('valid') == 'True' and r['auc_psnr'] not in ('', 'nan')]
    P = collections.defaultdict(dict)
    for r in R: P[(r['run'], r['pair'])][r['arm']] = (float(r['auc_psnr']), (r['scene'], r['trace'], r['net']))
    C = collections.defaultdict(list)
    for v in P.values():
        if 'od' in v and 'ac4' in v: C[v['od'][1]].append(v['ac4'][0] - v['od'][0])
    return np.array([np.median(x) for x in C.values()])
G = [('Emul. 5-30 Mb/s', np.r_[cond_gains('u1b', 'od'), cond_gains('b4', 'od')], '#D55E00', '-'),
     ('Held-out', cond_gains('iv', 'od'), '#E69F00', '--'),
     ('Real thr.', real_gains({'rll', 'rlc'}), '#0072B2', '-'),
     ('Real fast', real_gains({'rn4', 'rn5', 'rne'}), '#56B4E9', '-.'),
     ('Loopback', cond_gains('u0', 'od'), '#000000', ':')]
for lab, g, col, ls in G: ecdf(axs[2], g, color=col, ls=ls, lw=1.3, label=f'{lab} ({len(g)})')
allg = np.concatenate([g for _, g, _, _ in G]); lo_, hi_ = np.floor(allg.min()) - 0.5, np.ceil(allg.max()) + 0.5; LOG['cdf_range'] = [float(allg.min()), float(allg.max())]
axs[2].set_xlim(np.floor(allg.min()) - 2.5, np.ceil(allg.max()) + 0.5); axs[2].axvline(0, color='#555555', lw=0.7); axs[2].set_ylim(0, 1.02); box(axs[2])
axs[2].set_xlabel('PSNR gain over OD per condition (dB)'); axs[2].set_ylabel('CDF'); axs[2].set_title('(c) Across networks', loc='left')
axs[2].legend(loc='upper left', fontsize=6.0, handlelength=1.3, handletextpad=0.4, labelspacing=0.2, borderaxespad=0.15)
LOG['cdf_outside'] = int(sum(((g < np.floor(allg.min()) - 2.5) | (g > np.ceil(allg.max()) + 0.5)).sum() for _, g, _, _ in G))
fig.tight_layout(w_pad=1.0, rect=(0, 0, 1, 0.88)); fig.savefig(OUT + 'fig_quality_time.pdf'); plt.close(fig)

# ---------------- every baseline on three metrics ----------------
A = list(csv.DictReader(open(E + 'ABSOLUTE_DELTA_ALL_BASELINES.csv')))
def get(c, n, b, m):
    r = [x for x in A if x['campaign'].split(' ')[0] == c and x['network'] == n and x['baseline'] == b and x['metric'] == m and x['scene'] == 'ALL' and x['paired_delta'] != '']
    return (float(r[0]['paired_delta']), float(r[0]['ci_lo']) if r[0]['ci_lo'] else np.nan, float(r[0]['ci_hi']) if r[0]['ci_hi'] else np.nan, int(r[0]['valid_pairs']), r[0]['favorable_conditions']) if r else None
GROUPS = [('On demand', ('u1b', 'od'), ('u1b', 'rac4-od-noenh')), ('OD-Opt', ('opt', 'od-opt'), None), ('LA-Strict', ('u1', 'strict'), ('u1', 'rac4-strict')),
          ('LA-Partial', ('u1', 'partial'), ('u1', 'rac4-partial')), ('PRoGS-style', ('u1', 'progs-adapt'), ('u1', 'rac4-progs-adapt')),
          ('SGSS-C', ('u2b', 'sgss-dep'), ('u2b', 'rac4-sgss-dep')), ('SGSS-R', ('u2b', 'sgss-res'), ('u2b', 'rac4-sgss-res')), ('On demand+E', None, ('u1b', 'rac4-od'))]
MET = [('auc_psnr', 1, 'PSNR gain (dB)', '(a) Time-averaged PSNR'), ('fv_ms', -1, 'First image earlier by (ms)', '(b) Time to first image'), ('dt_p95', 1, 'Frame p95 change (ms)', '(c) Frame-interval p95')]
fig, axs = plt.subplots(1, 3, figsize=(FULL, 1.6))
w = 0.38
for ax, (m, sg, yl, title) in zip(axs, MET):
    for i, (g, o, rp) in enumerate(GROUPS):
        for j, cb in enumerate((o, rp)):
            if cb is None: continue
            c, b = cb; v = get(c, 'H20', b, m); LOG[f'bar:{m}:{c}:{b}'] = v
            x = i + (j - 0.5) * w if (o and rp) else i
            col = FAM['rac4-od-noenh'][1] if b == 'rac4-od-noenh' else FAM[fam(b)][1]
            y, lo, hi = sg * v[0], sg * v[1], sg * v[2]; lo, hi = min(lo, hi), max(lo, hi)
            ax.bar(x, y, w * 0.92, color='white' if j else col, edgecolor=col, hatch=HATCH_REP if j else None, lw=0.8, zorder=3)
            ax.errorbar(x, y, yerr=[[y - lo], [hi - y]], fmt='none', ecolor='#222222', elinewidth=0.7, capsize=1.6, zorder=4)
    ax.set_xticks(range(len(GROUPS))); ax.set_xticklabels([g for g, *_ in GROUPS], rotation=40, ha='right', rotation_mode='anchor', fontsize=6.6)
    ax.axhline(0, color='#333333', lw=0.7); ax.set_ylabel(yl); ax.set_title(title, loc='left'); ax.set_xlim(-0.6, len(GROUPS) - 0.4); box(ax)
fig.legend(handles=[Patch(facecolor='#777777', edgecolor='#777777', label='Baseline on the original asset'), Patch(facecolor='white', edgecolor='#777777', hatch=HATCH_REP, label='Baseline on the repacked asset used by DPC')],
              loc='upper center', bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=6.6)
fig.tight_layout(w_pad=1.2, rect=(0, 0, 1, 0.88)); fig.savefig(OUT + 'fig_baselines.pdf'); plt.close(fig)

# ---------------- heat map: gain over each baseline on every network ----------------
COLS = [('5', 'b4', 'H5'), ('10', 'iv', 'IVM'), ('6-28', 'iv', 'IVV'), ('20', 'H20', 'H20'), ('30', 'bw', 'B30'), ('50', 'bw', 'B50'), ('80', 'bw', 'B80'), ('Loop', 'u0', 'N0'),
        ('LAN thr.', 'rll', 'LAN_ETH'), ('Cloud thr.', 'rlc', 'COS_WIFI'), ('Cloud Wi-Fi', 'rn5', 'COS_WIFI'), ('Cloud wired', 'rne', 'COS_ETH'), ('LAN wired', 'rne', 'LAN_ETH'), ('LAN Wi-Fi', 'rn4', 'LAN_WIFI')]
H20C = {'od': 'u1b', 'strict': 'u1', 'progs-adapt': 'u1', 'sgss-res': 'u2b', 'rac4-od': 'u1b', 'rac4-od-noenh': 'u1b'}
ROWS = ['od', 'strict', 'progs-adapt', 'sgss-res', 'rac4-od', 'rac4-od-noenh']
M = np.full((len(ROWS), len(COLS)), np.nan); Z = np.zeros_like(M, bool); NC_ = np.zeros_like(M, int); P95 = np.full(len(COLS), np.nan); PN = np.zeros(len(COLS), int)
MINC = 6  # fewer conditions than this: no interval reported (same rule as the earlier manuscript figure)
for j, (lab, c, n) in enumerate(COLS):
    for i, b in enumerate(ROWS):
        v = get(H20C[b] if c == 'H20' else c, n, b, 'auc_psnr')
        if v: M[i, j] = v[0]; NC_[i, j] = int(v[4].split('/')[1]); Z[i, j] = not (v[1] > 0 or v[2] < 0); LOG[f'heat:{lab}:{b}'] = v
    v = get('u1b' if c == 'H20' else c, n, 'od', 'dt_p95'); LOG[f'p95:{lab}'] = v
    if v: P95[j] = v[0]; PN[j] = int(v[4].split('/')[1])
from matplotlib.patches import Rectangle
cm = LinearSegmentedColormap.from_list('div', ['#2166AC', '#F4F4F4', '#B35806']); norm = TwoSlopeNorm(0, -3.5, 4.5)
fig = plt.figure(figsize=(COL, 2.0)); gs = fig.add_gridspec(2, 2, height_ratios=[len(ROWS), 1.1], width_ratios=[1, 0.03], hspace=0.08, wspace=0.03, left=0.2, right=0.9, top=0.9, bottom=0.29)
ax = fig.add_subplot(gs[0, 0]); ax2 = fig.add_subplot(gs[1, 0], sharex=ax); cax = fig.add_subplot(gs[0, 1])
X = np.arange(len(COLS) + 1) - 0.5; ax.grid(False)
qm = ax.pcolormesh(X, np.arange(len(ROWS) + 1) - 0.5, np.ma.masked_invalid(M), cmap=cm, norm=norm, edgecolors='white', linewidth=0.6); ax.set_ylim(len(ROWS) - 0.5, -0.5)
def mark(a, i, j, nc, z, v, fs=6.0, dark=None):
    if nc < MINC: a.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, hatch='//////', ec='#8a8a8a', lw=0))
    elif z: a.add_patch(Rectangle((j - 0.42, i - 0.40), 0.84, 0.80, fill=False, ec='#111111', lw=0.7, ls=(0, (1.2, 1.2))))
    a.text(j, i, f'{v:.1f}' if abs(v) < 9.5 else f'{v:.0f}', ha='center', va='center', fontsize=fs, color=dark or '#111111', style='italic' if (z and nc >= MINC) else 'normal')
for i in range(len(ROWS)):
    for j in range(len(COLS)):
        if np.isnan(M[i, j]):
            ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fc='#e4e4e4', ec='white', lw=0.6)); ax.text(j, i, 'NT', ha='center', va='center', fontsize=6.0, color='#7a7a7a'); continue
        mark(ax, i, j, NC_[i, j], Z[i, j], M[i, j], dark='white' if abs(M[i, j]) > 2.9 else '#111111')
ax.set_yticks(range(len(ROWS))); ax.set_yticklabels([FAM[r][0] for r in ROWS], fontsize=6.6)
ax.tick_params(axis='x', labelbottom=False, bottom=False, top=False); ax.tick_params(axis='y', left=False, right=False)
for a_ in (ax, ax2): a_.axvline(7.5, color='#111111', lw=0.9)
ax.text(3.5, -0.8, 'Emulated link (Mb/s)', ha='center', fontsize=6.6); ax.text(10.5, -0.8, 'Real path', ha='center', fontsize=6.6)
cb = fig.colorbar(qm, cax=cax, ticks=[-3, -2, -1, 0, 1, 2, 3, 4]); cb.set_label('PSNR gain of DPC (dB)', fontsize=6.4, labelpad=2); cb.ax.tick_params(labelsize=6.2, direction='out', right=True, left=False, length=2); cb.outline.set_linewidth(0.6)
ax2.grid(False); ax2.set_xlim(-0.5, len(COLS) - 0.5); ax2.set_ylim(0.5, -0.5)
for j, v in enumerate(P95):
    if np.isnan(v): ax2.text(j, 0, 'NT', ha='center', va='center', fontsize=6.0, color='#7a7a7a'); continue
    mark(ax2, 0, j, PN[j], False, v)
ax2.set_yticks([0]); ax2.set_yticklabels(['p95 cost (ms)'], fontsize=6.6); ax2.tick_params(axis='y', left=False, right=False); ax2.tick_params(axis='x', top=False, bottom=False)
ax2.set_xticks(range(len(COLS))); ax2.set_xticklabels([c[0] for c in COLS], rotation=45, ha='right', rotation_mode='anchor', fontsize=6.4)
fig.legend(handles=[Patch(fc='white', ec='#8a8a8a', hatch='//////', lw=0.4, label='Fewer than 6 conditions'), Patch(fc='white', ec='#111111', ls=(0, (1.2, 1.2)), lw=0.7, label='95% CI includes 0 (italic)'),
                    Patch(fc='#e4e4e4', ec='#e4e4e4', label='NT: not tested')], loc='lower center', bbox_to_anchor=(0.5, -0.005), ncol=3, fontsize=6.0, handlelength=1.4, handletextpad=0.4, columnspacing=0.8)
fig.savefig(OUT + 'fig_operating.pdf'); plt.close(fig)
LOG['heat_status'] = {f'{ROWS[i]}|{COLS[j][0]}': ('NOT_TESTED' if np.isnan(M[i, j]) else 'INSUFFICIENT_N' if NC_[i, j] < MINC else 'CI_SPANS_ZERO' if Z[i, j] else 'CI_EXCLUDES_ZERO') + f' n={NC_[i, j]}' for i in range(len(ROWS)) for j in range(len(COLS))}
json.dump(LOG, open(OUT + 'v5_values.json', 'w'), indent=0)
print('ok outside', LOG['cdf_outside'])
