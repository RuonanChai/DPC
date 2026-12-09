"""Fig. 3 (fig_dpc_design): schematic of PD-RAD and DPC, drawn at printed size (7.16 in wide, 1.85 in high). Not data; not to scale.
Checked against the frozen code:
  analysis/repack_rac1.py, analysis/repack_rac4.py: chunk = RAC1 header (template, sub-block length table) + 4,096-splat sub-blocks,
    each with per-column lengths and raw-DEFLATE columns, base region first, enhancement region after it; base = center without its
    lowest byte, alpha 8 bit, rgb, scales, orientation, child_count, child_start; enhancement = center lowest byte, alpha f16, SH.
    The manifest offset/bytes of a chunk cover only its base region (one Range request; chunk 0's prefix rides on the header request).
    The enhancement region is fetched by a separate Range request (acEnhance), only when no visible demand waits.
  fork/build_ac41.py fetchDecodeChunkAC / acCommit / consumeLodTreeUpdates, fork/ac4_core.js AcLod: a sub-block is parsed once its
    bytes are in, decoded in a worker in chunk order, uploaded at page offset 4,096*k; the chunk watermark advances; a parent whose
    children lie in a partially committed chunk has its child count set to 0 until the watermark passes its last child; changed tree
    ranges are released to the renderer at a paced rate, then sorted and drawn; the new LoD state drives the next requests.
All coordinates are in units of 0.1 in of the printed figure (panel (a) is stretched horizontally: its x unit is 0.108 in)."""
import sys
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/figures/v6_net')
from netstyle_v6 import plt, FULL, save
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle
INK, GR, LG = '#1a1a1a', '#8c8c8c', '#e9e9e9'
NET, COM, ENH = '#0072B2', '#D55E00', '#6A3D9A'
COM_L, NET_L, ENH_L = '#f7d3bd', '#d5e6f3', '#e7dcef'
F, FT = 7.0, 8.0
W = [2.62, 2.25, 1.98]; H = 1.85; GAP = 0.1
fig = plt.figure(figsize=(FULL, H)); axs = []; x0 = 0.0
for w in W:
    ax = fig.add_axes([x0 / FULL, 0, w / FULL, 1]); ax.set_xlim(0, w * 10); ax.set_ylim(0, H * 10); ax.axis('off'); axs.append(ax); x0 += w + GAP
def rect(ax, x, y, w, h, fc='white', ec=INK, lw=0.6, **kw): ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, **kw))
def txt(ax, x, y, s, fs=F, **kw):
    kw.setdefault('ha', 'center'); kw.setdefault('va', 'center'); ax.text(x, y, s, fontsize=fs, color=kw.pop('color', INK), **kw)
def arr(ax, a, b, color=INK, lw=0.8, ls='-', ms=7): ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>', mutation_scale=ms, color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0))
def brace(ax, x0, x1, y, s, color=INK, up=True):
    d = 0.3 if up else -0.3; ax.plot([x0, x0, x1, x1], [y, y + d, y + d, y], color=color, lw=0.7)
    txt(ax, (x0 + x1) / 2, y + d + (0.55 if up else -0.6), s, color=color)
def cells(ax, x, y, h, spec, fc, ec=INK, color=INK):
    for name, w in spec:
        rect(ax, x, y, w, h, fc=LG if name in ('H', 'len') else fc, ec=ec); txt(ax, x + w / 2, y + h / 2, name, color=color if name not in ('H', 'len') else INK); x += w
    return x

