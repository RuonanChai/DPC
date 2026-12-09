#!/usr/bin/env python3
"""R15 Task 2d (read-only): render the Coit Tower row (u1b-coit-stop_go-r1) OD/DPC tiles at 2 s and 5 s + reference, and
per-tile non-background pixel coverage, using the same frame rule as figures/v6_net/make_fig_visual_v6.py. Output t2d_coit_tiles.png, t2d.txt."""
import os, sys, numpy as np
from PIL import Image
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; OUT = sys.argv[1]; W, H = 1280, 720; CPS = [500, 1000, 1500, 2000, 3000, 4000, 5000, 6500, 8000, 10000]
def img(p): return np.frombuffer(open(p, 'rb').read(), np.uint8).reshape(H, W, 4)[::-1, :, :3]
def frame(d, cp, bg):
    prev = None
    for c in CPS:
        f = f'{d}/cap_{c}.rgba'
        if os.path.exists(f): prev = img(f)
        if c == cp: break
    return prev if prev is not None else np.full((H, W, 3), bg, np.uint8)
L = []
for pid, scene, trace, bg in (('u1b/u1b-coit-stop_go-r1', 'coit', 'stop_go', (0xca, 0xfe, 0xfe)), ('u0/u0-cozy-stop_go-r1', 'cozy', 'stop_go', (0, 0, 0))):
    ref = f"{E}/runs/refs/{'ref-c' if scene in ('coit', 'poland') else 'ref-a'}-{scene}-{trace}/ref_5000.rgba"
    T = [frame(f'{E}/runs/{pid}-od', 2000, bg), frame(f'{E}/runs/{pid}-ac4', 2000, bg), frame(f'{E}/runs/{pid}-od', 5000, bg), frame(f'{E}/runs/{pid}-ac4', 5000, bg), img(ref)]
    for lab, t in zip(('OD 2s', 'DPC 2s', 'OD 5s', 'DPC 5s', 'ref 5s'), T):
        cov = float((np.abs(t.astype(int) - np.array(bg)).sum(2) > 30).mean())
        L.append(f'{pid} {lab}: non-background pixel share {cov*100:.1f}%')
    Image.fromarray(np.concatenate([t[::2, ::2] for t in T], 1)).save(f"{OUT}/t2d_{scene}_{pid.split('/')[0]}_tiles.png")
open(f'{OUT}/t2d.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
