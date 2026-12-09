"""Plot style for the R15 Supplementary (copied from TMM_EVIDENCE_REBUILD_20261130/analysis/erlib.py, which copies the
frozen main-text style figures/v5_net/netstyle.py: Okabe-Ito palette, marker shapes, 8-pt sans). Gridlines reduced."""
import matplotlib, hashlib
matplotlib.use('pdf')
import matplotlib.pyplot as plt
plt.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Nimbus Sans', 'Liberation Sans', 'DejaVu Sans'],
    'mathtext.fontset': 'dejavusans', 'font.size': 7.5, 'axes.labelsize': 7.5, 'axes.titlesize': 7.5,
    'xtick.labelsize': 7, 'ytick.labelsize': 7, 'legend.fontsize': 6.8,
    'axes.linewidth': 0.7, 'xtick.direction': 'in', 'ytick.direction': 'in',
    'xtick.major.size': 2.5, 'ytick.major.size': 2.5, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6,
    'axes.grid': False, 'lines.linewidth': 1.1, 'lines.markersize': 3.6, 'legend.frameon': False,
    'legend.handlelength': 1.6, 'legend.columnspacing': 0.9, 'pdf.fonttype': 42, 'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.02, 'axes.titlepad': 2.5, 'axes.spines.top': False, 'axes.spines.right': False})
COL = 3.45; FULL = 7.16
DPC = '#D55E00'; OD = '#000000'; STRICT = '#0072B2'; GREY = '#777777'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
SCENE = {'coit': 'Coit Tower', 'cozy': 'Cozy Spaceship', 'hobbiton': 'Hobbiton', 'poland': 'Poland'}
SC_MK = {'coit': 'o', 'cozy': 's', 'hobbiton': '^', 'poland': 'D'}
SC_COL = {'coit': '#0072B2', 'cozy': '#D55E00', 'hobbiton': '#009E73', 'poland': '#CC79A7'}
