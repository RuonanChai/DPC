"""v6 layout of Fig. 4 (fig_quality_time) and Fig. 7 (fig_operating). The data code is copied verbatim from
figures/v5_net/make_v5_stats.py (curve, real_gains, get, heat-map cells); only the layout changes:
Fig. 4: legends moved into the empty lower-right region of panels (a) and (b), each listing the schemes on that asset; y axis now
        shows every checkpoint (the v5 axis started at 14 dB and clipped the pre-first-image checkpoints); larger type.
Fig. 7: horizontal short network labels grouped under Emulated / LAN / Cloud headers, larger cells and numbers, horizontal color bar
        merged with the status legend. Same cells, same colour scale, same status rules.
Fig. 6 (fig_baselines) is NOT drawn here; it stays as produced by figures/v5_net/make_v5_stats.py."""
import csv, collections, json, numpy as np, sys
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/figures/v6_net')
from netstyle_v6 import plt, E, OUT, FAM, fam, style, COL, FULL, cond_gains, ecdf, box, save
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import Patch, Rectangle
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
def real_gains(runs):
    R = [r for r in csv.DictReader(open(E + 'metrics/REAL_NETWORK_TRIALS.csv')) if r['run'] in runs and r.get('valid') == 'True' and r['auc_psnr'] not in ('', 'nan')]
    P = collections.defaultdict(dict)
    for r in R: P[(r['run'], r['pair'])][r['arm']] = (float(r['auc_psnr']), (r['scene'], r['trace'], r['net']))
    C = collections.defaultdict(list)
    for v in P.values():
        if 'od' in v and 'ac4' in v: C[v['od'][1]].append(v['ac4'][0] - v['od'][0])
    return np.array([np.median(x) for x in C.values()])

# ---------------- Fig. 4 ----------------
fig = plt.figure(figsize=(FULL, 1.48)); gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.08], wspace=0.22, left=0.055, right=0.995, top=0.87, bottom=0.26)
axs = [fig.add_subplot(gs[0, 0])]; axs.append(fig.add_subplot(gs[0, 1], sharey=axs[0])); axs.append(fig.add_subplot(gs[0, 2]))
t = np.array(CPS) / 1000; D4 = {}
for ax, S, title in ((axs[0], ORIG, '(a) Original asset'), (axs[1], REP, '(b) Repacked asset (PD-RAD)')):
    H = []
    for b, a in S:
        st = style(a); y = curve(b, a); D4[f'{b}:{a}'] = [round(float(v), 2) for v in y]
        lw = 1.9 if a == 'ac4' else 1.0
        ln, = ax.plot(t, y, color=st['color'], ls=st['ls'], marker=st['marker'], mfc=st['mfc'], mec=st['color'], lw=lw, ms=3.8 if a == 'ac4' else 3.2, zorder=6 if a == 'ac4' else 3,
                      label=('PD-OD' if a == 'rac4-od-noenh' else 'PD-OD+E' if a == 'rac4-od' else st['label']))
        H.append(ln)
    ax.set_title(title, loc='left'); ax.set_xlabel('Time (s)'); ax.set_xlim(0.2, 10.3); ax.set_ylim(2, 31.5); ax.set_xticks([0, 2, 4, 6, 8, 10]); box(ax)
    ax.legend(handles=H, loc='lower right', ncol=2, fontsize=7.0, handlelength=1.1, columnspacing=0.35, handletextpad=0.25, labelspacing=0.15, borderaxespad=0.15, frameon=False)
axs[0].set_ylabel('PSNR (dB)'); plt.setp(axs[1].get_yticklabels(), visible=True)
G = [('Emul.', np.r_[cond_gains('u1b', 'od'), cond_gains('b4', 'od')], '#D55E00', '-'),
     ('Held-out', cond_gains('iv', 'od'), '#E69F00', '--'),
     ('Real thr.', real_gains({'rll', 'rlc'}), '#0072B2', '-'),
     ('Real unthr.', real_gains({'rn4', 'rn5', 'rne'}), '#56B4E9', '-.'),
     ('Loopback', cond_gains('u0', 'od'), '#000000', ':')]
for lab, g, col, ls in G:
    ecdf(axs[2], g, color=col, ls=ls, lw=1.4, label=f'{lab} ({len(g)})'); D4['cdf:' + lab] = sorted(round(float(x), 3) for x in g)
