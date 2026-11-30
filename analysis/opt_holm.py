"""Holm over the 3 preregistered secondary contrasts of PREREG_OPT_OD: bootstrap (same estimator as pairs.py) percentile intervals at
the Holm-adjusted levels; a contrast is declared only if its interval at its adjusted level excludes 0."""
import csv, collections, numpy as np, json
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
R = [r for r in csv.DictReader(open(E + 'results/opt_TRIALS.csv')) if r['valid'] == 'True']
P = collections.defaultdict(dict)
for r in R: P[(r['scene'], r['trace'], r['net'], r['pair'])][r['arm']] = float(r['auc_psnr'])
def boot(a, b):
    vs = [np.array([v[b] - v[a]]) for v in P.values()]; cm = np.array([x[0] for x in vs]); rng = np.random.default_rng(20261125); bt = []
    for _ in range(4000):
        pick = rng.integers(len(vs), size=len(vs)); bt.append(np.median([vs[i][0] for i in pick]))
    bt = np.array(bt); p = 2 * min((bt <= 0).mean(), (bt >= 0).mean()); return float(np.median(cm)), bt, max(p, 1 / 4000)
S = [('od', 'od-opt'), ('rac4-od-noenh', 'ac4'), ('rac4-od-noenh', 'od-opt')]
res = []
for a, b in S:
    m, bt, p = boot(a, b); res.append([f'{b} - {a}', m, p, bt])
res.sort(key=lambda x: x[2]); out = []; stop = False
for i, (n, m, p, bt) in enumerate(res):
    alpha = 0.05 / (len(res) - i); lo, hi = np.percentile(bt, [100 * alpha / 2, 100 * (1 - alpha / 2)]); rej = (not stop) and (lo > 0 or hi < 0)
    if not rej: stop = True
    out.append(dict(contrast=n, median=round(m, 3), boot_p=round(p, 4), holm_alpha=round(alpha, 4), ci_lo=round(lo, 3), ci_hi=round(hi, 3), declared=bool(rej)))
for o in out: print(o)
m, bt, p = boot('od-opt', 'ac4'); print('primary ac4 - od-opt', round(m, 3), 'CI95', np.percentile(bt, [2.5, 97.5]).round(3))
json.dump(out, open(E + 'results/opt_holm.json', 'w'), indent=1)
