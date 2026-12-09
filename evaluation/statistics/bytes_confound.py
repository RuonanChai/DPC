"""Offline, read-only, descriptive. Byte-confound checks for Ooi's comment on V.A."""
import csv, json, collections, numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
CPS=[500,1000,1500,2000,3000,4000,5000,6500,8000,10000]
def cum(batch,tid):
    R=json.load(open(f'{E}runs/{batch}/{tid}/R.json')); n=json.load(open(f'{E}runs/{batch}/{tid}/net.json')); tw=R['t0_wall']
    b=np.array(n['bytes'],float); t=b[:,0]-tw; o=np.argsort(t); t,k=t[o],np.cumsum(b[o,2])
    pre=float(k[t<=0][-1]) if (t<=0).any() else 0.0
    return [float(k[t<=c][-1]) if (t<=c).any() else 0.0 for c in CPS], pre
def tavg(p): return np.trapz(p,CPS)/9500
def run(batch,A,B):
    T=[r for r in csv.DictReader(open(f'{E}results/{batch}_TRIALS.csv')) if r['valid']=='True']
    P=collections.defaultdict(dict)
    for r in T: P[(r['scene'],r['trace'],r['net'],r['pair'])][r['arm']]=r
    rows=[]; cp_le=[]; cond_le=collections.defaultdict(list); cond_d=collections.defaultdict(list); cond_b=collections.defaultdict(list)
    shift=collections.defaultdict(list)
    for k,v in P.items():
        if A not in v or B not in v: continue
        a,b=v[A],v[B]; ba,pa_=cum(batch,a['id']); bb,pb_=cum(batch,b['id'])
        pa=np.array([float(a[f'psnr_{c}']) for c in CPS]); pb=np.array([float(b[f'psnr_{c}']) for c in CPS])
        cond_d[k[:3]].append(tavg(pa)-tavg(pb)); cond_b[k[:3]].append(ba[-1]/bb[-1]-1)
        rows.append((ba[-1]/bb[-1]-1, tavg(pa)-tavg(pb), pa_-pb_))
        # same checkpoint (same pose), DPC received <= baseline bytes
        for i,c in enumerate(CPS):
            if ba[i]<=bb[i] and ba[i]>0: cp_le.append(pa[i]-pb[i]); cond_le[k[:3]].append(pa[i]-pb[i])
        # generous bound: give B a time advance equal to A's extra bytes at link rate of B's own average rate
        rateB=bb[-1]/10000.0; dt=max(0.0,(ba[-1]-bb[-1])/rateB)
        pb_shift=np.interp(np.array(CPS)+dt,CPS,pb)  # B evaluated later on its own curve, capped at 10 s
        shift[k[:3]].append(tavg(pb_shift)-tavg(pb))
    rel=np.array([r[0] for r in rows]); dp=np.array([r[1] for r in rows]); pre=np.array([r[2] for r in rows])
    from scipy.stats import spearmanr
    rho=spearmanr(rel,dp)
    X=np.c_[np.ones_like(rel),rel]; coef=np.linalg.lstsq(X,dp,rcond=None)[0]
    cm=lambda D:[np.median(x) for x in D.values()]
    print(f'== {batch}: {A} vs {B}, pairs={len(rows)}, conditions={len(cond_d)}')
    print(f'  rel bytes 10s: cond-median {np.median(cm(cond_b))*100:.2f}%  pair range {rel.min()*100:.1f}..{rel.max()*100:.1f}%  pre-t0 byte diff median {np.median(pre)/1e6:.2f} MB')
    print(f'  dPSNR tavg cond-median {np.median(cm(cond_d)):.2f}; spearman(dBytes,dPSNR) pairs rho={rho.correlation:.2f} p={rho.pvalue:.2f}; OLS intercept at 0 extra bytes {coef[0]:.2f} dB, slope {coef[1]/100:.3f} dB per %')
    if cp_le: print(f'  same-pose checkpoints with A bytes <= B bytes: n={len(cp_le)} in {len(cond_le)} conds; median dPSNR {np.median(cp_le):.2f}, A better in {np.mean(np.array(cp_le)>0)*100:.0f}%')
    print(f'  B granted its byte deficit as a time advance on its own curve: gain {np.median(cm(shift)):.2f} dB (cond median), max cond {max(cm(shift)):.2f}')
run('u1b','ac4','od'); run('u1b','ac4','rac4-od-noenh'); run('u1b','rac4-od','rac4-od-noenh'); run('opt','ac4','od-opt'); run('abl2','ac4','ac4-noprefix')
