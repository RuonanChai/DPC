#!/usr/bin/env python3
"""R16 Supplementary Fig. 10: the transfer-and-commit model against 48 contrast-network cells.
Input: audits/G_model/CELL_PREDICTIONS.csv (frozen). (a) dlogA_pred vs dlogA_meas (change in log drawable splats), equality line.
(b) dlogA_pred vs dpsnr_med (median change in time-averaged PSNR, dB); zero lines (sign quadrants), no equality line.
Fitting cells (analyst definition following audits/G_model/model.py: W_proc, c_start fitted on u1b; H on u1b+b2; mu on loopback):
batch in {u1b, b2} at H20, or network N0. Preceding-build cells: contrast 'ac4 - od' in batches abl and main (module c11d0ec7,
audit/R13_model_cells_rerun of R14). Usage: python3 fig_model.py OUTDIR"""
import sys, csv, json
sys.path.insert(0, sys.path[0]); from style import *
from scipy.stats import spearmanr
C = list(csv.DictReader(open('/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/audits/G_model/CELL_PREDICTIONS.csv')))
fit = lambda c: (c['batch'] in ('u1b', 'b2') and c['net'] == 'H20') or c['net'] == 'N0'
old = lambda c: c['contrast'] == 'ac4 - od' and c['batch'] in ('abl', 'main')
f = lambda c, k: float(c[k])
miss = lambda c: (f(c, 'dlogA_pred') > 0) != (f(c, 'dpsnr_med') > 0)
def stats(cs):
    x = [f(c, 'dlogA_pred') for c in cs]; y = [f(c, 'dpsnr_med') for c in cs]
    return dict(n=len(cs), right=sum((a > 0) == (b > 0) for a, b in zip(x, y)), spearman=round(spearmanr(x, y).correlation, 3))
S = dict(all=stats(C), non_fitting=stats([c for c in C if not fit(c)]), without_preceding=stats([c for c in C if not old(c)]))
assert S['all'] == dict(n=48, right=42, spearman=0.885) and S['non_fitting'] == dict(n=34, right=29, spearman=0.847) and S['without_preceding'] == dict(n=46, right=40, spearman=0.877), S
assert sum(map(fit, C)) == 14 and sum(map(old, C)) == 2
fig, (a, b) = plt.subplots(1, 2, figsize=(COL, 1.72), gridspec_kw=dict(wspace=0.42))
def draw(ax, xk, yk):
    for c in C:
        x, y = f(c, xk), f(c, yk); mk = 's' if fit(c) else 'o'
        ax.plot([x], [y], marker=mk, ls='none', ms=3.4, color=STRICT if fit(c) else GREY, mfc='white' if fit(c) else GREY, mew=0.8, zorder=3)
        if old(c): ax.plot([x], [y], marker='o', ls='none', ms=7.5, mfc='none', color='k', mew=0.7, zorder=2)
        if yk == 'dpsnr_med' and miss(c): ax.plot([x], [y], marker='o', ls='none', ms=5.6, mfc='none', color='#C00000', mew=0.9, zorder=4)
draw(a, 'dlogA_pred', 'dlogA_meas')
lo = min(min(f(c, 'dlogA_pred'), f(c, 'dlogA_meas')) for c in C) - 0.05; hi = max(max(f(c, 'dlogA_pred'), f(c, 'dlogA_meas')) for c in C) + 0.05
a.plot([lo, hi], [lo, hi], color=GREY, lw=0.6, ls=(0, (3, 2))); a.set_xlim(lo, hi); a.set_ylim(lo, hi)
a.set_xlabel('Predicted $\\Delta\\log$ splats'); a.set_ylabel('Measured $\\Delta\\log$ splats'); a.set_title('(a) Drawable splats', loc='left')
draw(b, 'dlogA_pred', 'dpsnr_med')
b.axhline(0, color=GREY, lw=0.6); b.axvline(0, color=GREY, lw=0.6)
b.set_xlabel('Predicted $\\Delta\\log$ splats'); b.set_ylabel('Measured $\\Delta$PSNR (dB)'); b.set_title('(b) Time-averaged PSNR', loc='left')
from matplotlib.lines import Line2D
h = [Line2D([], [], marker='s', ls='none', color=STRICT, mfc='white', mew=0.8, ms=3.4, label='used in fitting (14)'),
     Line2D([], [], marker='o', ls='none', color=GREY, ms=3.4, label='not used in fitting (34)'),
     Line2D([], [], marker='o', ls='none', mfc='none', color='k', mew=0.7, ms=7, label='preceding build (2)'),
     Line2D([], [], marker='o', ls='none', mfc='none', color='#C00000', mew=0.9, ms=5.6, label='wrong sign (6)')]
fig.legend(handles=h, loc='upper center', ncol=4, bbox_to_anchor=(0.5, -0.02), fontsize=6.0, handletextpad=0.2, columnspacing=0.6)
out = sys.argv[1] + '/supp_fig_model.pdf'; fig.savefig(out); print(out, sha(out), S)
json.dump(dict(stats=S, fitting=[f"{c['contrast']}|{c['batch']}|{c['net']}" for c in C if fit(c)], preceding=[f"{c['contrast']}|{c['batch']}|{c['net']}" for c in C if old(c)],
               wrong_sign=[f"{c['contrast']}|{c['batch']}|{c['net']}" for c in C if miss(c)]), open(sys.argv[1] + '/supp_fig_model.values.json', 'w'), indent=1)
