"""v6 layout of Fig. 1 (fig_bytes) and Fig. 2 (fig_waterfall) from the frozen raw logs of campaign u1b (150 ms / 20 Mb/s).
GRID, load() and series() are copied verbatim from figures/v5_net/make_v5_trace.py; the waterfall pair is chosen by the same
fixed rule. Layout only: shared y scale for (a) and (b), legends inside empty regions, compact waterfall panels, larger type."""
import json, csv, glob, os, sys, collections, hashlib, numpy as np
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/figures/v6_net'); sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/audits/G_model')
from netstyle_v6 import plt, E, OUT, FAM, style, COL, FULL, ecdf, box, save
import extract as X
GRID = np.arange(0, 5001, 25.0)

def load(d):
    D = json.load(open(d + '/DONE.json')); r = json.load(open(d + '/R.json')); n = json.load(open(d + '/net.json'))
    return D, r, n

def series(d):
    D, r, n = load(d); tw = r['t0_wall']; scene = D['scene']; asset = D['asset_dir']; native = asset in X.NATIVE
    base, OFF, BY = X.hdr(asset, scene); nch = len(OFF)
    log = {x['id']: x for x in n['log']}
    def enh(x):
        if native: return False
        c = int(np.searchsorted(OFF, x['start'], side='right') - 1); return 0 <= c < nch and x['start'] >= OFF[c] + BY[c]
    bad = {i for i, x in log.items() if x['aborted'] or enh(x)}
    b = np.array([(t - tw, k) for t, i, k in n['bytes'] if i not in bad]) if n['bytes'] else np.zeros((0, 2))
    b = b[np.argsort(b[:, 0])]; cum = np.cumsum(b[:, 1])
    rx = np.interp(GRID, b[:, 0], cum, left=0) if len(b) else np.zeros(len(GRID)); rx = np.maximum(0, rx - base)
    units = {}
    for e in (r.get('O') or {}).get('up') or []:
        c, o, ns, tc = int(e[0]), int(e[1]), int(e[2]), e[3]
        if c >= 0 and (c, o) not in units: units[(c, o)] = (ns, tc)
    staged = (not native) and D['arm'] in ('rac4-od', 'rac4-od-noenh')
    com = []
    if native or staged:
        g = {}
        for (c, o), (ns, tc) in units.items(): g[c] = max(g.get(c, -1), tc)
        com = [(tc, BY[c]) for c, tc in g.items() if c < nch]
    else:
        nspl = {}
        for (c, o), (ns, tc) in units.items(): nspl[c] = max(nspl.get(c, 0), o + ns)
        for (c, o), (ns, tc) in units.items():
            if c >= nch: continue
            Nc = 65536 if c < nch - 1 else max(nspl.get(c, 65536), 1); com.append((tc, BY[c] * ns / Nc))
    com = sorted(com); ct = np.array([x[0] for x in com]); cb = np.cumsum([x[1] for x in com])
    cm = np.interp(GRID, ct, cb, left=0) if len(ct) else np.zeros(len(GRID)); cm = np.minimum(cm, rx)
    return D, rx / 1e6, cm / 1e6


TR = collections.defaultdict(list)
for d in sorted(glob.glob(E + 'runs/u1b/*')):
    if not os.path.exists(d + '/DONE.json'): continue
    D, rx, cm = series(d)
    if D['arm'] in ('od', 'ac4'): TR[D['arm']].append((rx, cm))
TM = [r for r in csv.DictReader(open(E + 'audits/G_model/TRIAL_MEASURES.csv')) if r['batch'] == 'u1b']
fig = plt.figure(figsize=(FULL, 1.4)); gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.05], wspace=0.25, left=0.06, right=0.995, top=0.86, bottom=0.27)
axs = [fig.add_subplot(gs[0, 0])]; axs += [fig.add_subplot(gs[0, 1], sharey=axs[0]), fig.add_subplot(gs[0, 2])]
t = GRID / 1000; D1 = {}
for ax, arm, title in ((axs[0], 'od', '(a) Spark-OD'), (axs[1], 'ac4', '(b) DPC')):
    lab, col, ls, mk = FAM[arm]; R = np.array([x[0] for x in TR[arm]]); C = np.array([x[1] for x in TR[arm]])
    mr, mc = np.median(R, 0), np.median(C, 0); D1[arm] = dict(n=len(R), received=[round(float(v), 4) for v in mr], committed=[round(float(v), 4) for v in mc])
    ax.plot(t, mr, color=col, lw=1.3, label='Received'); ax.plot(t, mc, color=col, lw=1.3, ls='--', label='Committed')
    ax.fill_between(t, mc, mr, color=col, alpha=0.2, lw=0, label='Received, not yet committed')
    ax.set_title(title, loc='left'); ax.set_xlabel('Time (s)'); ax.set_xlim(0, 5); ax.set_ylim(0, 15); box(ax)
axs[0].set_ylabel('Payload (MB)'); axs[0].legend(loc='upper left', fontsize=7.0, handlelength=1.4, labelspacing=0.15, borderaxespad=0.15, frameon=False)
for arm in ('od', 'rac4-od-noenh', 'rac4-od', 'ac4'):
    lab, col, ls, mk = FAM[arm]
    v = [float(r['t_first_child_req']) / 1000 for r in TM if r['arm'] == arm and r['t_first_child_req'] not in ('', 'nan')]
    ecdf(axs[2], v, color=col, ls=ls, lw=1.8 if arm == 'ac4' else 1.2, label=lab); D1['fcr:' + arm] = sorted(v); assert len(v) == 32
