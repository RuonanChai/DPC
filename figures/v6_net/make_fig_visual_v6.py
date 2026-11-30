"""v6 layout of Fig. 5 (copied from figures/v5_net/make_fig_visual.py; selection and zoom rules, frames and interpolation unchanged;
only spacing and type sizes differ). fig_visual.pdf — pre-declared selection rule (written before looking at any image):
rows 1-4: for each scene, the U1b (150 ms / 20 Mb/s) trace whose per-condition median Delta time-averaged PSNR (proposed - OD) is the
lower-middle of that scene's 4 traces; repetition 1. Row 5 (failure case): the U0 (unshaped loopback) condition with the most negative
per-condition median Delta; repetition 1. Columns: OD and proposed at 2 s and 5 s, converged reference at 5 s. Frames are the scored
captures (missing capture -> previous capture or background, identical to the scorer). PSNR from the scored trial tables."""
import csv, collections, json, os, sys, numpy as np
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/figures/v6_net')
from netstyle_v6 import plt, save
import hashlib
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; W, H = 1280, 720
BG = {'cozy': (0, 0, 0), 'hobbiton': (0xca, 0xfe, 0xfe), 'coit': (0xca, 0xfe, 0xfe), 'poland': (0xca, 0xfe, 0xfe)}
CPS = [500, 1000, 1500, 2000, 3000, 4000, 5000, 6500, 8000, 10000]
def img(p): return np.frombuffer(open(p, 'rb').read(), np.uint8).reshape(H, W, 4)[::-1, :, :3]
def frame(d, cp, scene):
    prev = None
    for c in CPS:
        f = f'{d}/cap_{c}.rgba'
        if os.path.exists(f): prev = img(f)
        if c == cp: break
    return prev if prev is not None else np.full((H, W, 3), BG[scene], np.uint8)
def rows_of(batch):
    R = [r for r in csv.DictReader(open(f'{E}/results/{batch}_TRIALS.csv')) if r['valid'] == 'True']
    P = collections.defaultdict(dict)
    for r in R: P[(r['scene'], r['trace'], r['net'], r['pair'])][r['arm']] = r
    C = collections.defaultdict(list)
    for k, v in P.items():
        if 'od' in v and 'ac4' in v: C[k[:3]].append((float(v['ac4']['auc_psnr']) - float(v['od']['auc_psnr']), k[3], v))
    return C
sel = []
C = rows_of('u1b')
for scene in ('cozy', 'hobbiton', 'coit', 'poland'):
    cs = sorted([(np.median([x[0] for x in v]), k) for k, v in C.items() if k[0] == scene])
    med, k = cs[(len(cs) - 1) // 2]
    v = sorted(C[k], key=lambda x: x[1])[0]  # repetition 1 (pair ids sort with r1 first)
    sel.append(('u1b', k, med, v))
C0 = rows_of('u0'); cs = sorted([(np.median([x[0] for x in v]), k) for k, v in C0.items()]); med, k = cs[0]
sel.append(('u0', k, med, sorted(C0[k], key=lambda x: x[1])[0]))
# Zoom rule (fixed before rendering, uses the reference only): the 320x180 window, on a 40-px grid, with the largest mean
# gradient magnitude of the converged reference at 5 s; the same window is cropped from OD and DPC at 5 s and outlined on the full tiles.
from matplotlib.patches import Rectangle
def zoom_box(ref):
    g = np.abs(np.diff(ref.astype(float).mean(2), axis=0))[:, :-1] + np.abs(np.diff(ref.astype(float).mean(2), axis=1))[:-1, :]
    best = None
    for y in range(0, H - 180 + 1, 40):
        for x in range(0, W - 320 + 1, 40):
            v = g[y:y + 179, x:x + 319].mean()
            if best is None or v > best[0]: best = (v, x, y)
    return best[1], best[2]
NC = 8; fig = plt.figure(figsize=(7.16, 0.585 * len(sel) + 0.2))
gs = fig.add_gridspec(len(sel), NC + 1, width_ratios=[1] * 5 + [0.07] + [1] * 3, wspace=0.02, hspace=0.27, left=0.03, right=0.999, top=0.958, bottom=0.03)
cols = ['OD, 2 s', 'DPC, 2 s', 'OD, 5 s', 'DPC, 5 s', 'Reference, 5 s', 'OD, 5 s, zoom', 'DPC, 5 s, zoom', 'Ref., zoom']
log = []; HASH = []
for i, (batch, k, med, v) in enumerate(sel):
    scene, trace, net = k; T = v[2]
    ref = f"{E}/runs/refs/{'ref-c' if scene in ('coit', 'poland') else 'ref-a'}-{scene}-{trace}"
    R5 = img(f'{ref}/ref_5000.rgba'); o5 = frame(f"{E}/runs/{batch}/{T['od']['id']}", 5000, scene); a5 = frame(f"{E}/runs/{batch}/{T['ac4']['id']}", 5000, scene)
    zx, zy = zoom_box(R5)
    tiles = [(frame(f"{E}/runs/{batch}/{T['od']['id']}", 2000, scene), T['od']['psnr_2000'], False), (frame(f"{E}/runs/{batch}/{T['ac4']['id']}", 2000, scene), T['ac4']['psnr_2000'], False),
             (o5, T['od']['psnr_5000'], True), (a5, T['ac4']['psnr_5000'], True), (R5, None, True),
             (o5[zy:zy + 180, zx:zx + 320], None, False), (a5[zy:zy + 180, zx:zx + 320], None, False), (R5[zy:zy + 180, zx:zx + 320], None, False)]
    for j, (im, p, box) in enumerate(tiles):
        HASH.append(hashlib.sha256(np.ascontiguousarray(im).tobytes()).hexdigest()); ax = fig.add_subplot(gs[i, j if j < 5 else j + 1]); ax.imshow(im if j >= 5 else im[::2, ::2], interpolation='lanczos' if j >= 5 else 'antialiased'); ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
        for sp in ax.spines.values(): sp.set_linewidth(0.6 if j >= 5 else 0.3); sp.set_color('#D55E00' if j >= 5 else 'black')
        if box: ax.add_patch(Rectangle((zx / 2, zy / 2), 160, 90, fill=False, ec='#D55E00', lw=0.8))
        ax.set_xlabel(f'{float(p):.1f} dB' if p is not None else ' ', fontsize=7.5, labelpad=0.8)
        if i == 0: ax.set_title(cols[j], fontsize=7.5, pad=2)
        if j == 0: ax.set_ylabel((f"loopback\n{scene}, {trace.replace('_', '-')}" if batch == 'u0' else f"{scene}\n{trace.replace('_', '-')}"), fontsize=7.2, labelpad=1.5, linespacing=1.0)
    log.append(dict(row=i + 1, batch=batch, scene=scene, trace=trace, net=net, cond_median_delta=round(float(med), 3), od=T['od']['id'], proposed=T['ac4']['id'], zoom_xywh=[zx, zy, 320, 180]))
S = save(fig, 'fig_visual', data=HASH, dpi=400); json.dump(dict(rule_zoom='320x180 window on a 40-px grid maximizing mean gradient magnitude of the reference at 5 s; reference only', rows=log, tile_sha256=HASH), open(f'{E}/figures/v6_net/fig_visual_selection.json', 'w'), indent=1); print({k: S[k] for k in ('min_font_pt', 'text_overlaps')})
