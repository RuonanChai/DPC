# same estimator as analysis/equal_bytes.py, extended to other baselines; read-only
import csv, json, collections, numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
CPS=[500,1000,1500,2000,3000,4000,5000,6500,8000,10000]
def cb(batch,tid):
    R=json.load(open(f'{E}runs/{batch}/{tid}/R.json')); n=json.load(open(f'{E}runs/{batch}/{tid}/net.json')); tw=R['t0_wall']
    b=np.array(n['bytes'],float); t=b[:,0]-tw; o=np.argsort(t); t,k=t[o],np.cumsum(b[o,2])
    return [float(k[t<=c][-1]) if (t<=c).any() else 0.0 for c in CPS]
def boot(vs):
    rng=np.random.default_rng(20261125); bt=[]
    for _ in range(4000):
        pick=rng.integers(len(vs),size=len(vs)); bt.append(np.median([np.median(rng.choice(vs[i],size=len(vs[i]))) for i in pick]))
    return np.percentile(bt,[2.5,97.5])
for batch,A,B,lo in [('u1b','ac4','od',0),('u1b','ac4','od',4),('u1b','ac4','rac4-od-noenh',0),('opt','ac4','od-opt',0),('abl2','ac4','ac4-noprefix',0)]:
    T=[r for r in csv.DictReader(open(f'{E}results/{batch}_TRIALS.csv')) if r['valid']=='True']
    P=collections.defaultdict(dict)
    for r in T: P[(r['scene'],r['trace'],r['net'],r['pair'])][r['arm']]=r
    eq=collections.defaultdict(list); ncp=0
    for k,v in P.items():
        if A not in v or B not in v: continue
        a,o=v[A],v[B]; ba,bo=cb(batch,a['id']),cb(batch,o['id'])
        pa=[float(a[f'psnr_{c}']) for c in CPS]; po=[float(o[f'psnr_{c}']) for c in CPS]
        bm=np.maximum.accumulate(bo); d=[]
        for i,(Bv,p) in enumerate(zip(ba,pa)):
            if i<lo: continue
            if bm[0]<=Bv<=bm[-1] and Bv>0: d.append(p-float(np.interp(Bv,bm,po)))
        ncp+=len(d)
        if d: eq[k[:3]].append(float(np.mean(d)))
    vs=[np.array(x) for x in eq.values()]; cm=[np.median(x) for x in vs]; l,h=boot(vs)
    print(f'{batch} {A} vs {B} {"[3,10]s" if lo else "all cps"}: equal-bytes dPSNR {np.median(cm):.2f} [{l:.2f},{h:.2f}] {sum(c>0 for c in cm)}/{len(cm)}, checkpoints used {ncp}')
