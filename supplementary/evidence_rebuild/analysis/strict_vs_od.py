"""Strict lookahead (LA-Strict, frozen Spark-OD build 5e273c4e with K=4, strict gate) against Spark-OD in every campaign that
ran both arms. Metric: time-averaged PSNR [0.5,10] s (d_auc_psnr of PAIRS files = test - base, base = od); also 5 s PSNR and FV.
Output: data/strict_vs_od.csv"""
import sys, csv
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/TMM_EVIDENCE_REBUILD_20261130/analysis')
from erlib import *
out = []
for b, nets in (('u1', ['H20']), ('iv', ['IVM', 'IVV']), ('b4', ['H5', 'VAR']), ('b2', ['H20']), ('main', ['H20'])):
    for n in nets:
        rows, p = pairs(b, 'od', 'strict', [n])
        for m in ('d_auc_psnr', 'd_psnr_5000', 'd_fv_ms'):
            cm, C = cond_medians(rows, m)
            if not cm: continue
            lo, hi = boot_ci(C)
            out.append(dict(batch=b, net=n, metric=m, n_conditions=len(cm), n_pairs=len(rows), median=round(float(np.median(list(cm.values()))), 3),
                            ci_lo=round(lo, 3) if lo == lo else '', ci_hi=round(hi, 3) if hi == hi else '',
                            strict_better=sum(v > 0 for v in cm.values()) if m != 'd_fv_ms' else sum(v < 0 for v in cm.values())))
with open(DATA + 'strict_vs_od.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
add_table_prov('data_strict_vs_od', DATA + 'strict_vs_od.csv', [E + f'results/PAIRS_{b}_od_vs_strict.csv' for b in ('u1', 'iv', 'b4', 'b2', 'main')], __file__,
               'median of condition medians of strict - od; two-stage condition bootstrap (seed 20261125) when >= 6 conditions')
for o in out: print(o)