allg = np.concatenate([g for _, g, _, _ in G])
axs[2].set_xlim(np.floor(allg.min()) - 1.0, np.ceil(allg.max()) + 0.5); axs[2].axvline(0, color='#555555', lw=0.7); axs[2].set_ylim(0, 1.03); box(axs[2])
axs[2].set_xlabel('PSNR gain over OD per condition (dB)'); axs[2].set_ylabel('CDF of conditions'); axs[2].set_title('(c) Across networks', loc='left')
axs[2].legend(loc='upper left', fontsize=7.0, handlelength=1.2, handletextpad=0.25, labelspacing=0.15, borderaxespad=0.15, frameon=False)
D4['cdf_samples'] = int(sum(len(g) for _, g, _, _ in G)); D4['cdf_outside_axis'] = int(sum(((g < axs[2].get_xlim()[0]) | (g > axs[2].get_xlim()[1])).sum() for _, g, _, _ in G))
D4['psnr_outside_axis'] = int(sum(((np.array(v) < 2) | (np.array(v) > 31.5)).sum() for k, v in D4.items() if ':' in k and not k.startswith('cdf')))
LOG['fig4'] = save(fig, 'fig_quality_time', data=D4); json.dump(D4, open(OUT + 'fig_quality_time.values.json', 'w'), indent=0); plt.close(fig)

# ---------------- Fig. 7 ----------------
A = list(csv.DictReader(open(E + 'ABSOLUTE_DELTA_ALL_BASELINES.csv')))
def get(c, n, b, m):
    r = [x for x in A if x['campaign'].split(' ')[0] == c and x['network'] == n and x['baseline'] == b and x['metric'] == m and x['scene'] == 'ALL' and x['paired_delta'] != '']
    return (float(r[0]['paired_delta']), float(r[0]['ci_lo']) if r[0]['ci_lo'] else np.nan, float(r[0]['ci_hi']) if r[0]['ci_hi'] else np.nan, int(r[0]['valid_pairs']), r[0]['favorable_conditions']) if r else None
# columns: same 14 networks as v5; real paths regrouped by server (LAN, cloud) so that short labels suffice
COLS = [('5', 'b4', 'H5'), ('10', 'iv', 'IVM'), ('6–28', 'iv', 'IVV'), ('20', 'H20', 'H20'), ('30', 'bw', 'B30'), ('50', 'bw', 'B50'), ('80', 'bw', 'B80'), ('Loop', 'u0', 'N0'),
        ('T', 'rll', 'LAN_ETH'), ('E', 'rne', 'LAN_ETH'), ('W', 'rn4', 'LAN_WIFI'),
        ('T', 'rlc', 'COS_WIFI'), ('E', 'rne', 'COS_ETH'), ('W', 'rn5', 'COS_WIFI')]
H20C = {'od': 'u1b', 'strict': 'u1', 'progs-adapt': 'u1', 'sgss-res': 'u2b', 'rac4-od': 'u1b', 'rac4-od-noenh': 'u1b'}
ROWS = ['od', 'strict', 'progs-adapt', 'sgss-res', 'rac4-od', 'rac4-od-noenh']
RLAB = {'od': 'OD', 'strict': 'LA-Strict', 'progs-adapt': 'PRoGS-style', 'sgss-res': 'SGSS-R', 'rac4-od': 'PD-OD+E', 'rac4-od-noenh': 'PD-OD'}
M = np.full((len(ROWS), len(COLS)), np.nan); Z = np.zeros_like(M, bool); NC_ = np.zeros_like(M, int); P95 = np.full(len(COLS), np.nan); PN = np.zeros(len(COLS), int)
MINC = 6; D7 = {}
for j, (lab, c, n) in enumerate(COLS):
    for i, b in enumerate(ROWS):
        v = get(H20C[b] if c == 'H20' else c, n, b, 'auc_psnr')
        if v: M[i, j] = v[0]; NC_[i, j] = int(v[4].split('/')[1]); Z[i, j] = not (v[1] > 0 or v[2] < 0); D7[f'heat:{c}:{n}:{b}'] = v
    v = get('u1b' if c == 'H20' else c, n, 'od', 'dt_p95'); D7[f'p95:{c}:{n}'] = v
    if v: P95[j] = v[0]; PN[j] = int(v[4].split('/')[1])
