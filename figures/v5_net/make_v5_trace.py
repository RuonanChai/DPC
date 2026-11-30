"""v4 trace-based figures from frozen raw logs (campaign u1b, 150 ms / 20 Mb/s):
fig_bytes: median cumulative payload received vs committed over 0-5 s (OD, DPC) and CDF of the first child request;
fig_waterfall: request waterfall of one pair chosen by a fixed rule (condition with the lower-middle median gain, repetition 1)."""
import json, csv, glob, os, sys, collections, numpy as np
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/figures/v5_net'); sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/audits/G_model')
from netstyle import plt, E, OUT, FAM, style, COL, FULL, ecdf, cond_gains, box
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
fig, axs = plt.subplots(1, 3, figsize=(FULL, 1.75), gridspec_kw={'width_ratios': [1, 1, 1.05]})
t = GRID / 1000
for ax, arm, title in ((axs[0], 'od', '(a) OD'), (axs[1], 'ac4', '(b) DPC')):
    lab, col, ls, mk = FAM[arm]; R = np.array([x[0] for x in TR[arm]]); C = np.array([x[1] for x in TR[arm]])
    mr, mc = np.median(R, 0), np.median(C, 0)
    ax.plot(t, mr, color=col, lw=1.2, label='Payload received'); ax.plot(t, mc, color=col, lw=1.2, ls='--', label='Payload committed')
    ax.fill_between(t, mc, mr, color=col, alpha=0.2, lw=0, label='Received, not yet committed')
    ax.set_title(title, loc='left'); ax.set_xlabel('Time (s)'); ax.set_xlim(0, 5); ax.set_ylim(0, 12); box(ax)
axs[0].set_ylabel('Cumulative payload (MB)'); axs[0].legend(loc='upper left', fontsize=6.3)
for arm in ('od', 'rac4-od-noenh', 'rac4-od', 'ac4'):
    lab, col, ls, mk = FAM[arm]
    v = [float(r['t_first_child_req']) / 1000 for r in TM if r['arm'] == arm and r['t_first_child_req'] not in ('', 'nan')]
    ecdf(axs[2], v, color=col, ls=ls, lw=1.7 if arm == 'ac4' else 1.2, label=f'{lab} ({len(v)})')
axs[2].set_title('(c) First child request', loc='left'); axs[2].set_xlabel('Time (s)'); axs[2].set_ylabel('CDF'); box(axs[2]); axs[2].legend(loc='lower right', fontsize=6.3); axs[2].set_xlim(0, 2.6)
fig.tight_layout(w_pad=1.2); fig.savefig(OUT + 'fig_bytes.pdf'); plt.close(fig)

# ---------------- waterfall of one pair (fixed selection rule) ----------------
T = [r for r in csv.DictReader(open(E + 'results/PAIRS_u1b_od_vs_ac4.csv'))]
C = collections.defaultdict(list)
for r in T: C[(r['scene'], r['trace'])].append((float(r['d_auc_psnr']), r['pair']))
cs = sorted((np.median([x[0] for x in v]), k) for k, v in C.items()); med, key = cs[(len(cs) - 1) // 2]
pair = sorted(C[key], key=lambda x: x[1])[0][1]
fig, axs = plt.subplots(2, 1, figsize=(COL, 2.45), sharex=True)
for ax, arm, title in ((axs[0], 'od', 'OD'), (axs[1], 'ac4', 'DPC')):
    d = f'{E}runs/u1b/{pair}-{arm}'; D, r, n = load(d); tw = r['t0_wall']
    L = sorted([x for x in n['log'] if x['t_req'] - tw <= 3000], key=lambda x: x['t_req'])
    for i, x in enumerate(L):
        a, f, e = (x['t_req'] - tw) / 1000, ((x['first'] or x['t_req']) - tw) / 1000, ((x['end'] or x['t_req']) - tw) / 1000
        ax.plot([a, f], [i, i], color='#bdbdbd', lw=2.4, solid_capstyle='butt'); ax.plot([f, min(e, 3)], [i, i], color=FAM[arm][1] if not x['aborted'] else '#e6e6e6', lw=2.4, solid_capstyle='butt')
    up = sorted(e[3] / 1000 for e in (r.get('O') or {}).get('up') or [] if 0 <= e[3] <= 3000)
    ax.plot(up, [-1.6] * len(up), '|', color='#111111', ms=5, mew=0.8)
    fv = next((f[0] for f in r['frames'] if f[3] > 0), None)
    if fv is not None: ax.axvline(fv / 1000, color='#111111', lw=0.8, ls='--'); ax.text(fv / 1000 + 0.03, len(L) - 0.5, 'first image', fontsize=6.3, color='#111111', va='top')
    ax.set_ylim(-2.6, len(L) + 0.2); ax.set_yticks([-1.6]); ax.set_yticklabels(['commits']); ax.set_ylabel(f'{title}\nrequests', fontsize=7); ax.grid(axis='y', visible=False); box(ax)
axs[1].set_xlabel('Time (s)'); axs[1].set_xlim(0, 3)
axs[0].plot([], [], color='#bdbdbd', lw=2.4, label='Waiting for first byte'); axs[0].plot([], [], color='#000000', lw=2.4, label='Receiving (OD)'); axs[0].plot([], [], color=FAM['ac4'][1], lw=2.4, label='Receiving (DPC)'); axs[0].plot([], [], '|', color='#111111', ms=5, label='Commit')
axs[0].legend(loc='lower left', bbox_to_anchor=(-0.02, 1.0), ncol=2, fontsize=6.3)
fig.tight_layout(h_pad=0.4); fig.savefig(OUT + 'fig_waterfall.pdf'); plt.close(fig)
json.dump(dict(rule='u1b condition with lower-middle median gain (DPC-OD), repetition 1', condition=list(key), median_gain=round(float(med), 3), pair=pair), open(OUT + 'fig_waterfall_selection.json', 'w'), indent=1)
print('ok', key, pair, {a: len(v) for a, v in TR.items()})
