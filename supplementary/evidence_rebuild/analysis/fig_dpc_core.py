"""Core DPC-line figures for the Extended Report (all from frozen per-pair / per-trial files; no new trials).

er_contrast_forest   every DPC (AC4.1 d61af34e) contrast on time-averaged PSNR [0.5,10] s from ABSOLUTE_DELTA_ALL_BASELINES.csv
                     (metrics/absolute_delta.py output; median of condition medians, two-stage condition bootstrap CI, shown
                     only with >= 6 conditions). Pre-fix AC4 builds and the contaminated rn3 batch are excluded and listed.
er_quality_time      u1b checkpoint PSNR per scene: median and IQR over the 8 trials of each arm and scene.
er_heatmap           per-condition gains, scene x trajectory: u1b DPC-OD, u1b DPC-PD-OD, iv DPC-OD (held-out).
er_network_points    per-condition DPC-OD gains per emulated link (points + median), real paths in a separate panel.
er_quality_cost      per-condition quality gain vs whole-session frame-p95 cost, emulated links.
er_stranded          received bytes held in incomplete chunks (main batch, native arms only).
er_model             model predicted vs measured change of log drawable splats, and sign vs measured PSNR change (48 cells).
er_laptop            cross-device per-condition gains (laptop vs Thor) from results/laptop/CROSS_DEVICE_PAIRS.csv.
er_ablation          ablations (abl2, abl, b3): per-condition medians.
"""
import sys, csv, collections, numpy as np
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/TMM_EVIDENCE_REBUILD_20261130/analysis')
from erlib import *
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
LOG = {}
ABS = E + 'ABSOLUTE_DELTA_ALL_BASELINES.csv'
A = list(csv.DictReader(open(ABS)))

# ---------------- forest ----------------
F = [a for a in A if a['metric'] == 'auc_psnr' and a['scene'] == 'ALL' and a['paired_delta'] != '']
keep = [a for a in F if ('AC4.1' in a['method'] or a['campaign'].split(' ')[0] == 'opt') and 'CONTAMINATED' not in a['campaign']]  # opt: method label '?' in the CSV, module d61af34e verified in MASTER_ALL_TRIALS.csv
excl = sorted({(a['campaign'], a['method']) for a in F if a not in keep})
NETNAME = {'H20': '150 ms, 20 Mb/s', 'H5': '150 ms, 5 Mb/s', 'VAR': '60 ms, 5-30 Mb/s', 'IVM': '100 ms, 10 Mb/s',
           'IVV': '120 ms, 6-28 Mb/s', 'B30': '80 ms, 30 Mb/s', 'B50': '80 ms, 50 Mb/s', 'B80': '80 ms, 80 Mb/s',
           'N0': 'loopback', 'LAN_ETH': 'LAN Ethernet', 'LAN_WIFI': 'LAN Wi-Fi', 'COS_WIFI': 'cloud Wi-Fi', 'COS_ETH': 'cloud Ethernet'}