cm = LinearSegmentedColormap.from_list('div', ['#2166AC', '#F4F4F4', '#B35806']); norm = TwoSlopeNorm(0, -3.5, 4.5)
import os
S7 = float(os.environ.get('FIG7_SCALE', '0.9'))   # height relative to the 2.09-in version; layout in absolute inches
WI = 3.4; HEAD, TICK, LEG, GAP, BOT = 0.2, 0.17, 0.43, 0.05, 0.02
r = (2.09 * S7 - HEAD - GAP - TICK - LEG - BOT) / 7.0          # row height of the heat map and the p95 row
HI = HEAD + 6 * r + GAP + r + TICK + LEG + BOT
fig = plt.figure(figsize=(WI, HI)); L0 = 0.63 / WI
def box_(y_top_in, h_in, x0=L0, x1=1 - 0.005): return [x0, 1 - (y_top_in + h_in) / HI, x1 - x0, h_in / HI]
ax = fig.add_axes(box_(HEAD, 6 * r)); ax2 = fig.add_axes(box_(HEAD + 6 * r + GAP, r), sharex=ax)
cax = fig.add_axes(box_(HI - LEG + 0.07, 0.08, 0.04, 0.44)); lax = fig.add_axes(box_(HI - LEG - 0.02, LEG, 0.47, 1.0)); lax.axis('off')
X = np.arange(len(COLS) + 1) - 0.5; ax.grid(False)
qm = ax.pcolormesh(X, np.arange(len(ROWS) + 1) - 0.5, np.ma.masked_invalid(M), cmap=cm, norm=norm, edgecolors='white', linewidth=0.7); ax.set_ylim(len(ROWS) - 0.5, -0.5)
def mark(a, i, j, nc, z, v, dark=None):
    if nc < MINC: a.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, hatch='//////', ec='#8a8a8a', lw=0))
    elif z: a.add_patch(Rectangle((j - 0.44, i - 0.42), 0.88, 0.84, fill=False, ec='#111111', lw=0.7, ls=(0, (1.2, 1.2))))
    a.text(j, i, f'{v:.1f}' if abs(v) < 9.5 else f'{v:.0f}', ha='center', va='center', fontsize=7, color=dark or '#111111', style='italic' if (z and nc >= MINC) else 'normal')
STATUS = {}
for i in range(len(ROWS)):
    for j in range(len(COLS)):
        k = f'{ROWS[i]}|{COLS[j][1]}:{COLS[j][2]}'
        if np.isnan(M[i, j]):
            ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fc='#e4e4e4', ec='white', lw=0.7)); ax.text(j, i, 'NT', ha='center', va='center', fontsize=7, color='#6a6a6a'); STATUS[k] = 'NOT_TESTED'; continue
        mark(ax, i, j, NC_[i, j], Z[i, j], M[i, j], dark='white' if abs(M[i, j]) > 2.9 else '#111111')
        STATUS[k] = ('INSUFFICIENT_N' if NC_[i, j] < MINC else 'CI_SPANS_ZERO' if Z[i, j] else 'CI_EXCLUDES_ZERO') + f' n={NC_[i, j]}'
ax.set_yticks(range(len(ROWS))); ax.set_yticklabels([RLAB[r] for r in ROWS])
ax.tick_params(axis='x', labelbottom=False, bottom=False, top=False); ax.tick_params(axis='y', left=False, right=False)
for a_ in (ax, ax2):
    for xv in (7.5, 10.5): a_.axvline(xv, color='#111111', lw=0.9 if xv == 7.5 else 0.6)
for x0, x1, txt in ((-0.5, 7.5, 'Emulated link (Mb/s)'), (7.5, 10.5, 'LAN'), (10.5, 13.5, 'Cloud')):
    ax.text((x0 + x1) / 2, -0.75, txt, ha='center', va='bottom', fontsize=7.5)
ax2.grid(False); ax2.set_xlim(-0.5, len(COLS) - 0.5); ax2.set_ylim(0.5, -0.5)
for j, v in enumerate(P95):
    if np.isnan(v): ax2.text(j, 0, 'NT', ha='center', va='center', fontsize=7, color='#6a6a6a'); continue
    mark(ax2, 0, j, PN[j], False, v)
ax2.set_yticks([0]); ax2.set_yticklabels(['p95 cost (ms)']); ax2.tick_params(axis='y', left=False, right=False); ax2.tick_params(axis='x', top=False, bottom=False, pad=1.5)
ax2.set_xticks(range(len(COLS))); ax2.set_xticklabels([c[0] for c in COLS], fontsize=7)
cb = fig.colorbar(qm, cax=cax, orientation='horizontal', ticks=[-3, -2, -1, 0, 1, 2, 3, 4]); cb.ax.tick_params(labelsize=7, direction='out', length=2, pad=1); cb.outline.set_linewidth(0.6)
cb.set_label('PSNR gain of DPC (dB)', fontsize=7.5, labelpad=1)
lax.legend(handles=[Patch(fc='white', ec='#8a8a8a', hatch='//////', lw=0.4, label='Fewer than 6 conditions'), Patch(fc='white', ec='#111111', ls=(0, (1.2, 1.2)), lw=0.7, label='95% CI includes 0 (italic)'),
                    Patch(fc='#e4e4e4', ec='#e4e4e4', label='NT: not tested')], loc='center', ncol=1, fontsize=7, handlelength=1.4, borderaxespad=0, frameon=False)
D7['status'] = STATUS
LOG['fig7'] = save(fig, os.environ.get('FIG7_NAME', 'fig_operating'), data_axes=[], data=D7); json.dump(D7, open(OUT + 'fig_operating.values.json', 'w'), indent=0, default=str); plt.close(fig)
print(json.dumps({k: {kk: v[kk] for kk in ('min_font_pt', 'text_overlaps', 'legend_over_data')} for k, v in LOG.items()}), 'outside', D4['cdf_outside_axis'], D4['psnr_outside_axis'])
