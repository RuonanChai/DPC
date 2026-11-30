"""Fig. 3 (fig_dpc_design), v6: schematic of PD-RAD and DPC, drawn at printed size (7.16 in wide). Not data; sizes are not to scale.
Checked against the frozen code:
  analysis/repack_rac1.py, analysis/repack_rac4.py: chunk = RAC1 header (template, sub-block length table) + 4,096-splat sub-blocks,
    each with per-column lengths and raw-DEFLATE columns, base region first, enhancement region after it; base = center without its
    lowest byte, alpha 8 bit, rgb, scales, orientation, child_count, child_start; enhancement = center lowest byte, alpha f16, SH.
    The manifest offset/bytes of a chunk cover only its base region (one Range request).
  fork/build_ac41.py fetchDecodeChunkAC / acCommit / consumeLodTreeUpdates, fork/ac4_core.js AcLod: a sub-block is parsed once its
    bytes are in, decoded in a worker in chunk order, uploaded at page offset 4,096*k; the chunk watermark advances; a parent whose
    children lie in a partially committed chunk has its child count set to 0 until the watermark passes its last child; changed tree
    ranges are released to the renderer at a paced rate, then sorted and drawn; the new LoD state drives the next requests."""
import sys
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/figures/v6_net')
from netstyle_v6 import plt, FULL, save
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle
INK, GR, LG = '#1a1a1a', '#8c8c8c', '#e9e9e9'
NET, COM, ENH = '#0072B2', '#D55E00', '#6A3D9A'
COM_L, NET_L, ENH_L = '#f7d3bd', '#d5e6f3', '#e7dcef'
F, FT = 7.0, 8.0
W = [2.62, 2.25, 1.98]; H = 2.05; GAP = 0.1; K = 2.05 / 2.42
def Y(v): return K * v
fig = plt.figure(figsize=(FULL, H)); axs = []; x0 = 0.0
for w in W:
    ax = fig.add_axes([x0 / FULL, 0, w / FULL, 1]); ax.set_xlim(0, w * 10); ax.set_ylim(0, H * 10); ax.axis('off'); axs.append(ax); x0 += w + GAP
def rect(ax, x, y, w, h, fc='white', ec=INK, lw=0.6, **kw): ax.add_patch(Rectangle((x, Y(y)), w, h, fc=fc, ec=ec, lw=lw, **kw))
def txt(ax, x, y, s, fs=F, **kw):
    kw.setdefault('ha', 'center'); kw.setdefault('va', 'center'); ax.text(x, Y(y), s, fontsize=fs, color=kw.pop('color', INK), **kw)
def arr(ax, a, b, color=INK, lw=0.8, ls='-', ms=7): ax.add_patch(FancyArrowPatch((a[0], Y(a[1])), (b[0], Y(b[1])), arrowstyle='-|>', mutation_scale=ms, color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0))
def brace(ax, x0, x1, y, s, color=INK, up=True):
    d = 0.35 if up else -0.35; ax.plot([x0, x0, x1, x1], [Y(y), Y(y) + d, Y(y) + d, Y(y)], color=color, lw=0.7)
    txt(ax, (x0 + x1) / 2, (Y(y) + d + (0.6 if up else -0.65)) / K, s, color=color)
def cells(ax, x, y, h, spec, fc, ec=INK, color=INK, fs=F):
    for name, w in spec:
        rect(ax, x, y, w, h, fc=LG if name in ('H', 'len') else fc, ec=ec); txt(ax, x + w / 2, (Y(y) + h / 2) / K, name, fs=fs, color=color if name not in ('H', 'len') else INK); x += w
    return x

