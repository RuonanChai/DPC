"""Shared plotting style (v5), modeled on recent SIGCOMM/NSDI evaluation figures: sans-serif text, full axes box with inward
ticks, dashed horizontal grid, every scheme on the same axes, fixed per-scheme color + marker + line style (+ hatch for the
repacked asset) so identity survives grayscale. Categorical palette validated with the dataviz validator (Okabe-Ito based);
OD and OD-Opt are neutral references in black and gray."""
import csv, collections, numpy as np, matplotlib
matplotlib.use('pdf')
import matplotlib.pyplot as plt
plt.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Nimbus Sans', 'Liberation Sans', 'DejaVu Sans'], 'mathtext.fontset': 'dejavusans',
    'font.size': 7.5, 'axes.labelsize': 7.5, 'axes.titlesize': 7.5, 'xtick.labelsize': 7, 'ytick.labelsize': 7, 'legend.fontsize': 6.6,
    'axes.linewidth': 0.8, 'xtick.direction': 'in', 'ytick.direction': 'in', 'xtick.top': True, 'ytick.right': True,
    'xtick.major.size': 3, 'ytick.major.size': 3, 'xtick.major.width': 0.7, 'ytick.major.width': 0.7,
    'axes.grid': True, 'axes.grid.axis': 'y', 'grid.color': '#c8c8c8', 'grid.linestyle': (0, (3, 3)), 'grid.linewidth': 0.5,
    'lines.linewidth': 1.3, 'lines.markersize': 3.6, 'legend.frameon': False, 'legend.handlelength': 2.2, 'legend.columnspacing': 1.0,
    'hatch.linewidth': 0.6, 'pdf.fonttype': 42, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.01})
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
OUT = E + 'figures/v5_net/'
# family key -> (label, color, linestyle, marker)
FAM = {'od': ('OD', '#000000', '-', 'o'), 'od-opt': ('OD-Opt', '#777777', '-.', 'D'), 'strict': ('LA-Strict', '#0072B2', '--', 's'),
       'partial': ('LA-Partial', '#56B4E9', ':', 'v'), 'progs-adapt': ('PRoGS-style', '#009E73', '--', '<'), 'sgss-dep': ('SGSS-C', '#E69F00', '-.', '>'),
       'sgss-res': ('SGSS-R', '#CC79A7', ':', 'P'), 'rac4-od-noenh': ('PD-OD', '#6A3D9A', '--', 'X'), 'rac4-od': ('PD-OD+E', '#A6761D', ':', 'h'),
       'ac4': ('DPC', '#D55E00', '-', '^')}
def fam(arm): return arm[5:] if arm.startswith('rac4-') and arm[5:] in ('strict', 'partial', 'progs-adapt', 'sgss-dep', 'sgss-res') else arm
def style(arm):
    lab, col, ls, mk = FAM[fam(arm)]; rep = arm.startswith('rac4-')
    return dict(label=lab, color=col, ls=ls, marker=mk, mfc='white' if rep and fam(arm) != arm else col, lw=1.7 if arm == 'ac4' else 1.1)
HATCH_REP = '//////'
COL = 3.45; FULL = 7.16

def cond_gains(batch, base, test='ac4', metric='d_auc_psnr', nets=None):
    C = collections.defaultdict(list)
    for r in csv.DictReader(open(f'{E}results/PAIRS_{batch}_{base}_vs_{test}.csv')):
        if nets and r['net'] not in nets: continue
        try: C[(r['scene'], r['trace'], r['net'])].append(float(r[metric]))
        except ValueError: pass
    return np.array([np.median(v) for v in C.values()])

def ecdf(ax, x, **kw):
    x = np.sort(np.asarray(x)); y = np.arange(1, len(x) + 1) / len(x)
    ax.step(np.r_[x[0], x], np.r_[0, y], where='post', **kw)

def box(ax):
    for s in ax.spines.values(): s.set_visible(True)
