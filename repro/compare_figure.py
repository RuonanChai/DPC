"""Compare a regenerated figure with the published PDF and classify the difference.

usage: python3 repro/compare_figure.py REF.pdf NEW.pdf [--values REF.values.json NEW.values.json]

Classes (printed on one line; exit status 0 only for the first three):
  IDENTICAL   rasterized pages identical
  FONT_ONLY   same words at the same positions (pdftotext -bbox, tolerance TOL_PT), every pixel outside the word boxes
              identical; differences are confined to glyph rendering (e.g. a different version of the Arial font)
  (values)    if --values is given, the plotted values must be exactly equal (parsed JSON, no tolerance), otherwise FAIL
  CONTENT     words differ or moved, page size or count differ, or any pixel outside the word boxes differs
Needs pdftoppm and pdftotext (poppler) and Pillow."""
import json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageChops

DPI, TOL_PT, PAD_PX = 150, 1.0, 3
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')

def words(pdf, tmp, tag):
    out = os.path.join(tmp, tag + '.html'); subprocess.run(['pdftotext', '-bbox', pdf, out], check=True)
    pages = open(out, encoding='utf-8', errors='replace').read().split('<page ')[1:]
    return [[(m.group(5), *map(float, m.group(1, 2, 3, 4))) for m in WORD.finditer(p)] for p in pages]

def raster(pdf, tmp, tag):
    pre = os.path.join(tmp, tag); subprocess.run(['pdftoppm', '-r', str(DPI), '-png', pdf, pre], check=True)
    fs = sorted(f for f in os.listdir(tmp) if f.startswith(tag + '-') and f.endswith('.png'))
    return [Image.open(os.path.join(tmp, f)).convert('L') for f in fs]

def classify(ref, new):
    with tempfile.TemporaryDirectory() as tmp:
        ra, rb = raster(ref, tmp, 'ref'), raster(new, tmp, 'new')
        if len(ra) != len(rb) or any(a.size != b.size for a, b in zip(ra, rb)): return 'CONTENT', 'page count or size differs'
        if all(ImageChops.difference(a, b).getbbox() is None for a, b in zip(ra, rb)): return 'IDENTICAL', 'rasterized pages identical'
        wa, wb = words(ref, tmp, 'ref'), words(new, tmp, 'new')
        if len(wa) != len(wb): return 'CONTENT', 'text page count differs'
        outside = 0
        for a, b, pa, pb in zip(ra, rb, wa, wb):
            if [w[0] for w in pa] != [w[0] for w in pb]: return 'CONTENT', 'text differs'
            moved = max((abs(x - y) for u, v in zip(pa, pb) for x, y in zip(u[1:], v[1:])), default=0.0)
            if moved > TOL_PT: return 'CONTENT', f'text moved by {moved:.2f} pt'
            mask = Image.new('L', a.size, 0); s = DPI / 72
            for w in pa + pb:
                box = (int(w[1] * s) - PAD_PX, int(w[2] * s) - PAD_PX, int(w[3] * s) + PAD_PX + 1, int(w[4] * s) + PAD_PX + 1)
                mask.paste(255, box)
            d = ImageChops.difference(a, b)
            outside += sum(1 for v, m in zip(d.getdata(), mask.getdata()) if v and not m)
        if outside: return 'CONTENT', f'{outside} pixels differ outside the text'
        return 'FONT_ONLY', 'same text and positions; differences only inside word boxes (glyph rendering)'

def main():
    a = sys.argv[1:]; vals = None
    if '--values' in a: i = a.index('--values'); vals = a[i + 1:i + 3]; a = a[:i]
    cls, why = classify(a[0], a[1]); ok = cls in ('IDENTICAL', 'FONT_ONLY')
    if vals:
        same = json.load(open(vals[0], encoding='utf-8')) == json.load(open(vals[1], encoding='utf-8'))
        why = ('values identical; ' if same else 'VALUES DIFFER; ') + why; ok = ok and same
        if not same: cls = 'VALUES'
    print(f'{cls}: {why}'); sys.exit(0 if ok else 1)

if __name__ == '__main__': main()