order = ['u1b', 'opt', 'u1', 'u2b', 'iv', 'b4', 'b2', 'bw', 'u0', 'rll', 'rlc', 'rn3b', 'rn4', 'rn5', 'rne', 'u3']
keep.sort(key=lambda a: (order.index(a['campaign'].split(' ')[0]) if a['campaign'].split(' ')[0] in order else 99, a['network'], a['baseline']))
with open(DATA + 'dpc_contrasts_auc_psnr.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['campaign', 'network', 'baseline', 'median_of_condition_medians_db', 'ci_lo', 'ci_hi', 'valid_pairs', 'favorable_conditions'])
    for a in keep: w.writerow([a['campaign'], a['network'], a['baseline'], a['paired_delta'], a['ci_lo'], a['ci_hi'], a['valid_pairs'], a['favorable_conditions']])
fig, ax = plt.subplots(figsize=(FULL, 0.135 * len(keep) + 0.55))
y = np.arange(len(keep))[::-1]
for yi, a in zip(y, keep):
    b = a['baseline']; st = style(b) if fam(b) in FAM else dict(color='#444444', marker='o', mfc='#444444')
    v = float(a['paired_delta']); n = int(a['favorable_conditions'].split('/')[1])
    if a['ci_lo'] and n >= 6: ax.plot([float(a['ci_lo']), float(a['ci_hi'])], [yi, yi], color=st['color'], lw=1.0)
    ax.plot(v, yi, ls='none', marker=st['marker'], mfc=st['mfc'] if n >= 6 else 'white', mec=st['color'], ms=4)
    ax.text(6.35, yi, a['favorable_conditions'], va='center', fontsize=7.0)
lab = [f"{a['campaign'].split(' ')[0]}  {NETNAME.get(a['network'], a['network'])}  vs {style(a['baseline'])['label'] if fam(a['baseline']) in FAM else {'ac4-orig': 'AC4 pre-fix'}.get(a['baseline'], a['baseline'])}" for a in keep]
ax.set_yticks(y); ax.set_yticklabels(lab, fontsize=7.0); ax.axvline(0, color='#888888', lw=0.6); ax.set_xlim(-4.6, 7.2)
ax.set_xlabel('DPC minus baseline, time-averaged PSNR 0.5-10 s (dB); open marker: < 6 conditions, no interval')
ax.grid(axis='x', color='#dddddd', lw=0.4); ax.grid(axis='y', visible=False)
ax.text(6.35, y[0] + 1, 'favorable', fontsize=7.0)
save(fig, 'er_contrast_forest', [ABS], __file__, 'median of condition medians, two-stage condition bootstrap 95% CI (absolute_delta.py), only AC4.1 rows',
     note='excluded: ' + '; '.join(f'{c} [{m}]' for c, m in excl))
LOG['forest_rows'] = len(keep); LOG['forest_excluded'] = excl

# ---------------- quality over time (u1b) ----------------
CPS = [500, 1000, 1500, 2000, 3000, 4000, 5000, 6500, 8000, 10000]
U = [r for r in csv.DictReader(open(E + 'results/u1b_TRIALS.csv')) if r['valid'] == 'True']
fig, axs = plt.subplots(1, 4, figsize=(FULL, 1.75), sharey=True, gridspec_kw=dict(wspace=0.08))
t = np.array(CPS) / 1000
for ax, sc in zip(axs, ['cozy', 'hobbiton', 'coit', 'poland']):
    for arm in ('od', 'rac4-od-noenh', 'rac4-od', 'ac4'):
        M = np.array([[fnum(r[f'psnr_{c}']) for c in CPS] for r in U if r['arm'] == arm and r['scene'] == sc])
        if not len(M): continue
        st = style(arm); med = np.nanmedian(M, 0)
        ax.fill_between(t, np.nanpercentile(M, 25, 0), np.nanpercentile(M, 75, 0), color=st['color'], alpha=0.13, lw=0)
        ax.plot(t, med, color=st['color'], ls=st['ls'], marker=st['marker'], mfc=st['mfc'], ms=3, lw=st['lw'], label=st['label'] + f' (n={len(M)})' if sc == 'cozy' else st['label'])
    ax.set_title(SCENE[sc], loc='left'); ax.set_xlabel('Time since t$_0$ (s)')
axs[0].set_ylabel('PSNR (dB)'); axs[0].legend(loc='lower right', fontsize=7.0)
save(fig, 'er_quality_time', [E + 'results/u1b_TRIALS.csv'], __file__, 'median and IQR over the 8 valid trials per arm and scene (4 trajectories x 2 reps)')

# ---------------- heat maps ----------------
def condmat(batch, base, test='ac4'):
    rows, p = pairs(batch, base, test); cm, _ = cond_medians(rows, 'd_auc_psnr'); return cm, p
H = [('u1b', 'od', 'DPC $-$ OD (u1b)'), ('u1b', 'rac4-od-noenh', 'DPC $-$ PD-OD (u1b)'), ('iv', 'od', 'DPC $-$ OD, held-out (iv)')]
fig, axs = plt.subplots(1, 3, figsize=(FULL, 1.85), gridspec_kw=dict(wspace=0.55))
cmap = LinearSegmentedColormap.from_list('div', ['#2166AC', '#F4F4F4', '#B35806']); norm = TwoSlopeNorm(0, -2, 6)
srcs = []
for ax, (b, base, title) in zip(axs, H):
    cm, p = condmat(b, base); srcs.append(p)
    scenes = sorted({k[0] for k in cm}, key=lambda s: ['cozy', 'hobbiton', 'coit', 'poland'].index(s))
    cols = sorted({(k[1], k[2]) for k in cm})
    M = np.array([[cm.get((s, tr, n), np.nan) for (tr, n) in cols] for s in scenes])
    ax.pcolormesh(np.arange(M.shape[1] + 1) - 0.5, np.arange(M.shape[0] + 1) - 0.5, np.ma.masked_invalid(M), cmap=cmap, norm=norm, edgecolors='white', linewidth=0.6); ax.set_xlim(-0.5, M.shape[1] - 0.5); ax.set_ylim(M.shape[0] - 0.5, -0.5)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if not np.isnan(M[i, j]): ax.text(j, i, f'{M[i, j]:.1f}', ha='center', va='center', fontsize=7.0)
    ax.set_yticks(range(len(scenes))); ax.set_yticklabels([SCENE[s].split()[0] for s in scenes])
    AB_ = {'burst_turn': 'BT', 'orbit': 'OR', 'random_walk': 'RW', 'stop_go': 'SG', 'iv_dolly': 'DO', 'iv_figure8': 'F8', 'iv_spline': 'SP'}
    ax.set_xticks(range(len(cols))); ax.set_xticklabels([AB_.get(tr, tr) + (f"\n{'10' if n == 'IVM' else '6-28'}" if b == 'iv' else '') for tr, n in cols], fontsize=7.0, rotation=0)
    ax.set_title(title, loc='left'); ax.grid(False)
save(fig, 'er_heatmap', srcs, __file__, 'condition median of paired differences in time-averaged PSNR (dB); one cell per scene x trajectory (x network for iv)')

# ---------------- emulated links and real paths ----------------
NETS = [('b4', 'H5', '5'), ('iv', 'IVM', '10'), ('iv', 'IVV', '6-28'), ('b4', 'VAR', '5-30'), ('u1b', 'H20', '20'), ('bw', 'B30', '30'),
        ('bw', 'B50', '50'), ('bw', 'B80', '80'), ('u0', 'N0', 'loop')]
fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.0), gridspec_kw=dict(width_ratios=[1.6, 1], wspace=0.22))
ax = axs[0]; srcs = []; NP = []
for j, (b, n, lab) in enumerate(NETS):
    rows, p = pairs(b, 'od', 'ac4', [n]); srcs.append(p); cm, _ = cond_medians(rows, 'd_auc_psnr')
    for k, v in cm.items(): ax.plot(j + (hash(k) % 7 - 3) * 0.04, v, ls='none', marker=SC_MK[k[0]], mfc='white', mec=SC_COL[k[0]], ms=3.6, mew=0.8)
    med = float(np.median(list(cm.values()))); ax.plot([j - 0.3, j + 0.3], [med, med], color='black', lw=1.3)
    NP.append(dict(batch=b, net=n, n_conditions=len(cm), median=round(med, 3), positive=sum(v > 0 for v in cm.values())))
