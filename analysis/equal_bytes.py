"""Transfer overhead and equal-received-bytes quality (post hoc, descriptive; existing frozen data only).
(1) relative paired difference of payload bytes received in [0,10] s (score.py mb_10s), condition median.
(2) equal-byte PSNR: for each DPC checkpoint c, B = DPC cumulative received bytes at c; OD PSNR at the moment OD had received B bytes
    is interpolated on OD's (cumulative bytes, PSNR) checkpoint curve; difference averaged over checkpoints whose B lies inside OD's range.
Unit of summary: condition (median of pair values); condition bootstrap 4000, seed 20261125."""
import csv, json, collections, numpy as np, sys
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
CPS = [500, 1000, 1500, 2000, 3000, 4000, 5000, 6500, 8000, 10000]
def cumbytes(batch, tid):
    R = json.load(open(f'{E}runs/{batch}/{tid}/R.json')); n = json.load(open(f'{E}runs/{batch}/{tid}/net.json')); tw = R['t0_wall']
    b = np.array(n['bytes'], float); t = b[:, 0] - tw; o = np.argsort(t); t, k = t[o], np.cumsum(b[o, 2])
    return [float(k[t <= c][-1]) if (t <= c).any() else 0.0 for c in CPS]
def boot(vs):
    rng = np.random.default_rng(20261125); bt = []
    for _ in range(4000):
        pick = rng.integers(len(vs), size=len(vs)); bt.append(np.median([np.median(rng.choice(vs[i], size=len(vs[i]))) for i in pick]))
    return np.percentile(bt, [2.5, 97.5])
out = {}
for batch in ('u1b', 'opt'):
    T = [r for r in csv.DictReader(open(f'{E}results/{batch}_TRIALS.csv')) if r['valid'] == 'True']
    P = collections.defaultdict(dict)
    for r in T: P[(r['scene'], r['trace'], r['pair'])][r['arm']] = r
    rel = collections.defaultdict(list); eqb = collections.defaultdict(list)
    for k, v in P.items():
        if 'od' not in v or 'ac4' not in v: continue
        a, o = v['ac4'], v['od']
        rel[k[:2]].append(float(a['mb_10s']) / float(o['mb_10s']) - 1)
        ba, bo = cumbytes(batch, a['id']), cumbytes(batch, o['id'])
        pa = [float(a[f'psnr_{c}']) for c in CPS]; po = [float(o[f'psnr_{c}']) for c in CPS]
        bo_m = np.maximum.accumulate(bo); d = []
        for B, p in zip(ba, pa):
            if bo_m[0] <= B <= bo_m[-1] and B > 0: d.append(p - float(np.interp(B, bo_m, po)))
        if d: eqb[k[:2]].append(float(np.mean(d)))
    for name, C in (('rel_bytes_10s', rel), ('equal_bytes_dPSNR', eqb)):
        vs = [np.array(x) for x in C.values()]; cm = [np.median(x) for x in vs]; lo, hi = boot(vs)
        out[f'{batch}:{name}'] = dict(median=round(float(np.median(cm)), 4), ci=[round(float(lo), 4), round(float(hi), 4)], better=f'{sum(c > 0 for c in cm)}/{len(cm)}')
        print(batch, name, out[f'{batch}:{name}'])
json.dump(out, open(E + 'results/EQUAL_BYTES.json', 'w'), indent=1)
