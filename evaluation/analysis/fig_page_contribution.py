"""Resident-page contribution at the 5 s frame (diagnostic batch b1: Thor, 150 ms / 20 Mb/s, 4 scenes x 3 trajectories
x 2 repetitions, arms od / strict / ac4-dev). Source: professors/PAGE_USEFULNESS.csv (written by professors/page_usefulness.py
from runs/b1/*/R.json and the RGBA captures) and runs/b1/*/R.json counters.

Each resident GPU page was hidden in turn (alpha mask, no parent fallback) and the masked 5 s frame was scored against the
converged reference. contribution_db = PSNR(full) - PSNR(page hidden); pixels_changed_gt1 = fraction of pixels whose mean
absolute RGB change exceeds one grey level. Threshold 0.05 dB is the preregistered usefulness rule (prereg/PREREG_PROF.json).
This is attribution of the frame to resident pages, not the counterfactual of not prefetching.
Outputs: figures/er_page_contribution.pdf, data/page_contribution_lookahead.csv, data/page_contribution_crosstab.csv,
data/b1_strict_competition.csv.
"""
import sys, csv, json, glob, os, collections, numpy as np
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/TMM_EVIDENCE_REBUILD_20261130/analysis')
from erlib import *

SRC = E + 'professors/PAGE_USEFULNESS.csv'
A = [r for r in csv.DictReader(open(SRC)) if r['status'] == 'OK']
for r in A:
    r['c'] = float(r['contribution_db']); r['px'] = float(r['pixels_changed_gt1']); r['la'] = r['lookahead'] == 'True'
L = [r for r in A if r['arm'] == 'strict' and r['la']]
OD = [r for r in A if r['arm'] == 'od']
SN = [r for r in A if r['arm'] == 'strict' and not r['la']]
# cross-tab of the two criteria (lookahead instances)
ct = collections.Counter((r['c'] >= 0.05, r['px'] >= 0.001) for r in L)
tab = [dict(group=g, n=len(S), ge005_ge01pct=sum(1 for r in S if r['c'] >= 0.05 and r['px'] >= 0.001),
            ge005_lt01pct=sum(1 for r in S if r['c'] >= 0.05 and r['px'] < 0.001),
            lt005_ge01pct=sum(1 for r in S if r['c'] < 0.05 and r['px'] >= 0.001),
            lt005_lt01pct=sum(1 for r in S if r['c'] < 0.05 and r['px'] < 0.001),
            exactly_zero_pixels=sum(1 for r in S if r['px'] == 0), contribution_lt0=sum(1 for r in S if r['c'] < 0),
            contribution_eq0=sum(1 for r in S if r['c'] == 0))
       for g, S in (('strict lookahead pages', L), ('strict demanded pages', SN), ('Spark-OD demanded pages', OD))]