ax.set_xticks(range(len(NETS))); ax.set_xticklabels([l for _, _, l in NETS]); ax.axhline(0, color='#888888', lw=0.6)
ax.set_xlabel('Emulated link rate (Mb/s); RTT differs between links')
ax.set_ylabel('DPC $-$ OD (dB)'); ax.set_title('(a) Emulated links, one point per condition', loc='left')
ax.legend(handles=[Line2D([], [], ls='none', marker=SC_MK[s], mfc='white', mec=SC_COL[s], label=SCENE[s].split()[0]) for s in SC_MK] +
          [Line2D([], [], color='black', lw=1.3, label='median of conditions')], loc='lower left', fontsize=7.0, ncol=2)
RN = [r for r in csv.DictReader(open(E + 'metrics/REAL_NETWORK_TRIALS.csv')) if r.get('valid') == 'True' and r['auc_psnr'] not in ('', 'nan')]
P2 = collections.defaultdict(dict)
for r in RN: P2[(r['run'], r['net'], r['pair'])][r['arm']] = (float(r['auc_psnr']), r['scene'], r['trace'])
REAL = [('rll', 'LAN_ETH', 'LAN\nE, T'), ('rne', 'LAN_ETH', 'LAN\nE'), ('rn4', 'LAN_WIFI', 'LAN\nW'), ('rlc', 'COS_WIFI', 'cloud\nW, T'), ('rne', 'COS_ETH', 'cloud\nE'), ('rn5', 'COS_WIFI', 'cloud\nW')]
ax = axs[1]; RP = []
for j, (run, net, lab) in enumerate(REAL):
    C = collections.defaultdict(list)
    for (ru, ne, pr), v in P2.items():
        if ru == run and ne == net and 'od' in v and 'ac4' in v: C[(v['od'][1], v['od'][2])].append(v['ac4'][0] - v['od'][0])
    cm = {k: float(np.median(v)) for k, v in C.items()}
    for k, v in cm.items(): ax.plot(j + (hash(k) % 5 - 2) * 0.05, v, ls='none', marker=SC_MK[k[0]], mfc='white', mec=SC_COL[k[0]], ms=3.6, mew=0.8)
    if cm:
        med = float(np.median(list(cm.values()))); ax.plot([j - 0.3, j + 0.3], [med, med], color='black', lw=1.3)
        RP.append(dict(run=run, net=net, n_conditions=len(cm), median=round(med, 3), positive=sum(v > 0 for v in cm.values())))
