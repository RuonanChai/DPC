"""Shared helpers for the r12 Extended Report / Supplementary figures.

Style: copied from figures/v5_net/netstyle.py (same Okabe-Ito based palette, markers and line styles as the frozen
main-text figures, validated earlier with the dataviz validator), so every scheme keeps its identity across documents
and in grayscale. Data are read only from frozen files under DLS_V5/ATLAS_20261125 and written only under the
revision directory. Statistics follow MDV-ATLAS-1: paired differences, condition = scene x trace x net, median of
condition medians; two-stage condition bootstrap (4000 draws, seed 20261125) where a new interval is computed.
"""
import csv, collections, json, hashlib, os, sys
import numpy as np, matplotlib
matplotlib.use('pdf')
import matplotlib.pyplot as plt

E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
R = E + 'TMM_EVIDENCE_REBUILD_20261130/'
FIG = R + 'figures/'
DATA = R + 'data/'
os.makedirs(FIG, exist_ok=True); os.makedirs(DATA, exist_ok=True)

plt.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Nimbus Sans', 'Liberation Sans', 'DejaVu Sans'],
    'mathtext.fontset': 'dejavusans', 'font.size': 8, 'axes.labelsize': 8, 'axes.titlesize': 8,
    'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'legend.fontsize': 7.2,
    'axes.linewidth': 0.8, 'xtick.direction': 'in', 'ytick.direction': 'in', 'xtick.top': True, 'ytick.right': True,
    'xtick.major.size': 3, 'ytick.major.size': 3, 'xtick.major.width': 0.7, 'ytick.major.width': 0.7,
    'axes.grid': True, 'axes.grid.axis': 'y', 'grid.color': '#c8c8c8', 'grid.linestyle': (0, (3, 3)), 'grid.linewidth': 0.5,
    'lines.linewidth': 1.3, 'lines.markersize': 3.6, 'legend.frameon': False, 'legend.handlelength': 2.0,
    'legend.columnspacing': 1.0, 'hatch.linewidth': 0.6, 'pdf.fonttype': 42, 'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.02, 'axes.titlepad': 3})

FAM = {'od': ('OD', '#000000', '-', 'o'), 'od-opt': ('OD-Opt', '#777777', '-.', 'D'),
       'strict': ('LA-Strict', '#0072B2', '--', 's'), 'partial': ('LA-Partial', '#56B4E9', ':', 'v'),
       'progs-adapt': ('PRoGS-style', '#009E73', '--', '<'), 'sgss-dep': ('SGSS-C', '#E69F00', '-.', '>'),
       'sgss-res': ('SGSS-R', '#CC79A7', ':', 'P'), 'rac4-od-noenh': ('PD-OD', '#6A3D9A', '--', 'X'),
       'rac4-od': ('PD-OD+E', '#A6761D', ':', 'h'), 'ac4': ('DPC', '#D55E00', '-', '^'),
       'od16k-ns': ('OD-16k', '#555555', '--', 'd'), 'od-ns': ('OD-ns', '#999999', ':', '.')}
SCENE = {'coit': 'Coit Tower', 'cozy': 'Cozy Spaceship', 'hobbiton': 'Hobbiton', 'poland': 'Poland'}
SC_MK = {'coit': 'o', 'cozy': 's', 'hobbiton': '^', 'poland': 'D'}
SC_COL = {'coit': '#0072B2', 'cozy': '#D55E00', 'hobbiton': '#009E73', 'poland': '#CC79A7'}
COL = 3.45; FULL = 7.16


def fam(arm):
    return arm[5:] if arm.startswith('rac4-') and arm[5:] in ('strict', 'partial', 'progs-adapt', 'sgss-dep', 'sgss-res') else arm


def style(arm):
    lab, col, ls, mk = FAM[fam(arm)]; rep = arm.startswith('rac4-')
    if rep and fam(arm) != arm: lab = lab + ' (PD)'
    return dict(label=lab, color=col, ls=ls, marker=mk, mfc='white' if rep and fam(arm) != arm else col,
                lw=1.7 if arm == 'ac4' else 1.1)


def pairs(batch, base, test, nets=None):
    p = f'{E}results/PAIRS_{batch}_{base}_vs_{test}.csv'
    rows = [r for r in csv.DictReader(open(p)) if not nets or r['net'] in nets]
    return rows, p


def fnum(x):
    try:
        v = float(x); return v if np.isfinite(v) else np.nan
    except (TypeError, ValueError):
        return np.nan


def cond_medians(rows, metric):
    C = collections.defaultdict(list)
    for r in rows:
        v = fnum(r.get(metric))
        if not np.isnan(v): C[(r['scene'], r['trace'], r['net'])].append(v)
    return {k: float(np.median(v)) for k, v in C.items()}, C


def boot_ci(groups, draws=4000, seed=20261125):
    """Two-stage condition bootstrap of the median of condition medians (as analysis/pairs.py)."""
    vs = [np.asarray(v, float) for v in groups.values()]
    if len(vs) < 6: return (np.nan, np.nan)
    rng = np.random.default_rng(seed); bt = []
    for _ in range(draws):
        pick = rng.integers(len(vs), size=len(vs))
        bt.append(np.median([np.median(rng.choice(vs[i], size=len(vs[i]))) for i in pick]))
    return float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))


def ecdf(ax, x, **kw):
    x = np.sort(np.asarray(x, float)); y = np.arange(1, len(x) + 1) / len(x)
    ax.step(np.r_[x[0], x], np.r_[0, y], where='post', **kw)


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


PROV = R + 'FIGURE_TABLE_PROVENANCE.csv'


def save(fig, name, sources, script, stat, note=''):
    """Write the PDF, a values sidecar and one provenance row (replacing an older row of the same name)."""
    out = FIG + name + '.pdf'; fig.savefig(out); plt.close(fig)
    rows = list(csv.reader(open(PROV))) if os.path.exists(PROV) else [['item', 'kind', 'file', 'sha256', 'sources',
                                                                       'source_sha256', 'script', 'command', 'statistic', 'note']]
    rows = [r for r in rows if r[0] != name]
    rows.append([name, 'figure', os.path.relpath(out, E), sha(out), ';'.join(os.path.relpath(s, E) for s in sources),
                 ';'.join(sha(s)[:16] for s in sources), os.path.relpath(script, E),
                 f'python3 {os.path.relpath(script, E)}', stat, note])
    csv.writer(open(PROV, 'w', newline='')).writerows(rows)
    return out


def add_table_prov(name, file, sources, script, stat, note=''):
    rows = list(csv.reader(open(PROV))) if os.path.exists(PROV) else [['item', 'kind', 'file', 'sha256', 'sources',
                                                                       'source_sha256', 'script', 'command', 'statistic', 'note']]
    rows = [r for r in rows if r[0] != name]
    rows.append([name, 'table', os.path.relpath(file, E), sha(file), ';'.join(os.path.relpath(s, E) for s in sources),
                 ';'.join(sha(s)[:16] for s in sources), os.path.relpath(script, E),
                 f'python3 {os.path.relpath(script, E)}', stat, note])
    csv.writer(open(PROV, 'w', newline='')).writerows(rows)
