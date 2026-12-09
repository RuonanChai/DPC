#!/usr/bin/env python3
"""R16 Supplementary Fig. 8: strict lookahead, policy utility (a) and page utility (b).
(a) Strict lookahead minus Spark-OD, time-averaged PSNR [0.5,10] s, per campaign that ran both arms: median of condition medians with the
    two-stage condition-bootstrap 95% interval (values copied from TMM_EVIDENCE_REBUILD_20261130/data/strict_vs_od.csv, written by
    analysis/strict_vs_od.py) and the conditions in which strict lookahead is better.
(b) Diagnostic batch at 150 ms / 20 Mb/s: PSNR drop of the 5-s frame when one resident strict-lookahead page is hidden, against the share of
    pixels that change by more than one grey level (TMM_EVIDENCE_REBUILD_20261130/data/page_contribution_lookahead.csv). One marker per distinct
    case (scene, trajectory, chunk); the two repetitions of every case agree to 1e-4 dB, so 36 markers stand for 72 page instances. Exact zeros
    are drawn in separate zero strips (no log transform of zero); positive values keep their true log position. Coincident cases are counted.
Usage: python3 fig_lookahead.py OUTDIR"""
import sys, csv, collections, json
sys.path.insert(0, sys.path[0]); from style import *
import numpy as np
from matplotlib.lines import Line2D
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/TMM_EVIDENCE_REBUILD_20261130/data/'
OUT = sys.argv[1]
S = [r for r in csv.DictReader(open(E + 'strict_vs_od.csv')) if r['metric'] == 'd_auc_psnr']
LAB = {('u1', 'H20'): 'Baselines, 150 ms, 20 Mb/s', ('main', 'H20'): 'Earlier main, 150 ms, 20 Mb/s', ('b2', 'H20'): '20-s readiness, 150 ms, 20 Mb/s',
       ('b4', 'H5'): 'Low rate, 150 ms, 5 Mb/s', ('b4', 'VAR'): 'Variable, 60 ms, 5-30 Mb/s', ('iv', 'IVM'): 'Held out, 100 ms, 10 Mb/s', ('iv', 'IVV'): 'Held out, 120 ms, 6-28 Mb/s'}
ORDER = [('u1', 'H20'), ('main', 'H20'), ('b2', 'H20'), ('b4', 'H5'), ('b4', 'VAR'), ('iv', 'IVM'), ('iv', 'IVV')]
rows = {(r['batch'], r['net']): r for r in S}
assert set(rows) == set(ORDER)
P = list(csv.DictReader(open(E + 'page_contribution_lookahead.csv')))
cases = collections.defaultdict(list)
for r in P: cases[(r['scene'], r['trace'], r['chunk'])].append(r)
assert len(P) == 72 and len(cases) == 36 and all(len(v) == 2 for v in cases.values())
assert all(abs(float(v[0]['contribution_db']) - float(v[1]['contribution_db'])) < 1e-4 for v in cases.values())
fig = plt.figure(figsize=(FULL, 1.95))
gs = fig.add_gridspec(1, 2, width_ratios=[1.12, 1], wspace=0.55)
a = fig.add_subplot(gs[0])
y = np.arange(len(ORDER))[::-1]
for yi, k in zip(y, ORDER):
    r = rows[k]; m, lo, hi = float(r['median']), float(r['ci_lo']), float(r['ci_hi'])
    a.plot([lo, hi], [yi, yi], color=STRICT, lw=1.0); a.plot([m], [yi], marker='s', color=STRICT, ms=3.8)
    a.text(0.47, yi, f"{int(r['strict_better'])}/{r['n_conditions']}", va='center', ha='right', fontsize=6.4)
a.axvline(0, color=GREY, lw=0.6, ls=(0, (3, 2)))
a.set_yticks(y); a.set_yticklabels([LAB[k] for k in ORDER]); a.set_xlim(-1.25, 0.5); a.tick_params(axis='y', length=0)
a.text(0.47, len(ORDER) - 0.4, 'conditions\nstrict better', ha='right', va='bottom', fontsize=6.0)
a.set_xlabel('Strict lookahead minus Spark-OD,\ntime-averaged PSNR (dB)'); a.set_title('(a) Policy utility', loc='left')
# (b) main log-log area with zero strips on the left (x = 0) and at the bottom (y = 0)
sub = gs[1].subgridspec(2, 2, width_ratios=[0.11, 1], height_ratios=[1, 0.14], wspace=0.06, hspace=0.08)
b = fig.add_subplot(sub[0, 1]); bz = fig.add_subplot(sub[0, 0], sharey=b); zb = fig.add_subplot(sub[1, 1], sharex=b); zz = fig.add_subplot(sub[1, 0])
XL, YL = (8e-4, 100), (1e-5, 30)
pts = collections.Counter()
for k, v in cases.items():
    r = v[0]; x = float(r['pixels_changed_gt1']) * 100.0; yv = float(r['contribution_db'])
    ax = (b if x > 0 else bz) if yv > 0 else (zb if x > 0 else zz)
    pts[(ax is b, ax is bz, ax is zb, ax is zz, round(x, 6), round(yv, 6), r['scene'])] += 1
    ax.plot([x if x > 0 else 0.5], [yv if yv > 0 else 0.5], marker=SC_MK[r['scene']], ls='none', color=SC_COL[r['scene']], mfc='white' if yv < 0.05 else SC_COL[r['scene']], mew=0.8, ms=3.6, zorder=3)
