"""fig_dpc_design: mechanism figure for Section III (schematic, not data).
Every element follows the frozen code:
  asset  analysis/repack_rac1.py, analysis/repack_rac4.py   (RAC1 header, 4,096-splat sub-blocks, per-sub-block column lengths +
         raw-DEFLATE columns; base = center w/o lowest byte, alpha 8 bit, rgb, scales, orientation, child_count, child_start;
         enhancement = center low byte, alpha f16, SH; manifest offsets cover the base region only)
  client fork/ac4_core.js (AcSink, __acBuildRadc, AcLod.commit/blocked/flush/evict), fork/build_ac41.py (acHead, fetchDecodeChunkAC,
         acCommit -> uploadPage(page, ..., offset), consumeLodTreeUpdates pacing, pipelined updateLodTrees, enhancement admission)
Sizes are not to scale."""
import sys
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/figures/v5_net')
from netstyle import plt, OUT, FULL
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle
plt.rcParams.update({'axes.grid': False, 'hatch.linewidth': 0.5})
INK, GR, LG = '#1a1a1a', '#8c8c8c', '#e9e9e9'
NET, COM, ENH = '#0072B2', '#D55E00', '#6A3D9A'          # transfer (blue), commit/DPC (orange), enhancement (purple)
COM_L, NET_L, ENH_L = '#f7d3bd', '#d5e6f3', '#e7dcef'
FS, FSS, FST = 6.6, 6.2, 7.4

W = [2.36, 2.46, 2.18]; H = 2.5; GAP = 0.08
fig = plt.figure(figsize=(FULL, H))
axs = []
x0 = 0.0
for w in W:
    ax = fig.add_axes([x0 / FULL, 0, w / FULL, 1]); ax.set_xlim(0, w * 10); ax.set_ylim(0, H * 10); ax.axis('off'); axs.append(ax); x0 += w + GAP

def rect(ax, x, y, w, h, fc='white', ec=INK, lw=0.6, hatch=None, **kw):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, hatch=hatch, **kw))
def txt(ax, x, y, s, fs=FS, **kw):
    kw.setdefault('ha', 'center'); kw.setdefault('va', 'center'); ax.text(x, y, s, fontsize=fs, color=kw.pop('color', INK), **kw)
def arr(ax, a, b, color=INK, lw=0.7, ls='-', cs='arc3', ms=6):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>', mutation_scale=ms, color=color, lw=lw, ls=ls, connectionstyle=cs, shrinkA=0, shrinkB=0))
def brace(ax, x0, x1, y, s, color=INK, up=True, fs=FSS):
    d = 0.35 if up else -0.35
    ax.plot([x0, x0, x1, x1], [y, y + d, y + d, y], color=color, lw=0.6)
    txt(ax, (x0 + x1) / 2, y + d + (0.55 if up else -0.6), s, fs=fs, color=color)

# ======================= (a) PD-RAD asset organization =======================
ax = axs[0]; txt(ax, 0.1, 24.2, '(a) PD-RAD asset organization', fs=FST, ha='left', weight='bold')
txt(ax, 0.1, 22.4, 'RAD chunk, 65,536 splats', ha='left', fs=FSS)
cols = [('center', 4.0), ('α', 1.5), ('rgb', 2.4), ('scale', 2.6), ('rot.', 2.2), ('SH', 4.2), ('child', 2.3)]
rect(ax, 0.1, 19.6, 0.4, 2.0, fc=LG); x = 0.5
for n, w in cols:
    rect(ax, x, 19.6, w, 2.0, fc=NET_L); txt(ax, x + w / 2, 20.6, n, fs=FSS); x += w
txt(ax, 0.1, 18.7, 'columns compressed whole: decodable after', ha='left', fs=FSS)
txt(ax, 0.1, 17.85, 'the last byte; transfer = decode = commit unit', ha='left', fs=FSS)
txt(ax, 0.1, 16.3, 'PD-RAD chunk, same splat order', ha='left', fs=FSS)
yb = 12.2; rect(ax, 0.1, yb, 0.8, 1.9, fc=LG); txt(ax, 0.5, yb + 0.95, 'H', fs=5.8)
nb, bw = 9, 1.25
for k in range(nb):
    rect(ax, 0.9 + k * bw, yb, bw, 1.9, fc=COM_L if k != 2 else '#eeb08a')
for k, l in ((0, 'b1'), (1, 'b2'), (2, 'b3'), (5, '…'), (8, 'b16')):
    txt(ax, 0.9 + (k + 0.5) * bw, yb + 0.95, l, fs=5.8 if l != 'b16' else 5.0)
xb1 = 0.9 + nb * bw
for k in range(5):
    rect(ax, xb1 + k * 1.75, yb, 1.75, 1.9, fc=ENH_L, ec=ENH)