axs[2].set_title('(c) First child request', loc='left'); axs[2].set_xlabel('Time (s)'); axs[2].set_ylabel('CDF of trials'); box(axs[2])
axs[2].legend(loc='center right', fontsize=7.0, handlelength=1.4, labelspacing=0.15, borderaxespad=0.15, frameon=False); axs[2].set_xlim(0, 2.6); axs[2].set_ylim(0, 1.03)
SIDE1 = save(fig, 'fig_bytes', data=D1); json.dump(D1, open(OUT + 'fig_bytes.values.json', 'w')); plt.close(fig)

# ---------------- waterfall of one pair (fixed selection rule, unchanged) ----------------
T = [r for r in csv.DictReader(open(E + 'results/PAIRS_u1b_od_vs_ac4.csv'))]
C = collections.defaultdict(list)
for r in T: C[(r['scene'], r['trace'])].append((float(r['d_auc_psnr']), r['pair']))
cs = sorted((np.median([x[0] for x in v]), k) for k, v in C.items()); med, key = cs[(len(cs) - 1) // 2]
pair = sorted(C[key], key=lambda x: x[1])[0][1]
fig = plt.figure(figsize=(COL, 1.9)); gs = fig.add_gridspec(2, 1, hspace=0.08, left=0.215, right=0.985, top=0.99, bottom=0.18)
axs = [fig.add_subplot(gs[0])]; axs.append(fig.add_subplot(gs[1], sharex=axs[0])); D2 = {}
for ax, arm, title in ((axs[0], 'od', 'Spark-OD'), (axs[1], 'ac4', 'DPC')):
    d = f'{E}runs/u1b/{pair}-{arm}'; D, r, n = load(d); tw = r['t0_wall']
    L = sorted([x for x in n['log'] if x['t_req'] - tw <= 3000], key=lambda x: x['t_req']); rows = []
    for i, x in enumerate(L):
        a, f, e = (x['t_req'] - tw) / 1000, ((x['first'] or x['t_req']) - tw) / 1000, ((x['end'] or x['t_req']) - tw) / 1000
        ax.plot([a, f], [i, i], color='#bdbdbd', lw=2.2, solid_capstyle='butt'); ax.plot([f, min(e, 3)], [i, i], color=FAM[arm][1] if not x['aborted'] else '#e6e6e6', lw=2.2, solid_capstyle='butt')
        rows.append([round(a, 4), round(f, 4), round(e, 4), bool(x['aborted'])])
    up = sorted(e[3] / 1000 for e in (r.get('O') or {}).get('up') or [] if 0 <= e[3] <= 3000)
    ax.plot(up, [-1.7] * len(up), '|', color='#111111', ms=5.5, mew=0.8)
    fv = next((f[0] for f in r['frames'] if f[3] > 0), None)
    if fv is not None: ax.axvline(fv / 1000, color='#111111', lw=0.8, ls='--'); ax.text(fv / 1000 + 0.04, len(L) - 0.2, 'first image', fontsize=7.2, color='#111111', va='top')
    D2[arm] = dict(n_requests=len(L), n_commits=len(up), requests=rows, commits=[round(u, 4) for u in up], first_image=fv)
    ax.set_ylim(-2.7, len(L) + 0.3); ax.set_yticks([-1.7]); ax.set_yticklabels(['commits']); ax.grid(axis='y', visible=False); box(ax)
    ax.set_ylabel(f'{title}\nrequests', labelpad=2)
plt.setp(axs[0].get_xticklabels(), visible=False)
axs[1].set_xlabel('Time (s)'); axs[1].set_xlim(0, 3)
from matplotlib.legend_handler import HandlerTuple
hw = axs[0].plot([], [], color='#bdbdbd', lw=2.2)[0]; ho = axs[0].plot([], [], color=FAM['od'][1], lw=2.2)[0]; hd = axs[0].plot([], [], color=FAM['ac4'][1], lw=2.2)[0]
hc = axs[0].plot([], [], '|', color='#111111', ms=5.5, mew=0.8)[0]
axs[0].legend([hw, (ho, hd), hc], ['Waiting for first byte', 'Receiving (OD, DPC)', 'Commit'], handler_map={tuple: HandlerTuple(ndivide=None, pad=0.3)},
              loc='upper left', fontsize=7.0, labelspacing=0.12, borderaxespad=0.15, frameon=False, handlelength=2.0)
SIDE2 = save(fig, 'fig_waterfall', data=D2); json.dump(D2, open(OUT + 'fig_waterfall.values.json', 'w'))
json.dump(dict(rule='u1b condition with lower-middle median gain (DPC-OD), repetition 1', condition=list(key), median_gain=round(float(med), 3), pair=pair), open(OUT + 'fig_waterfall_selection.json', 'w'), indent=1)
plt.close(fig)
print({a: (D2[a]['n_requests'], D2[a]['n_commits']) for a in D2}); print(json.dumps({k: {kk: v[kk] for kk in ('min_font_pt', 'text_overlaps', 'legend_over_data')} for k, v in (('fig1', SIDE1), ('fig2', SIDE2))}), key, pair)