ax.set_xticks(range(len(REAL))); ax.set_xticklabels([l for *_, l in REAL], fontsize=7.0); ax.axhline(0, color='#888888', lw=0.6)
ax.set_title('(b) Real paths (T: browser-throttled)', loc='left'); ax.set_xlabel('Server, interface')
save(fig, 'er_network_points', srcs + [E + 'metrics/REAL_NETWORK_TRIALS.csv'], __file__, 'condition medians of paired differences; black bar = median of conditions')
LOG['emulated'] = NP; LOG['real'] = RP

# ---------------- quality vs cost ----------------
fig, ax = plt.subplots(figsize=(COL, 2.3)); QC = []
for j, (b, n, lab) in enumerate(NETS):
    rows, _ = pairs(b, 'od', 'ac4', [n]); q, _ = cond_medians(rows, 'd_auc_psnr'); c, _ = cond_medians(rows, 'd_dt_p95')
    mk = ['o', 's', '^', 'D', 'v', '<', '>', 'P', 'X'][j]
    for k in q:
        if k in c: ax.plot(c[k], q[k], ls='none', marker=mk, mfc='white', mec='#333333', ms=3.6, mew=0.7); QC.append((n, k, q[k], c[k]))
ax.axhline(0, color='#888888', lw=0.6); ax.axvline(0, color='#888888', lw=0.6)
ax.set_xlabel('Frame p95, DPC $-$ OD (ms), whole session'); ax.set_ylabel('PSNR gain (dB)')
ax.legend(handles=[Line2D([], [], ls='none', marker=['o', 's', '^', 'D', 'v', '<', '>', 'P', 'X'][j], mfc='white', mec='#333333', label=lab) for j, (_, _, lab) in enumerate(NETS)],
          title='Link (Mb/s)', fontsize=6, title_fontsize=7.0, ncol=5, loc='upper center', bbox_to_anchor=(0.5, -0.19), handletextpad=0.1, columnspacing=0.6)
save(fig, 'er_quality_cost', srcs, __file__, 'per-condition medians of paired differences (quality and cost from the same pairs)')
import scipy.stats as ss
LOG['quality_cost_spearman'] = round(float(ss.spearmanr([x[2] for x in QC], [x[3] for x in QC])[0]), 3); LOG['quality_cost_n'] = len(QC)