for k, l in ((0, 'e1'), (2, '…'), (4, 'e16')):
    txt(ax, xb1 + (k + 0.5) * 1.75, yb + 0.95, l, fs=5.8, color=ENH)
xend = xb1 + 5 * 1.75
brace(ax, 0.1, xb1, yb + 2.0, 'base region: one Range request', color=NET)
brace(ax, xb1 + 0.1, xend, yb - 0.1, 'enhancement', color=ENH, up=False)
zx0 = 0.9 + 2 * bw; ax.plot([zx0, 0.1], [yb, 8.6], color=GR, lw=0.5, ls=(0, (2, 1.5))); ax.plot([zx0 + bw, 13.4], [yb, 8.6], color=GR, lw=0.5, ls=(0, (2, 1.5)))
txt(ax, 0.1, 9.5, 'sub-block, 4,096 splats: decode and commit unit', ha='left', fs=FSS, color=COM, bbox=dict(fc='white', ec='none', pad=0.6))
bcols = [('len', 1.3), ('ctr hi', 2.4), ('α8', 1.4), ('rgb', 1.8), ('scl', 1.7), ('rot', 1.7), ('child', 2.5)]
x = 0.1
for n, w in bcols:
    rect(ax, x, 6.8, w, 1.8, fc=COM_L if n != 'len' else LG); txt(ax, x + w / 2, 7.7, n, fs=5.8); x += w
ecols = [('len', 1.3), ('ctr lo', 2.3), ('α16', 1.9), ('SH', 3.0)]
x = 0.1
for n, w in ecols:
    rect(ax, x, 4.2, w, 1.8, fc=ENH_L if n != 'len' else LG, ec=ENH if n != 'len' else INK); txt(ax, x + w / 2, 5.1, n, fs=5.8, color=ENH if n != 'len' else INK); x += w
txt(ax, 9.1, 5.5, 'enhancement of', fs=FSS, ha='left', color=ENH); txt(ax, 9.1, 4.65, 'the same splats', fs=FSS, ha='left', color=ENH)
txt(ax, 0.1, 2.85, 'base + enhancement = original columns;', ha='left', fs=FSS)
txt(ax, 0.1, 2.0, 'child count and start kept: same LoD tree', ha='left', fs=FSS)
txt(ax, 0.1, 0.75, 'Each sub-block feeds the unmodified decoder. Not to scale.', ha='left', fs=5.8, color='#555555')

# ======================= (b) progressive commit pipeline =======================
ax = axs[1]; txt(ax, 0.1, 24.2, '(b) Progressive commit pipeline', fs=FST, ha='left', weight='bold')
lanes = [('Network', 20.0, NET), ('Decode', 15.2, INK), ('Commit', 10.4, COM), ('Display', 5.6, INK)]
for name, y, c in lanes:
    ax.plot([1.6, 24.4], [y + 2.4, y + 2.4], color=LG, lw=0.6)
    txt(ax, 24.0, y, name, fs=FSS, color=c, weight='bold', rotation=90)
X1, X2, BW = 2.0, 12.6, 9.9
def node(ax, x, y, l1, l2, ec=INK, fc='white'):
    rect(ax, x, y - 1.6, BW, 3.2, fc=fc, ec=ec, lw=0.7); txt(ax, x + BW / 2, y + 0.62, l1, fs=FSS); txt(ax, x + BW / 2, y - 0.62, l2, fs=FSS)
node(ax, X1, 20.0, 'Range request', 'per chunk, ≤3 in flight', ec=NET, fc=NET_L)
node(ax, X2, 20.0, 'bytes stream in;', 'slot freed at last byte', ec=NET, fc=NET_L)
node(ax, X2, 15.2, 'sub-block complete:', 'parse and wrap', ec=INK)
node(ax, X1, 15.2, 'decode in worker,', 'in order per chunk', ec=INK)
node(ax, X1, 10.4, 'advance watermark;', 'mask or unmask counts', ec=COM, fc=COM_L)
node(ax, X2, 10.4, 'upload into its page', 'at offset 4,096·k', ec=COM, fc=COM_L)
node(ax, X2, 5.6, 'paced release of', 'LoD-tree updates', ec=INK)
node(ax, X1, 5.6, 'tree update, sort,', 'draw and display', ec=INK)
arr(ax, (X1 + BW, 20.0), (X2, 20.0), color=NET)
arr(ax, (X2 + BW / 2, 18.4), (X2 + BW / 2, 16.8))
arr(ax, (X2, 15.2), (X1 + BW, 15.2))
arr(ax, (X1 + BW / 2, 13.6), (X1 + BW / 2, 12.0))
arr(ax, (X1 + BW, 10.4), (X2, 10.4), color=COM)
arr(ax, (X2 + BW / 2, 8.8), (X2 + BW / 2, 7.2))
arr(ax, (X2, 5.6), (X1 + BW, 5.6))
FX = 1.0
ax.plot([X1, FX, FX], [5.6, 5.6, 20.0], color=GR, lw=0.7); arr(ax, (FX, 20.0), (X1, 20.0), color=GR)
txt(ax, FX - 0.55, 12.8, 'LoD state drives new demand', fs=5.8, color='#555555', rotation=90)
txt(ax, 0.1, 2.3, 'Committed is not displayed: splats appear after a later paced', fs=5.8, ha='left', color=INK)
txt(ax, 0.1, 1.45, 'update. Pacing: every batch in the first 600 ms, then after', fs=5.8, ha='left', color=INK)
txt(ax, 0.1, 0.6, '200 ms once the display has caught up, or after 600 ms.', fs=5.8, ha='left', color=INK)

