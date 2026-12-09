"""Pipeline-idle evidence of Spark-OD, separate from payload arrival gaps.

The frozen Spark build (5e273c4e) integrates, at every driveFetchers() call and for every arm including OD (K=0), the time in
which the strict gate condition holds (fully_idle_eligible_time_ms: no visible chunk pending and no fetcher active), the time in
which a partial-idle gate would admit (partial_idle_opportunity_time_ms: no visible chunk pending and a free slot), the unused
slot integral (unused_slot_integral_ms) and the fetcher occupancy integral. Integrals cover the whole session (about 20 s) and are
sampled at drive calls (right-endpoint rule), so they are approximations. Output: data/pipeline_idle_od.csv (per run) and a
per-network summary printed and written to data/pipeline_idle_summary.csv.
"""
import sys, json, glob, os, csv, collections, numpy as np
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/TMM_EVIDENCE_REBUILD_20261130/analysis')
from erlib import E, DATA
KEYS = ('fully_idle_eligible_time_ms', 'partial_idle_opportunity_time_ms', 'unused_slot_integral_ms', 'fetcher_occupancy_time_ms', 'foreground_block_duration_ms')
rows = []
for batch in ('u1', 'u1b', 'b2', 'iv', 'b4', 'bw', 'u0', 'opt'):
    for f in glob.glob(f'{E}runs/{batch}/*/R.json'):
        d = json.load(open(os.path.dirname(f) + '/DONE.json'))
        if d['arm'] not in ('od', 'strict') or d.get('error'): continue
        R = json.load(open(f)); s = R.get('sdl') or {}
        if not any(k in s for k in KEYS): continue
        F = R.get('frames') or []
        span = (F[-1][0] - F[0][0]) if len(F) > 1 else np.nan
        row = dict(batch=batch, arm=d['arm'], net=d['net'], scene=d['scene'], trace=d['trace'], rep=d['rep'], session_ms=span)
        for k in KEYS: row[k] = s.get(k, '')
        rows.append(row)
with open(DATA + 'pipeline_idle_od.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
summ = []
for (b, arm, net), S in sorted(collections.defaultdict(list, {k: [r for r in rows if (r['batch'], r['arm'], r['net']) == k] for k in {(r['batch'], r['arm'], r['net']) for r in rows}}).items()):
    def med(k):
        v = [float(r[k]) / float(r['session_ms']) for r in S if r[k] not in ('', None) and r['session_ms'] == r['session_ms'] and float(r['session_ms']) > 0]
        return round(float(np.median(v)), 4) if v else ''
    summ.append(dict(batch=b, arm=arm, net=net, runs=len(S), strict_gate_eligible_frac=med('fully_idle_eligible_time_ms'),
                     partial_idle_opportunity_frac=med('partial_idle_opportunity_time_ms'), unused_slot_integral_over_session=med('unused_slot_integral_ms'),
                     fetcher_occupancy_over_session=med('fetcher_occupancy_time_ms'), foreground_block_frac=med('foreground_block_duration_ms')))
with open(DATA + 'pipeline_idle_summary.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, summ[0].keys()); w.writeheader(); w.writerows(summ)
for s in summ: print(s)
