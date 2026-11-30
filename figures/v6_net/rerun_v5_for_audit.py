"""Re-run a v5 figure script with Figure.savefig redirected to a scratch directory (nothing in the research tree is written),
and write for each saved figure the sidecar used by layout_audit.py: plot areas of all axes with a visible frame (axison).
usage: python3 rerun_v5_for_audit.py <v5 script> <outdir>"""
import sys, os, json, runpy, matplotlib
matplotlib.use('pdf')
import matplotlib.figure as mf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pagerects import page_rects, text_stats
script, outdir = sys.argv[1], sys.argv[2]; os.makedirs(outdir, exist_ok=True); orig = mf.Figure.savefig
def patched(self, fname, *a, **k):
    name = os.path.splitext(os.path.basename(str(fname)))[0]; path = os.path.join(outdir, name + '.pdf')
    if not str(fname).endswith('.pdf'): return
    orig(self, path, *a, **k)
    mf_, ov_ = text_stats(self); json.dump(dict(name=name, data_rects=page_rects(self, [ax for ax in self.axes if ax.axison]), min_font_pt=mf_, text_overlaps=ov_), open(os.path.join(outdir, name + '.layout.json'), 'w'))
mf.Figure.savefig = patched
import builtins; _open = builtins.open
def guarded_open(f, mode='r', *a, **k):  # block writes into the research tree
    if any(c in mode for c in 'wax') and str(f).startswith('/home/ruonanchai/research/'): f = os.path.join(outdir, 'blocked_' + os.path.basename(str(f)))
    return _open(f, mode, *a, **k)
builtins.open = guarded_open
sys.argv = [script]; runpy.run_path(script, run_name='__main__')
