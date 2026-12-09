"""Re-chunking control: Spark-OD on the native asset re-chunked to 16,384 splats with cache bypass (od16k-ns) and cache bypass alone
(od-ns), against Spark-OD. Batches main (H20, 3 reps) and b2 (H20, 2 reps). Output data/rechunk.csv"""
import sys, csv
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/TMM_EVIDENCE_REBUILD_20261130/analysis')
from erlib import *
out = []
for b, test in (('main', 'od16k-ns'), ('main', 'od-ns'), ('b2', 'od16k-ns')):
    rows, p = pairs(b, 'od', test)
    for m in ('d_auc_psnr', 'd_psnr_5000', 'd_fv_ms', 'd_q10', 'd_mb_10s', 'd_reqs'):
        cm, C = cond_medians(rows, m)
        if not cm: continue
        lo, hi = boot_ci(C)
        out.append(dict(batch=b, test=test, metric=m, n_conditions=len(cm), n_pairs=len(rows), median=round(float(np.median(list(cm.values()))), 3),
                        ci_lo=round(lo, 3), ci_hi=round(hi, 3), positive=sum(v > 0 for v in cm.values())))
with open(DATA + 'rechunk.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
add_table_prov('data_rechunk', DATA + 'rechunk.csv', [E + 'results/PAIRS_main_od_vs_od16k-ns.csv', E + 'results/PAIRS_main_od_vs_od-ns.csv', E + 'results/PAIRS_b2_od_vs_od16k-ns.csv'], __file__,
               'median of condition medians, test - od; two-stage condition bootstrap')
for o in out: print(o)