# ---------------- stranded bytes (main, native arms) ----------------
MM = [r for r in csv.DictReader(open(E + 'MASTER_ALL_METRICS.csv')) if r['run'] == 'main' and r['valid'] == 'True']
fig, ax = plt.subplots(figsize=(COL, 2.0)); ST = {}
for arm in ('od', 'od16k-ns', 'od-ns', 'strict'):
    M = np.array([[fnum(r[f'stranded_frac_{c}']) for c in (1000, 2000, 3000, 5000, 8000)] for r in MM if r['arm'] == arm])
    if not len(M): continue
    st = style(arm); med = np.nanmedian(M, 0); ST[arm] = [round(float(x), 3) for x in med] + [len(M)]
    ax.plot([1, 2, 3, 5, 8], med * 100, color=st['color'], ls=st['ls'], marker=st['marker'], mfc=st['mfc'], ms=3.2, label=f"{st['label']} (n={len(M)})")
ax.set_xlabel('Time since t$_0$ (s)'); ax.set_ylabel('Received bytes in incomplete\nchunks (%), median'); ax.legend(fontsize=7.0)
save(fig, 'er_stranded', [E + 'MASTER_ALL_METRICS.csv'], __file__, 'median over valid trials of the main batch (Spark-OD build 5e273c4e arms only)')
LOG['stranded'] = ST

# ---------------- model ----------------
MP = E + 'audits/G_model/CELL_PREDICTIONS.csv'; MC = list(csv.DictReader(open(MP)))
fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.1), gridspec_kw=dict(wspace=0.3))
fams = sorted({r['family'] for r in MC}); mks = ['o', 's', '^', 'D', 'v', '<', '>', 'P', 'X', 'h', '*', 'd']
for i, fm in enumerate(fams):
    S = [r for r in MC if r['family'] == fm]
    axs[0].plot([float(r['dlogA_pred']) for r in S], [float(r['dlogA_meas']) for r in S], ls='none', marker=mks[i % len(mks)], mfc='white', mec='#333333', ms=3.6, mew=0.7, label=fm)
    axs[1].plot([float(r['dlogA_pred']) for r in S], [float(r['dpsnr_med']) for r in S], ls='none', marker=mks[i % len(mks)], mfc='white', mec='#333333', ms=3.6, mew=0.7)
lo = min(min(float(r['dlogA_pred']) for r in MC), min(float(r['dlogA_meas']) for r in MC)); hi = max(max(float(r['dlogA_pred']) for r in MC), max(float(r['dlogA_meas']) for r in MC))
axs[0].plot([lo, hi], [lo, hi], color='#888888', lw=0.6, ls=(0, (3, 2)))
axs[0].set_xlabel('Predicted change in log drawable splats'); axs[0].set_ylabel('Measured change in log drawable splats'); axs[0].set_title('(a) Same quantity: y = x shown', loc='left')
axs[1].axhline(0, color='#888888', lw=0.6); axs[1].axvline(0, color='#888888', lw=0.6)
axs[1].set_xlabel('Predicted change in log drawable splats'); axs[1].set_ylabel('Measured PSNR change (dB)'); axs[1].set_title('(b) Different units: sign agreement only', loc='left')
axs[0].legend(fontsize=6.8, loc='upper left', ncol=1, handletextpad=0.1)
save(fig, 'er_model', [MP], __file__, 'one point per model cell (contrast x batch x network), retrospective fit')
sg = [(np.sign(float(r['dlogA_pred'])) == np.sign(float(r['dpsnr_med']))) for r in MC]
LOG['model_cells'] = len(MC); LOG['model_sign_agree_vs_psnr'] = int(sum(sg))
LOG['model_spearman_pred_vs_dpsnr'] = round(float(ss.spearmanr([float(r['dlogA_pred']) for r in MC], [float(r['dpsnr_med']) for r in MC])[0]), 3)

# ---------------- laptop vs Thor ----------------
XP = E + 'results/laptop/CROSS_DEVICE_PAIRS.csv'; X = list(csv.DictReader(open(XP)))
fig, ax = plt.subplots(figsize=(COL, 2.3)); LP = []
for base, mk in (('od', 'o'), ('rac4-od-noenh', 'X'), ('od-opt', 'D')):
    for net in ('H20', 'B80'):
        cmL = collections.defaultdict(list); cmT = collections.defaultdict(list)
        for r in X:
            if r['base'] != base or r['net'] != net or r['batch'] in ('lcos', 'rlc'): continue
            (cmL if r['device'] == 'laptop' else cmT)[(r['scene'], r['trace'])].append(fnum(r['d_win05_psnr']))
        for k in cmL:
            if k in cmT:
                l, t_ = float(np.nanmedian(cmL[k])), float(np.nanmedian(cmT[k])); LP.append((base, net, k, l, t_))
                ax.plot(t_, l, ls='none', marker=mk, mfc='white' if net == 'H20' else '#333333', mec='#333333', ms=4, mew=0.8)
