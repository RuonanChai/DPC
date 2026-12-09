"""Enhancement data received in the first ten seconds per batch, link and arm (audits/G_model/TRIAL_MEASURES.csv, column
enh_mb_10, MB). Read-only summary for Table E6 and Section 5 of the Extended Report (R16). Arms: ac4 = DPC (AC4.1 except in
batches abl and main, which ran the preceding AC4 build), rac4-od = PD-OD+E, ac4-noprefix = whole-chunk variant,
rac4-od-noenh = PD-OD (enh: false). Output: data/enh_mb_10_r16.csv."""
import sys, os, csv, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from erlib_r16 import E, DATA, fnum
SRC = E + 'audits/G_model/TRIAL_MEASURES.csv'
G = collections.defaultdict(list)
for r in csv.DictReader(open(SRC)):
    if r['arm'] in ('ac4', 'rac4-od', 'ac4-noprefix', 'rac4-od-noenh'):
        G[(r['batch'], r['net'], r['arm'])].append(fnum(r['enh_mb_10']))
out = []
for (b, n, a), v in sorted(G.items()):
    v = np.array(v); f = v[~np.isnan(v)]
    out.append(dict(batch=b, net=n, arm=a, trials=len(v), trials_with_enh=int((f > 0).sum()), median_mb=round(float(np.median(f)), 3),
                    max_mb=round(float(f.max()), 3), missing=int(np.isnan(v).sum())))
with open(DATA + 'enh_mb_10_r16.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
for o in out: print(o)