# (a) data layout
ax = axs[0]; ax.set_xlim(0, 24.2); txt(ax, 0.1, 17.7, '(a) PD-RAD asset layout', fs=FT, ha='left', weight='bold')
txt(ax, 0.1, 16.2, 'RAD chunk, 65,536 splats', ha='left')
xe = cells(ax, 0.1, 13.6, 1.8, [('H', 0.9), ('xyz', 3.2), ('α', 1.6), ('rgb', 2.6), ('scale', 3.1), ('rot', 2.4), ('SH', 3.6), ('child', 3.2)], NET_L)
brace(ax, 0.1, xe, 13.5, 'transfer = decode = commit unit', up=False)
txt(ax, 0.1, 11.25, 'PD-RAD chunk, same splats and order', ha='left')
yb = 7.6; rect(ax, 0.1, yb, 1.0, 1.8, fc=LG); txt(ax, 0.6, yb + 0.9, 'H'); bw = 1.73
for k in range(9): rect(ax, 1.1 + k * bw, yb, bw, 1.8, fc='#eeb08a' if k == 2 else COM_L)
for k, l in ((0, 'b1'), (2, 'bk'), (5, '…'), (8, 'b16')): txt(ax, 1.1 + (k + 0.5) * bw, yb + 0.9, l)
xb = 1.1 + 9 * bw
for k in range(4): rect(ax, xb + k * 1.8, yb, 1.8, 1.8, fc=ENH_L, ec=ENH)
for k, l in ((0, 'e1'), (1, '…'), (3, 'e16')): txt(ax, xb + (k + 0.5) * 1.8, yb + 0.9, l, color=ENH)
brace(ax, 0.1, xb, yb + 1.85, 'base layer: one Range request', color=NET)
brace(ax, xb + 0.15, xb + 7.2, yb + 1.85, 'later, separately', color=ENH)
ZS = 1.3; zr = 0.1 + 15.5 * ZS
ax.plot([1.1 + 2 * bw, 0.1], [yb, 5.85], color=GR, lw=0.5, ls=(0, (2, 1.5))); ax.plot([1.1 + 3 * bw, zr], [yb, 5.85], color=GR, lw=0.5, ls=(0, (2, 1.5)))
txt(ax, 0.1, 6.65, 'bk: 4,096 splats, decode and commit unit', ha='left', color=COM, bbox=dict(fc='white', ec='none', pad=0.4))
cells(ax, 0.1, 4.1, 1.7, [(n, w * ZS) for n, w in [('len', 1.6), ('xyz', 2.4), ('α8', 1.8), ('rgb', 2.2), ('scale', 2.6), ('rot', 2.0), ('child', 2.9)]], COM_L)
xe2 = cells(ax, 0.1, 1.9, 1.7, [(n, w * ZS) for n, w in [('len', 1.6), ('xyz lsb', 3.0), ('α16', 2.3), ('SH', 3.4)]], ENH_L, ec=ENH, color=ENH)
txt(ax, xe2 + 0.5, 2.75, 'ek: exact remainder', ha='left', color=ENH)
txt(ax, 0.1, 0.75, 'bk + ek = original columns; child: LoD tree', ha='left')

# (b) sequence diagram, time runs downward
ax = axs[1]; txt(ax, 0.1, 17.7, '(b) Progressive commit', fs=FT, ha='left', weight='bold')
LN = [('Network', 2.9, NET), ('Decode', 8.6, INK), ('Commit', 14.3, COM), ('Render', 21.3, INK)]
for name, x, c in LN:
    txt(ax, x, 16.25, name, color=c, weight='bold'); ax.plot([x, x], [15.6, 0.8], color=GR, lw=0.6, ls=(0, (2, 1.5)))
def msg(y, a, b, label, color=INK, ls='-'):
    xa, xb_ = LN[a][1], LN[b][1]; arr(ax, (xa, y), (xb_, y), color=color, ls=ls); txt(ax, (xa + xb_) / 2, y + 0.55, label, color=color)
rect(ax, 2.6, 6.3, 0.6, 14.8 - 6.3, fc=NET_L, ec=NET, lw=0.6); txt(ax, 2.25, 10.5, 'one base transfer', color=NET, rotation=90, ha='right')
msg(14.8, 3, 0, 'Range request, base layer')
for y0, k in ((13.15, 1), (9.15, 2)):
    msg(y0, 0, 1, f'bytes of b{k}', color=NET); rect(ax, 8.3, y0 - 1.2, 0.6, 1.2, fc='white', ec=INK, lw=0.6)
    msg(y0 - 1.2, 1, 2, f'decoded b{k}'); rect(ax, 14.0, y0 - 2.1, 0.6, 0.9, fc=COM_L, ec=COM, lw=0.6)
    txt(ax, 14.75, y0 - 1.9, f'page offset {"0" if k == 1 else "4,096"}', ha='left', color=COM); txt(ax, 14.75, y0 - 2.8, f'watermark {4096 * k:,}', ha='left', color=COM)