mult = [(k, n) for k, n in pts.items() if n > 1]
corner = collections.Counter(v[0]['scene'] for v in cases.values() if float(v[0]['contribution_db']) == 0 and float(v[0]['pixels_changed_gt1']) == 0)
assert all(not (k[0] or k[1] or k[2]) for k, n in mult)   # coincident cases occur only at (0, 0)
zb.text(0.0012, 0.5, f"\u2190 {sum(corner.values())} cases at (0, 0): " + ', '.join(f"{n} {SCENE[s].split()[0]}" for s, n in sorted(corner.items(), key=lambda x: -x[1])), va='center', ha='left', fontsize=5.8)
for ax in (b, zb): ax.set_xscale('log'); ax.set_xlim(*XL)
for ax in (b, bz): ax.set_yscale('log'); ax.set_ylim(*YL)
for ax in (bz, zz): ax.set_xlim(0, 1); ax.set_xticks([0.5]); ax.set_xticklabels(['0'])
for ax in (zb, zz): ax.set_ylim(0, 1); ax.set_yticks([0.5]); ax.set_yticklabels(['0'])
b.axhline(0.05, color=GREY, lw=0.6, ls=(0, (3, 2))); b.axvline(0.1, color=GREY, lw=0.6, ls=(0, (1, 2))); zb.axvline(0.1, color=GREY, lw=0.6, ls=(0, (1, 2)))
bz.axhline(0.05, color=GREY, lw=0.6, ls=(0, (3, 2)))
plt.setp(b.get_xticklabels(), visible=False); plt.setp(b.get_yticklabels(), visible=False); plt.setp(bz.get_xticklabels(), visible=False)
b.set_xticks([1e-3, 1e-2, 1e-1, 1, 10, 100]); zb.set_xticks([1e-3, 1e-2, 1e-1, 1, 10, 100]); zb.set_xticklabels(['0.001', '0.01', '0.1', '1', '10', '100'])
bz.set_yticks([1e-5, 1e-3, 1e-1, 10]); bz.set_yticklabels(['$10^{-5}$', '0.001', '0.1', '10'])
for ax in (bz, zz): ax.spines['right'].set_visible(True); ax.spines['right'].set_linestyle((0, (2, 2)))
for ax in (zb, zz): ax.spines['top'].set_visible(True); ax.spines['top'].set_linestyle((0, (2, 2)))
zb.set_xlabel('Pixels changed by >1 grey level (%)'); bz.set_ylabel('PSNR drop (dB)')
b.set_title('(b) Page utility, 36 cases (72 page instances)', loc='left', x=-0.12)
cnt = collections.Counter(v[0]['category'] for v in cases.values())
b.text(0.03, 0.97, f"$\\geq$0.05 dB: {cnt['ge0.05dB']} cases", transform=b.transAxes, ha='left', va='top', fontsize=6.0)
b.text(0.97, 0.05, f"<0.05 dB, $\\geq$0.1%: {cnt['lt0.05dB_ge0.1pct_pixels']}", transform=b.transAxes, ha='right', va='bottom', fontsize=6.0)
b.text(0.03, 0.05, f"<0.1%: {cnt['lt0.1pct_pixels']}", transform=b.transAxes, ha='left', va='bottom', fontsize=6.0)
h = [Line2D([], [], marker=SC_MK[s], ls='none', color=SC_COL[s], ms=3.6, label=SCENE[s]) for s in ('coit', 'cozy', 'hobbiton', 'poland')]
b.legend(handles=h, loc='center left', bbox_to_anchor=(0.0, 0.42), fontsize=5.8, handletextpad=0.1, borderaxespad=0.2, ncol=1, labelspacing=0.25)
out = OUT + '/supp_fig_lookahead.pdf'; fig.savefig(out); print(out, sha(out))
zero = dict(contribution_zero=sum(1 for v in cases.values() if float(v[0]['contribution_db']) == 0), pixels_zero=sum(1 for v in cases.values() if float(v[0]['pixels_changed_gt1']) == 0),
            both_zero=sum(1 for v in cases.values() if float(v[0]['contribution_db']) == 0 and float(v[0]['pixels_changed_gt1']) == 0), negative=sum(1 for v in cases.values() if float(v[0]['contribution_db']) < 0))
json.dump(dict(counts_cases=dict(cnt), counts_instances={k: 2 * v for k, v in cnt.items()}, zeros=zero, multiplicities=[[list(map(str, k)), n] for k, n in mult],
               strict_rows={f'{k[0]}/{k[1]}': rows[k] for k in ORDER}), open(OUT + '/supp_fig_lookahead.values.json', 'w'), indent=1)
print(zero, mult)
