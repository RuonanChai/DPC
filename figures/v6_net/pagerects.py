"""Plot-area rectangles of a figure in coordinates of the saved page (handles savefig.bbox='tight' cropping)."""
import matplotlib
def page_rects(fig, axes):
    r = fig._get_renderer(); fig.draw(r); W, H = fig.get_size_inches()
    if matplotlib.rcParams['savefig.bbox'] == 'tight':
        tb = fig.get_tightbbox(r).padded(matplotlib.rcParams['savefig.pad_inches']); x0, y0, w, h = tb.x0, tb.y0, tb.width, tb.height
    else: x0, y0, w, h = 0, 0, W, H
    out = []
    for a in axes:
        p = a.get_position(); out.append([(p.x0 * W - x0) / w, (p.y0 * H - y0) / h, p.width * W / w, p.height * H / h])
    return out

def text_stats(fig, exclude=()):
    """Smallest font (pt, at figure scale) over visible non-empty texts, and pairs of texts whose boxes overlap by more than 1 px."""
    r = fig._get_renderer(); fig.draw(r); T = []
    for t in fig.findobj(lambda a: hasattr(a, 'get_text') and hasattr(a, 'get_fontsize')):
        if not t.get_visible() or not str(t.get_text()).strip() or t in exclude: continue
        try: bb = t.get_window_extent(r)
        except Exception: continue
        if bb.width > 0: T.append((t, bb))
    ov = []
    for i in range(len(T)):
        for j in range(i + 1, len(T)):
            a, b = T[i][1], T[j][1]
            if min(a.x1, b.x1) - max(a.x0, b.x0) > 1 and min(a.y1, b.y1) - max(a.y0, b.y0) > 1: ov.append((T[i][0].get_text()[:24], T[j][0].get_text()[:24]))
    return (min(t.get_fontsize() for t, _ in T) if T else None), ov