# (a) data layout (x scale 24.2 units over the panel width: rectangles stretch, text does not)
ax = axs[0]; ax.set_xlim(0, 24.2); txt(ax, 0.1, 23.3, '(a) PD-RAD asset layout', fs=FT, ha='left', weight='bold')
txt(ax, 0.1, 21.4, 'RAD chunk, 65,536 splats', ha='left')
xe = cells(ax, 0.1, 18.4, 2.0, [('H', 0.9), ('xyz', 3.2), ('α', 1.6), ('rgb', 2.6), ('scale', 3.1), ('rot', 2.4), ('SH', 3.6), ('child', 3.2)], NET_L)
brace(ax, 0.1, xe, 18.4 - 0.1 / K, 'transfer = decode = commit unit', up=False)
txt(ax, 0.1, 15.4, 'PD-RAD chunk, same splats and order', ha='left')
yb = 10.6; rect(ax, 0.1, yb, 1.0, 2.0, fc=LG); txt(ax, 0.6, (Y(yb) + 1.0) / K, 'H'); bw = 1.73
for k in range(9): rect(ax, 1.1 + k * bw, yb, bw, 2.0, fc='#eeb08a' if k == 2 else COM_L)
for k, l in ((0, 'b1'), (2, 'bk'), (5, '…'), (8, 'b16')): txt(ax, 1.1 + (k + 0.5) * bw, (Y(yb) + 1.0) / K, l)
xb = 1.1 + 9 * bw
for k in range(4): rect(ax, xb + k * 1.8, yb, 1.8, 2.0, fc=ENH_L, ec=ENH)
for k, l in ((0, 'e1'), (1, '…'), (3, 'e16')): txt(ax, xb + (k + 0.5) * 1.8, (Y(yb) + 1.0) / K, l, color=ENH)
brace(ax, 0.1, xb, (Y(yb) + 2.05) / K, 'transfer unit: one Range request', color=NET)
zx = 1.1 + 2 * bw
ax.plot([zx, 0.1], [Y(yb), Y(6.2) + 1.9], color=GR, lw=0.5, ls=(0, (2, 1.5))); ax.plot([zx + bw, 0.1 + 15.5 * 1.3], [Y(yb), Y(6.2) + 1.9], color=GR, lw=0.5, ls=(0, (2, 1.5)))
txt(ax, 0.1, 9.2, 'bk: 4,096 splats, decode and commit unit', ha='left', color=COM, bbox=dict(fc='white', ec='none', pad=0.5))
ZS = 1.3; xz = cells(ax, 0.1, 6.2, 1.9, [(n, w * ZS) for n, w in [('len', 1.6), ('xyz', 2.4), ('α8', 1.8), ('rgb', 2.2), ('scale', 2.6), ('rot', 2.0), ('child', 2.9)]], COM_L)
xe2 = cells(ax, 0.1, 3.4, 1.9, [(n, w * ZS) for n, w in [('len', 1.6), ('xyz lsb', 3.0), ('α16', 2.3), ('SH', 3.4)]], ENH_L, ec=ENH, color=ENH)
txt(ax, xe2 + 0.5, 4.35, 'ek: exact remainder', ha='left', color=ENH)
txt(ax, 0.1, 1.55, 'bk + ek = original columns; child: LoD tree', ha='left')
txt(ax, 0.1, 0.45, 'lsb: lowest byte of xyz. Not to scale.', ha='left', color='#555555')

# (b) sequence diagram
ax = axs[1]; txt(ax, 0.1, 23.3, '(b) Progressive commit', fs=FT, ha='left', weight='bold')
LN = [('Network', 2.8, NET), ('Decode', 8.6, INK), ('Commit', 14.3, COM), ('Render', 21.4, INK)]
for name, x, c in LN:
    txt(ax, x, 21.4, name, color=c, weight='bold'); ax.plot([x, x], [Y(20.6), Y(1.3)], color=GR, lw=0.6, ls=(0, (2, 1.5)))
def msg(y, a, b, label, color=INK, ls='-', above=True, dx=0):
    xa, xb_ = LN[a][1], LN[b][1]; arr(ax, (xa, y), (xb_, y), color=color, ls=ls); txt(ax, (xa + xb_) / 2 + dx, y + (0.6 if above else -0.6), label, color=color)
msg(19.4, 3, 0, 'Range request for a chunk')
for y, k, wm in ((16.6, 1, '4,096'), (12.4, 2, '8,192')):
    msg(y, 0, 1, f'bytes of b{k}', color=NET)
    msg(y - 1.5, 1, 2, f'decoded b{k}')
    txt(ax, 14.7, y - 2.45, f'page offset {"4,096" if k == 2 else "0"}', ha='left', color=COM); txt(ax, 14.7, y - 3.4, f'watermark {wm}', ha='left', color=COM)