lim = [min(min(x[3], x[4]) for x in LP) - 0.3, max(max(x[3], x[4]) for x in LP) + 0.3]
ax.plot(lim, lim, color='#888888', lw=0.6, ls=(0, (3, 2))); ax.axhline(0, color='#bbbbbb', lw=0.5); ax.axvline(0, color='#bbbbbb', lw=0.5)
ax.set_xlabel('Thor: DPC $-$ baseline (dB)'); ax.set_ylabel('Laptop: DPC $-$ baseline (dB)')
ax.legend(handles=[Line2D([], [], ls='none', marker=m, mfc='white', mec='#333333', label=l) for m, l in (('o', 'vs OD'), ('X', 'vs PD-OD'), ('D', 'vs OD-Opt'))] +
          [Line2D([], [], ls='none', marker='o', mfc='#333333', mec='#333333', label='80 Mb/s (filled)')], fontsize=7.0, loc='upper left')
save(fig, 'er_laptop', [XP], __file__, 'condition medians on each device for the conditions both ran (time-averaged PSNR 0.5-10 s)')
LOG['laptop_points'] = len(LP)

# ---------------- ablations ----------------
AB = [('abl2', 'ac4-noprefix', 'whole-chunk commit'), ('abl', 'ac4-nohead', 'two-request start*'), ('abl', 'ac4-nowarm', 'no decoder warm-up*'),
      ('abl', 'ac4-nopace', 'no pacing*'), ('abl', 'ac4-lateslot', 'late slot*'), ('abl', 'ac4-cache', 'cache on*'),
      ('b3', 'ac4-s2048', 'sub-block 2048'), ('b3', 'ac4-s8192', 'sub-block 8192'), ('b3', 'ac4-s16384', 'sub-block 16384')]
fig, ax = plt.subplots(figsize=(COL, 2.1)); srcs = []; ABL = []
for j, (b, arm, lab) in enumerate(AB):
    rows, p = pairs(b, 'ac4', arm); srcs.append(p); cm, _ = cond_medians(rows, 'd_auc_psnr')
    for k, v in cm.items(): ax.plot(v, j + (hash(k) % 5 - 2) * 0.06, ls='none', marker=SC_MK[k[0]], mfc='white', mec=SC_COL[k[0]], ms=3.4, mew=0.8)
    med = float(np.median(list(cm.values()))); ax.plot([med, med], [j - 0.3, j + 0.3], color='black', lw=1.3)
    ABL.append(dict(batch=b, arm=arm, n_conditions=len(cm), n_pairs=len(rows), median=round(med, 3), worse=sum(v < 0 for v in cm.values())))
ax.set_yticks(range(len(AB))); ax.set_yticklabels([l for *_, l in AB], fontsize=7.0); ax.invert_yaxis(); ax.axvline(0, color='#888888', lw=0.6)
ax.set_xlabel('Variant $-$ DPC (dB), per condition'); ax.grid(axis='x', color='#dddddd', lw=0.4); ax.grid(axis='y', visible=False)
save(fig, 'er_ablation', srcs, __file__, 'condition medians of paired differences (variant minus DPC); 4 conditions x 3 reps; counts only',
     note='rows marked * from batch abl on the AC4 pre-fix build c11d0ec7 (both arms); others on AC4.1 d61af34e')
LOG['ablation'] = ABL
json_out = R + 'analysis/fig_dpc_core.log.json'
import json; json.dump(LOG, open(json_out, 'w'), indent=1, default=str)
print(json.dumps({k: v for k, v in LOG.items() if k != 'forest_excluded'}, default=str)[:3000]); print('excluded', LOG['forest_excluded'])
