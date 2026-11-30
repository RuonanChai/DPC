"""Shared style for the v6 figures. Builds on figures/v5_net/netstyle.py (same palette, markers, line styles and hatching, so the
locked Fig. 6, drawn with v5, stays consistent) with larger type for print: 8 pt labels and legends, 7.5 pt ticks.
Sans-serif (Arial) is kept because the locked Fig. 6 uses it. Every figure is drawn at its final printed size, so the sizes
below are the printed sizes. save() writes the PDF and a sidecar JSON used by layout_audit.py."""
import json, sys, hashlib, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pagerects import page_rects, text_stats
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/figures/v5_net')
import netstyle as _v5
from netstyle import plt, E, FAM, fam, style, HATCH_REP, COL, FULL, cond_gains, ecdf, box
OUT = E + 'figures/v6_net/'
plt.rcParams.update({'font.size': 8, 'axes.labelsize': 8, 'axes.titlesize': 8, 'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5,
                     'legend.fontsize': 7.5, 'lines.markersize': 3.4, 'legend.handlelength': 1.8, 'legend.columnspacing': 0.9,
                     'legend.handletextpad': 0.4, 'legend.labelspacing': 0.25, 'legend.borderaxespad': 0.3,
                     'savefig.pad_inches': 0.02, 'axes.titlepad': 3})

def save(fig, name, data_axes=None, data=None, exclude_overlap=(), dpi=None):
    """data_axes: axes whose plot area holds data (their interior blank space is not layout whitespace);
    data: plotted values (hashed for the audit); print_width: printed width in inches (default: figure width)."""
    if data_axes is None: data_axes = [a for a in fig.axes if a.axison]
    r = fig._get_renderer(); fig.draw(r); W, H = fig.get_size_inches()
    mf_, ov = text_stats(fig, exclude_overlap)
    # legend vs plotted line vertices in the same axes
    leg = []
    for ax in fig.axes:
        L = ax.get_legend()
        if L is None: continue
        lb = L.get_window_extent(r)
        for ln in ax.get_lines():
            xy = ax.transData.transform(ln.get_xydata()) if len(ln.get_xydata()) else []
            n = sum(1 for x, y in xy if lb.x0 < x < lb.x1 and lb.y0 < y < lb.y1)
            if n: leg.append((ln.get_label()[:20], n))
    fig.savefig(OUT + name + '.pdf', **({'dpi': dpi} if dpi else {}))
    fb = fig.bbox_inches
    side = dict(name=name, size_in=[round(W, 3), round(H, 3)], 
                data_rects=page_rects(fig, data_axes),
                min_font_pt=mf_, text_overlaps=ov, legend_over_data=leg,
                data_sha256=hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest() if data is not None else None)
    json.dump(side, open(OUT + name + '.layout.json', 'w'), indent=1)
    return side
