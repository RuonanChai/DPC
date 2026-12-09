#!/usr/bin/env python3
"""R-12: read-only replica of analysis/pairs.py (same estimator, same bootstrap seed, auc_psnr only) for contrasts involving the PRoGS-style arms.
Prints to stdout; writes nothing into results/."""
import csv, numpy as np, collections
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'
rows=[r for r in csv.DictReader(open(f'{E}/results/u1_TRIALS.csv')) if r['valid']=='True']
P=collections.defaultdict(dict)
for r in rows: P[(r['scene'],r['trace'],r['net'],r['pair'])][r['arm']]=r
def contrast(base,test,m='auc_psnr'):
    C=collections.defaultdict(list)
    for k,v in sorted(P.items()):
        if base in v and test in v: C[k[:3]].append(float(v[test][m])-float(v[base][m]))
    rng=np.random.default_rng(20261125); vs=[np.array(v) for v in C.values()]; cm=np.array([np.median(v) for v in vs]); bt=[]
    for _ in range(4000):
        pick=rng.integers(len(vs),size=len(vs)); bt.append(np.median([np.median(rng.choice(vs[i],size=len(vs[i]))) for i in pick]))
    sc=collections.defaultdict(list)
    for k,v in C.items(): sc[k[0]].append(float(np.median(v)))
    print(f'{test} - {base}: pairs {sum(len(v) for v in vs)} cond {len(vs)} | median of cond medians {np.median(cm):+.3f} CI[{np.percentile(bt,2.5):+.3f},{np.percentile(bt,97.5):+.3f}] | cond >0 {int((cm>0).sum())}/{len(cm)} | by scene '+' '.join(f'{s} {np.median(x):+.2f}' for s,x in sorted(sc.items())))
for b,t in (('partial','progs-adapt'),('rac4-partial','rac4-progs-adapt'),('od','progs-adapt'),('rac4-od','rac4-progs-adapt'),('od','partial'),('rac4-od','rac4-partial'),('progs-adapt','ac4'),('rac4-progs-adapt','ac4'),('partial','ac4'),('rac4-partial','ac4'),('rac4-od','ac4'),('od','ac4'),('ac4-orig','ac4')):
    contrast(b,t)