txt(ax, 2.8, 8.0, '⋮', fs=9); txt(ax, 8.6, 8.0, '⋮', fs=9)
rect(ax, 2.5, 8.9, 0.6, (19.4 - 8.9) * K, fc=NET_L, ec=NET, lw=0.6); txt(ax, 2.2, 13.9, 'one chunk transfer', color=NET, rotation=90, ha='right')
for y in (16.6, 12.4): rect(ax, 8.3, y - 1.5, 0.6, 1.5, fc='white', ec=INK, lw=0.6); rect(ax, 14.0, y - 1.5 - 1.0, 0.6, 1.0, fc=COM_L, ec=COM, lw=0.6)
msg(6.9, 2, 3, 'paced LoD update', color=COM)
rect(ax, 20.8, 4.3, 1.2, 1.7, fc='white', ec=INK, lw=0.7); txt(ax, 20.4, 5.15, 'sort, draw', ha='right')
msg(2.6, 3, 0, 'new LoD state drives new requests', color=GR, ls=(0, (3, 2)))
ax.annotate('', (0.35, Y(3.0)), (0.35, Y(19.4)), arrowprops=dict(arrowstyle='-|>', color=GR, lw=0.7, mutation_scale=7)); txt(ax, 0.55, 5.0, 'time', color=GR, rotation=90, ha='left')

# (c) dependency-consistent refinement
ax = axs[2]; txt(ax, 0.1, 23.3, '(c) Dependency-consistent refinement', fs=FT, ha='left', weight='bold')
for i, (lab, fc, h, lw) in enumerate([('received', 'white', '//////', 0.5), ('committed', COM_L, None, 0.5), ('drawn', COM, None, 1.2)]):
    lx = 0.7 + i * 6.4; ax.add_patch(Circle((lx + 0.45, Y(21.4)), 0.45, fc=fc, ec=INK, lw=lw, hatch=h)); txt(ax, lx + 1.15, 21.4, lab, ha='left')
# positions below are in final units (0.1 in); txt() scales y by K, so pass y / K
stages = [(15.4, 0, 1, False, True, ('1  chunk B arriving,', '    no sub-block yet:', '    P drawn')),
          (9.75, 2, 3, True, False, ('2  c1, c2 committed:', '    P masked (count 0),', '    P still drawn')),
          (4.9, 4, 4, False, True, ('3  watermark passes c4:', '    unmask; refine after', '    next tree update'))]
for py, wm, rx, masked, labels, lines in stages:
    P = (3.25, py); cy = py - 2.35; kids = [(0.75 + 1.65 * i, cy) for i in range(4)]; drawn_children = (wm == 4)
    for i, k in enumerate(kids):
        ax.plot([P[0], k[0]], [P[1] - 0.55, k[1] + 0.5], color=GR if (masked or wm == 0) else INK, lw=0.6, ls=(0, (1.5, 1.2)) if masked else '-')
        if i < wm: fc, ec, hh, lw, ls = (COM if drawn_children else COM_L), INK, None, (1.2 if drawn_children else 0.5), '-'
        elif i < rx: fc, ec, hh, lw, ls = 'white', INK, '//////', 0.5, '-'
        else: fc, ec, hh, lw, ls = 'white', GR, None, 0.5, (0, (1.5, 1.2))
        ax.add_patch(Circle(k, 0.5, fc=fc, ec=ec, lw=lw, hatch=hh, ls=ls))
        if labels: txt(ax, k[0], (cy - 0.95) / K, f'c{i+1}')
    ax.add_patch(Circle(P, 0.55, fc=COM_L if drawn_children else COM, ec=INK, lw=0.5 if drawn_children else 1.2))
    txt(ax, P[0], P[1] / K, 'P', color=INK if drawn_children else 'white', weight='bold')
    if masked: txt(ax, P[0] + 0.8, (P[1] + 0.3) / K, '0', color=COM, weight='bold', ha='left')
    by = cy - (2.1 if labels else 1.25); bx0, bx1 = 0.25, 6.25
    if wm: ax.add_patch(Rectangle((bx0, by), (bx1 - bx0) * wm / 4, 0.45, fc=COM_L, lw=0))
    if rx > wm: ax.add_patch(Rectangle((bx0 + (bx1 - bx0) * wm / 4, by), (bx1 - bx0) * (rx - wm) / 4, 0.45, fc='white', lw=0, hatch='//////'))
    ax.add_patch(Rectangle((bx0, by), bx1 - bx0, 0.45, fc='none', ec=INK, lw=0.5)); xm = bx0 + (bx1 - bx0) * wm / 4; ax.plot([xm, xm], [by - 0.25, by + 0.7], color=COM, lw=1.2)
    for j, l in enumerate(lines): txt(ax, 6.9, (py - 0.4 - 0.95 * j) / K, l, ha='left')
txt(ax, 0.1, 20.1, 'P in chunk A; c1–c4 in chunk B', ha='left', color='#555555')
S = save(fig, 'fig_dpc_design', data_axes=[], data='schematic')
print({k: S[k] for k in ('min_font_pt', 'text_overlaps')})
