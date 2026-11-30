"""Window sensitivity (post hoc, descriptive; same statistics as pairs.py): time-averaged PSNR over [3,10] s and [5,10] s
(trapezoid over checkpoints >= start, divided by window length). Condition = (scene, trace, net); bootstrap seed 20261125."""
import csv, collections, numpy as np, sys
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'
CPS = [500, 1000, 1500, 2000, 3000, 4000, 5000, 6500, 8000, 10000]
def win(r, s):
    c = [x for x in CPS if x >= s]; q = [float(r[f'psnr_{x}']) for x in c]; t = np.array(c) / 1000
    return float(np.trapezoid(q, t) / (t[-1] - t[0]))
def run(batch, base, test, s):
    rows = [r for r in csv.DictReader(open(f'{E}/results/{batch}_TRIALS.csv')) if r['valid'] == 'True']
    P = collections.defaultdict(dict)
    for r in rows: P[(r['scene'], r['trace'], r['net'], r['pair'])][r['arm']] = r
    C = collections.defaultdict(list)
    for k, v in P.items():
        if base in v and test in v: C[k[:3]].append(win(v[test], s) - win(v[base], s))
    vs = [np.array(v) for v in C.values()]; cm = np.array([np.median(v) for v in vs]); rng = np.random.default_rng(20261125); bt = []
    for _ in range(4000):
        pick = rng.integers(len(vs), size=len(vs)); bt.append(np.median([np.median(rng.choice(vs[i], size=len(vs[i]))) for i in pick]))
    return np.median(cm), np.percentile(bt, 2.5), np.percentile(bt, 97.5), int((cm > 0).sum()), len(cm), cm.min()
if __name__ == '__main__':
    out = []
    for batch, base, test in [('u1b', 'od', 'ac4'), ('u1b', 'rac4-od-noenh', 'ac4'), ('u1b', 'od', 'rac4-od-noenh'), ('u1', 'od', 'ac4'), ('iv', 'od', 'ac4'), ('iv', 'rac4-od', 'ac4')]:
        for s in (500, 3000, 5000):
            m, lo, hi, k, n, w = run(batch, base, test, s)
            out.append(dict(batch=batch, contrast=f'{test}-{base}', window=f'[{s/1000:g},10] s', median=round(m, 3), ci_lo=round(lo, 3), ci_hi=round(hi, 3), cond_better=f'{k}/{n}', worst_cond=round(w, 3)))
            print(out[-1])
    w = csv.DictWriter(open(f'{E}/results/WINDOW_SENSITIVITY.csv', 'w', newline=''), list(out[0].keys())); w.writeheader(); [w.writerow(o) for o in out]
