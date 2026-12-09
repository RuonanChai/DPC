"""Whole-session frame-interval p95 of DPC minus Spark-OD from the frozen scorer's per-pair values (results/PAIRS_*_od_vs_ac4.csv,
column d_dt_p95, all frames after t0), aggregated with the two estimators of D-019: primary = median of condition medians,
auxiliary = median over all pairs. Read-only; no scorer or pairing script is run. Output: data/framecost_whole_scorer_r16.csv."""
import sys, os, csv, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from erlib_r16 import E, DATA, pairs, fnum
out = []
for batch, net in (('u1b', 'H20'), ('bw', 'B30'), ('bw', 'B50'), ('bw', 'B80')):
    rows, p = pairs(batch, 'od', 'ac4', [net])
    C = collections.defaultdict(list)
    for r in rows:
        v = fnum(r['d_dt_p95'])
        if not np.isnan(v): C[(r['scene'], r['trace'], r['net'])].append(v)
    allp = [x for v in C.values() for x in v]
    out.append(dict(batch=batch, net=net, n_conditions=len(C), n_pairs=len(allp), primary=float(np.median([np.median(v) for v in C.values()])),
                    auxiliary=float(np.median(allp)), source=os.path.relpath(p, E)))
with open(DATA + 'framecost_whole_scorer_r16.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
for o in out: print(o)