txt(ax, 2.9, 5.6, '⋮', fs=9); txt(ax, 8.6, 5.6, '⋮', fs=9)
msg(4.75, 2, 3, 'paced LoD update', color=COM)
rect(ax, 20.7, 2.7, 1.2, 1.4, fc='white', ec=INK, lw=0.7); txt(ax, 20.3, 3.4, 'sort, draw', ha='right')
msg(1.45, 3, 0, 'new LoD state drives new requests', color=GR, ls=(0, (3, 2)))
ax.annotate('', (0.35, 1.6), (0.35, 14.8), arrowprops=dict(arrowstyle='-|>', color=GR, lw=0.7, mutation_scale=7)); txt(ax, 0.55, 3.6, 'time', color=GR, rotation=90, ha='left')

# (c) dependency-consistent refinement: three stages side by side, then the meaning of the three states
ax = axs[2]; txt(ax, 0.1, 17.7, '(c) Dependency-consistent refinement', fs=FT, ha='left', weight='bold')
for i, (lab, fc, h, lw) in enumerate([('received', 'white', '//////', 0.5), ('committed', COM_L, None, 0.5), ('drawn', COM, None, 1.2)]):
    lx = 0.4 + i * 6.4; ax.add_patch(Circle((lx + 0.42, 16.25), 0.42, fc=fc, ec=INK, lw=lw, hatch=h)); txt(ax, lx + 1.05, 16.25, lab, ha='left')
txt(ax, 0.1, 15.05, 'P in chunk A, c1–c4 in chunk B; bar: prefix', ha='left', color='#555555')
txt(ax, 0.1, 14.15, 'of B committed, tick: watermark', ha='left', color='#555555')
stages = [(3.25, 0, 1, False, ('1  B arriving:', 'P drawn')), (9.85, 2, 3, True, ('2  c1, c2 in:', 'P masked (0)')), (16.45, 4, 4, False, ('3  past c4:', 'unmask, refine'))]
for cx, wm, rx, masked, lines in stages:
    P = (cx, 12.45); cy = 10.25; kids = [(cx - 2.1 + 1.4 * i, cy) for i in range(4)]; drawn_children = (wm == 4)
    for i, k in enumerate(kids):
        ax.plot([P[0], k[0]], [P[1] - 0.5, k[1] + 0.45], color=GR if (masked or wm == 0) else INK, lw=0.6, ls=(0, (1.5, 1.2)) if masked else '-')
        if i < wm: fc, ec, hh, lw, ls = (COM if drawn_children else COM_L), INK, None, (1.2 if drawn_children else 0.5), '-'
        elif i < rx: fc, ec, hh, lw, ls = 'white', INK, '//////', 0.5, '-'
        else: fc, ec, hh, lw, ls = 'white', GR, None, 0.5, (0, (1.5, 1.2))
        ax.add_patch(Circle(k, 0.45, fc=fc, ec=ec, lw=lw, hatch=hh, ls=ls))
    ax.add_patch(Circle(P, 0.5, fc=COM_L if drawn_children else COM, ec=INK, lw=0.5 if drawn_children else 1.2))
    txt(ax, P[0], P[1], 'P', color=INK if drawn_children else 'white', weight='bold')
    if masked: txt(ax, P[0] + 0.75, P[1] + 0.3, '0', color=COM, weight='bold', ha='left')
    bx0, bx1, by = cx - 2.6, cx + 2.6, 8.85
    if wm: rect(ax, bx0, by, (bx1 - bx0) * wm / 4, 0.45, fc=COM_L, lw=0)
    if rx > wm: rect(ax, bx0 + (bx1 - bx0) * wm / 4, by, (bx1 - bx0) * (rx - wm) / 4, 0.45, fc='white', lw=0, hatch='//////')
    rect(ax, bx0, by, bx1 - bx0, 0.45, fc='none', lw=0.5); xm = bx0 + (bx1 - bx0) * wm / 4; ax.plot([xm, xm], [by - 0.25, by + 0.7], color=COM, lw=1.2)
    for j, l in enumerate(lines): txt(ax, cx, 7.75 - 0.9 * j, l)
txt(ax, 0.1, 5.0, 'received: bytes buffered, not decodable yet', ha='left')
txt(ax, 0.1, 4.1, 'committed: decoded and in its GPU page', ha='left')
txt(ax, 0.1, 3.2, 'drawn: in the cut sorted after a tree update', ha='left')
txt(ax, 0.1, 1.9, 'c1–c4 left to right in each stage', ha='left', color='#555555')
S = save(fig, 'fig_dpc_design', data_axes=[], data='schematic')
print({k: S[k] for k in ('min_font_pt', 'text_overlaps')})