# ======================= (c) dependency-consistent refinement =======================
ax = axs[2]; txt(ax, 0.1, 24.2, '(c) Dependency-consistent refinement', fs=FST, ha='left', weight='bold')
ly = 22.5
for i, (lab, fc, ec, h, lw) in enumerate([('received', 'white', INK, '//////', 0.5), ('committed', COM_L, INK, None, 0.5), ('drawn', COM, INK, None, 1.2)]):
    lx = 0.3 + i * 7.1; ax.add_patch(Circle((lx + 0.45, ly), 0.45, fc=fc, ec=ec, lw=lw, hatch=h)); txt(ax, lx + 1.15, ly, lab, fs=FSS, ha='left')
txt(ax, 0.1, 21.1, 'P lies in chunk A, its children c1–c4 in chunk B', fs=5.8, ha='left', color='#555555')
stages = [(16.6, 0, 1, False, ('1  B partly received,', 'no sub-block committed;', 'B not resident: P drawn')),
          (10.2, 2, 3, True, ('2  c1, c2 committed,', 'watermark below c4:', 'P count := 0, P drawn')),
          (3.8, 4, 4, False, ('3  watermark passes c4:', 'unmask; after the next', 'paced update, refine'))]
for y, wm, rx, masked, lines in stages:
    P = (3.25, y + 2.1); kids = [(0.75 + 1.65 * i, y - 0.4) for i in range(4)]
    drawn_children = (wm == 4)
    for i, k in enumerate(kids):
        ax.plot([P[0], k[0]], [P[1] - 0.5, k[1] + 0.5], color=GR if (masked or wm == 0) else INK, lw=0.6, ls=(0, (1.5, 1.2)) if masked else '-')
        if i < wm: fc, ec, h, lw, ls = (COM if drawn_children else COM_L), INK, None, (1.2 if drawn_children else 0.5), '-'
        elif i < rx: fc, ec, h, lw, ls = 'white', INK, '//////', 0.5, '-'
        else: fc, ec, h, lw, ls = 'white', GR, None, 0.5, (0, (1.5, 1.2))
        ax.add_patch(Circle(k, 0.5, fc=fc, ec=ec, lw=lw, hatch=h, ls=ls)); txt(ax, k[0], k[1] - 0.95, f'c{i+1}', fs=5.8)
    ax.add_patch(Circle(P, 0.58, fc=COM_L if drawn_children else COM, ec=INK, lw=0.5 if drawn_children else 1.2))
    txt(ax, P[0], P[1], 'P', fs=FSS, color=INK if drawn_children else 'white', weight='bold')
    if masked: txt(ax, P[0] + 0.85, P[1] + 0.25, '0', fs=5.8, color=COM, weight='bold', ha='left')
    bx0, bx1, by = 0.25, 6.25, y - 2.35
    rect(ax, bx0, by, bx1 - bx0, 0.5, fc='white', lw=0)
    if wm: rect(ax, bx0, by, (bx1 - bx0) * wm / 4, 0.5, fc=COM_L, lw=0)
    if rx > wm: rect(ax, bx0 + (bx1 - bx0) * wm / 4, by, (bx1 - bx0) * (rx - wm) / 4, 0.5, fc='white', lw=0, hatch='//////')
    rect(ax, bx0, by, bx1 - bx0, 0.5, fc='none', lw=0.5)
    xm = bx0 + (bx1 - bx0) * wm / 4; ax.plot([xm, xm], [by - 0.25, by + 0.75], color=COM, lw=1.1)
    for j, l in enumerate(lines): txt(ax, 7.6, y + 1.6 - 0.85 * j, l, fs=FSS, ha='left')
txt(ax, 0.1, 0.6, 'Bars: prefix of chunk B; tick: watermark.', fs=5.8, ha='left', color='#555555')
fig.savefig(OUT + 'fig_dpc_design.pdf')
print('ok')
