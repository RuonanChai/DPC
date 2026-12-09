#!/usr/bin/env python3
"""R15 Task 2g (read-only, independent): frame-interval p95 cost DPC - Spark-OD at B30/B50/B80 (batch bw), whole session and first
10 s, from raw runs/bw/<id>/R.json 'frames' (field 0 = t ms since t0, field 1 = rAF interval ms, field 8 = capture flag).
Primary = median of condition medians; auxiliary = median of pairs. Also stored d_dt_p95 in results/PAIRS_bw_od_vs_ac4.csv. Output t2g.txt."""
import json, glob, os, sys, csv, collections, numpy as np
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'; OUT = sys.argv[1]; L = []
def P(*a): s = ' '.join(str(x) for x in a); L.append(s); print(s)
T = collections.defaultdict(dict)
for f in glob.glob(E + 'runs/bw/*/R.json'):
    d = json.load(open(os.path.dirname(f) + '/DONE.json'))
    if d['arm'] not in ('od', 'ac4') or d.get('error'): continue
    F = json.load(open(f)).get('frames') or []
    t = np.array([x[0] for x in F], float); dt = np.array([x[1] for x in F], float); cap = np.array([x[8] for x in F])
    res = {}
    for mn, m in (('all', np.ones(len(F), bool)), ('nocap', cap == 0)):
        res[('whole', mn)] = np.percentile(dt[m & (t > 0)], 95); res[('first10', mn)] = np.percentile(dt[m & (t > 0) & (t <= 10000)], 95)
        res[('first10_ge0', mn)] = np.percentile(dt[m & (t >= 0) & (t < 10000)], 95)
    T[(d['scene'], d['trace'], d['net'], d['rep'])][d['arm']] = res
valid = {(r['scene'], r['trace'], r['net'], int(r['pair'].split('-r')[-1])) for r in csv.DictReader(open(E + 'results/PAIRS_bw_od_vs_ac4.csv'))}
for net in ('B30', 'B50', 'B80'):
    for key in (('whole', 'all'), ('whole', 'nocap'), ('first10', 'all'), ('first10', 'nocap'), ('first10_ge0', 'all')):
        C = collections.defaultdict(list)
        for k, v in T.items():
            if k[2] == net and k in valid and 'od' in v and 'ac4' in v: C[k[:2]].append(v['ac4'][key] - v['od'][key])
        allp = [x for v in C.values() for x in v]
        P(f'{net} {key[0]:11s} {key[1]:5s} conds {len(C)} pairs {len(allp)} primary {np.median([np.median(v) for v in C.values()]):.3f} aux {np.median(allp):.3f}  by condition { {"/".join(k): round(float(np.median(v)),2) for k, v in C.items()} }')
    R = [r for r in csv.DictReader(open(E + 'results/PAIRS_bw_od_vs_ac4.csv')) if r['net'] == net]; C = collections.defaultdict(list)
    for r in R: C[(r['scene'], r['trace'])].append(float(r['d_dt_p95']))
    P(f'{net} stored PAIRS d_dt_p95: primary {np.median([np.median(v) for v in C.values()]):.4f} aux {np.median([float(r["d_dt_p95"]) for r in R]):.4f} pairs {len(R)}')
open(OUT + '/t2g.txt', 'w').write('\n'.join(L) + '\n')