with open(DATA + 'page_contribution_crosstab.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, tab[0].keys()); w.writeheader(); w.writerows(tab)
# repetition structure
case = collections.defaultdict(dict)
for r in L: case[(r['scene'], r['trace'], r['chunk'])][r['rep']] = (round(r['c'], 4), round(r['px'], 6))
ident = sum(1 for v in case.values() if len(v) == 2 and v['1'] == v['2'])
with open(DATA + 'page_contribution_lookahead.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['scene', 'trace', 'chunk', 'rep', 'page', 'drawn_splats', 'contribution_db', 'pixels_changed_gt1', 'category'])
    for r in sorted(L, key=lambda r: (r['scene'], r['trace'], int(r['chunk']), r['rep'])):
        cat = 'ge0.05dB' if r['c'] >= 0.05 else ('lt0.1pct_pixels' if r['px'] < 0.001 else 'lt0.05dB_ge0.1pct_pixels')
        w.writerow([r['scene'], r['trace'], r['chunk'], r['rep'], r['page'], r['drawn'], r['c'], r['px'], cat])
# competition counters and 5 s outcome in the same b1 pairs
comp = []
for p in sorted(glob.glob(E + 'runs/b1/*strict/R.json')):
    d = os.path.dirname(p); D = json.load(open(d + '/DONE.json')); s = (json.load(open(p)).get('sdl') or {})
    od = [r for r in A if r['arm'] == 'od' and r['scene'] == D['scene'] and r['trace'] == D['trace'] and r['rep'] == str(D['rep'])]
    st = [r for r in A if r['arm'] == 'strict' and r['scene'] == D['scene'] and r['trace'] == D['trace'] and r['rep'] == str(D['rep'])]
    comp.append(dict(scene=D['scene'], trace=D['trace'], rep=D['rep'], lookahead_enqueued=s.get('lookahead_enqueued'),
                     lookahead_later_demanded=s.get('lookahead_later_demanded'), la_completed=s.get('la_http_completed_count'),
                     la_bytes=s.get('la_http_completed_bytes'), gate_open_calls=s.get('gate_open_calls'),
                     foreground_blocked_calls=s.get('foreground_blocked_calls'),
                     psnr5_strict=float(st[0]['psnr_base']) if st else np.nan, psnr5_od=float(od[0]['psnr_base']) if od else np.nan))
for c in comp: c['d_psnr5'] = c['psnr5_strict'] - c['psnr5_od']
with open(DATA + 'b1_strict_competition.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, comp[0].keys()); w.writeheader(); w.writerows(comp)

fig, ax = plt.subplots(1, 3, figsize=(FULL, 2.15), gridspec_kw=dict(width_ratios=[1.3, 1, 1], wspace=0.36))
a = ax[0]
for (sc, tr, ch), v in case.items():
    c, px = v['1']; dup = len(v) == 2 and v['1'] == v['2']
    a.plot(max(px * 100, 1e-3), max(c, 1e-3), ls='none', marker=SC_MK[sc], mfc=SC_COL[sc] if dup else 'white', mec=SC_COL[sc], ms=4.2, mew=0.8)
a.set_xscale('log'); a.set_yscale('log'); a.axvline(0.1, color='#666666', lw=0.7, ls=(0, (3, 2))); a.axhline(0.05, color='#666666', lw=0.7, ls=(0, (3, 2)))
a.set_xlabel('Pixels changed by > 1 grey level (%)'); a.set_ylabel('PSNR loss when hidden (dB)')
a.set_title('(a) 36 lookahead cases, 72 instances', loc='left')
a.text(0.03, 0.2, 'exact zeros drawn\nat $10^{-3}$', transform=a.transAxes, fontsize=7.0, color='#444444')
a.text(0.97, 0.05, f"{tab[0]['ge005_ge01pct']} inst. $\\geq$0.05 dB\n{tab[0]['lt005_ge01pct']} inst. <0.05 dB, $\\geq$0.1%\n{tab[0]['lt005_lt01pct']} inst. <0.1% pixels",
       transform=a.transAxes, ha='right', va='bottom', fontsize=7.0)
from matplotlib.lines import Line2D
a.legend(handles=[Line2D([], [], ls='none', marker=SC_MK[s], mfc=SC_COL[s], mec=SC_COL[s], label=SCENE[s].split()[0]) for s in SC_MK],
         loc='upper left', fontsize=7.0, ncol=2, handletextpad=0.2, columnspacing=0.6)
b = ax[1]
for S, lab, kw in ((L, 'Strict lookahead (72)', dict(color=FAM['strict'][1], ls='--')), (SN, 'Strict demanded (68)', dict(color=FAM['strict'][1], ls=':')),
                   (OD, 'OD demanded (137)', dict(color='black', ls='-'))):
    ecdf(b, [max(r['c'], 1e-3) for r in S], label=lab, lw=1.2, **kw)
b.set_xscale('log'); b.axvline(0.05, color='#666666', lw=0.7, ls=(0, (3, 2))); b.set_xlabel('PSNR loss when hidden (dB)'); b.set_ylabel('Fraction of page instances')
b.legend(loc='upper center', bbox_to_anchor=(0.5, -0.27), fontsize=7.0); b.set_title('(b) Lookahead vs demanded pages', loc='left')
c = ax[2]
for k in comp:
    c.plot(k['foreground_blocked_calls'], k['d_psnr5'], ls='none', marker=SC_MK[k['scene']], mfc='white', mec=SC_COL[k['scene']], ms=4, mew=0.9)
c.axhline(0, color='#888888', lw=0.6); c.set_xlabel('Foreground calls blocked per run'); c.set_ylabel('5 s PSNR, Strict $-$ OD (dB)')
c.set_title('(c) Same b1 pairs: blocking vs outcome', loc='left')
save(fig, 'er_page_contribution', [SRC] + sorted(glob.glob(E + 'runs/b1/*strict/R.json'))[:1], __file__,
     'per-instance attribution; 2x2 cross-tab of 0.05 dB and 0.1% pixel criteria; per-pair 5 s PSNR difference in the same batch',
     note='R.json sources: all 24 runs/b1/*strict/R.json (first listed)')
print(tab); print('cases', len(case), 'identical reps', ident)
print('competition runs', len(comp), 'blocked range', min(k['foreground_blocked_calls'] for k in comp), max(k['foreground_blocked_calls'] for k in comp),
      'median d_psnr5', round(float(np.median([k['d_psnr5'] for k in comp])), 3), 'n neg', sum(k['d_psnr5'] < 0 for k in comp))
import scipy.stats as ss
print('Spearman blocked vs dPSNR5', round(ss.spearmanr([k['foreground_blocked_calls'] for k in comp], [k['d_psnr5'] for k in comp])[0], 3))
print('px of the 20 (pct):', sorted(round(r['px'] * 100, 4) for r in L if r['px'] < 0.001))
print('gate_open_calls range', min(k['gate_open_calls'] or 0 for k in comp), max(k['gate_open_calls'] or 0 for k in comp))
