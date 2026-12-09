"""R16 copy of TMM_EVIDENCE_REBUILD_20261130/analysis/framecost_windows.py, identical computation, but the outputs are
kept UNROUNDED (data/framecost_windows_unrounded_r16.csv) so that Table E7 can be rounded once to two decimals from the
unrounded values; the script asserts that rounding to three decimals reproduces the frozen data/framecost_windows.csv.
It also records the number of frames per trial-bin threshold of the workload-matched input (>= 30 frames per arm).

Frame-interval p95 cost of DPC over Spark-OD by window and aggregation level (offline, frozen raw R.json frame logs of
batches u1b and bw; no new trials).

Per trial: p95 of rAF intervals over (a) the whole recorded session and (b) the first ten seconds after t0, with and
without frames that carry a capture (field 8 != 0). Pairs are matched by scene, trajectory, network and repetition.
Two estimators are reported (D-019): primary = median of condition medians; auxiliary = median over all pairs.
The workload-matched cost (gputime/WORKLOAD_MATCHED_FRAMES.csv, trial x active-splat bin) is re-aggregated the same way.
Output: data/framecost_windows.csv (one row per network x window x capture-mask x estimator).
"""
import sys, json, glob, os, csv, collections, numpy as np
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from erlib_r16 import E, DATA

T = collections.defaultdict(dict)
for batch in ('u1b', 'bw'):
    for f in glob.glob(f'{E}runs/{batch}/*/R.json'):
        d = json.load(open(os.path.dirname(f) + '/DONE.json'))
        if d['arm'] not in ('od', 'ac4') or d.get('error'): continue
        F = json.load(open(f)).get('frames') or []
        if not F: continue
        t = np.array([x[0] for x in F], float); dt = np.array([x[1] for x in F], float); cap = np.array([x[8] for x in F])
        res = {}
        for mask_name, m in (('all_frames', np.ones(len(F), bool)), ('no_capture_frames', cap == 0)):
            res[('whole', mask_name)] = float(np.percentile(dt[m & (t > 0)], 95))
            res[('first10s', mask_name)] = float(np.percentile(dt[m & (t > 0) & (t <= 10000)], 95))
        T[(batch, d['scene'], d['trace'], d['net'], str(d['rep']))][d['arm']] = res
# validity filter: use only pairs present in the frozen PAIRS files
valid = set()
for batch in ('u1b', 'bw'):
    for r in csv.DictReader(open(f'{E}results/PAIRS_{batch}_od_vs_ac4.csv')):
        valid.add((batch, r['scene'], r['trace'], r['net'], r['pair'].split('-r')[-1]))
out = []
for net in ('H20', 'B30', 'B50', 'B80'):
    for win in ('whole', 'first10s'):
        for mask in ('all_frames', 'no_capture_frames'):
            C = collections.defaultdict(list)
            for k, v in T.items():
                if k[3] != net or k not in valid or 'od' not in v or 'ac4' not in v: continue
                C[k[1:4]].append(v['ac4'][(win, mask)] - v['od'][(win, mask)])
            if not C: continue
            allp = [x for v in C.values() for x in v]
            out.append(dict(net=net, window=win, frames=mask, n_conditions=len(C), n_pairs=len(allp),
                            primary_median_of_condition_medians=float(np.median([np.median(v) for v in C.values()])),
                            auxiliary_median_of_pairs=float(np.median(allp))))
W = list(csv.DictReader(open(E + 'gputime/WORKLOAD_MATCHED_FRAMES.csv')))
for net in ('H20', 'B30', 'B50', 'B80'):
    C = collections.defaultdict(list)
    for r in W:
        if r['net'] == net and r['contrast'] == 'ac4-od': C[(r['scene'], r['trace'])].append(float(r['d_p95']))
    allb = [x for v in C.values() for x in v]
    out.append(dict(net=net, window='workload_matched_bins', frames='no_capture_frames', n_conditions=len(C), n_pairs=len(allb),
                    primary_median_of_condition_medians=float(np.median([np.median(v) for v in C.values()])),
                    auxiliary_median_of_pairs=float(np.median(allb)), min_frames_per_arm=min(min(int(r['n_frames_a']), int(r['n_frames_b'])) for r in W if r['net'] == net and r['contrast'] == 'ac4-od')))
keys = sorted({k for o in out for k in o}, key=lambda k: list(out[-1].keys()).index(k))
with open(DATA + 'framecost_windows_unrounded_r16.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(out)
FROZ = list(csv.DictReader(open(E + 'TMM_EVIDENCE_REBUILD_20261130/data/framecost_windows.csv')))
assert len(FROZ) == len(out)
for o, r in zip(out, FROZ):
    assert (o['net'], o['window'], o['frames'], str(o['n_conditions']), str(o['n_pairs'])) == (r['net'], r['window'], r['frames'], r['n_conditions'], r['n_pairs'])
    assert abs(round(o['primary_median_of_condition_medians'], 3) - float(r['primary_median_of_condition_medians'])) < 1e-9, (o, r)
    assert abs(round(o['auxiliary_median_of_pairs'], 3) - float(r['auxiliary_median_of_pairs'])) < 1e-9, (o, r)
print('frozen framecost_windows.csv reproduced at 3 decimals')
for o in out: print(o)
