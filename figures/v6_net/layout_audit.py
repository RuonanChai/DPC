"""Reproducible layout audit for a figure PDF.
Rasterize the PDF at DPI (pdftoppm, gray). A pixel is ink if its gray value < 250.
outer_whitespace_ratio  = 1 - area(bounding box of all ink) / page area.
layout_whitespace_ratio = share of the page area made of pixels that are farther than R inches (Chebyshev distance) from any ink
                          and lie outside the plot areas of data axes (data_rects in the sidecar JSON written at drawing time);
                          blank space inside a plot, which carries meaning, is therefore not counted.
usage: python3 layout_audit.py <pdf> [<sidecar.json>]   (prints one JSON line)"""
import json, subprocess, sys, tempfile, os, hashlib
import numpy as np
from PIL import Image
DPI, R_IN, INK = 150, 0.06, 250
def audit(pdf, side=None):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['pdftoppm', '-r', str(DPI), '-gray', '-singlefile', '-png', pdf, d + '/p'], check=True)
        g = np.asarray(Image.open(d + '/p.png').convert('L'))
    h, w = g.shape; ink = g < INK
    ys, xs = np.where(ink); bb = (xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1) if len(xs) else 0
    r = int(round(R_IN * DPI)); I = np.pad(ink.astype(np.int32), ((r + 1, r), (r + 1, r))).cumsum(0).cumsum(1)
    win = I[2 * r + 1:, 2 * r + 1:] - I[:-2 * r - 1, 2 * r + 1:] - I[2 * r + 1:, :-2 * r - 1] + I[:-2 * r - 1, :-2 * r - 1]
    empty = win == 0
    if side:
        for x0, y0, ww, hh in side.get('data_rects', []):
            c0, c1 = int(x0 * w), int((x0 + ww) * w); r0, r1 = int((1 - y0 - hh) * h), int((1 - y0) * h)
            empty[max(r0, 0):r1, max(c0, 0):c1] = False
    return dict(pdf=os.path.basename(pdf), width_in=round(w / DPI, 3), height_in=round(h / DPI, 3), outer_whitespace_ratio=round(1 - bb / (w * h), 4),
                layout_whitespace_ratio=round(float(empty.mean()), 4), sha256=hashlib.sha256(open(pdf, 'rb').read()).hexdigest(), dpi=DPI, radius_in=R_IN)
if __name__ == '__main__':
    side = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None
    print(json.dumps(audit(sys.argv[1], side)))
