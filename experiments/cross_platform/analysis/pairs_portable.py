"""Paired analysis. usage: pairs.py <runs_subdir[,sub2]> <base_arm> <test_arm> [--prim auc_psnr]"""
import sys,csv,json,numpy as np,collections
import os as _os; E=_os.environ.get('DLS_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); subs,base,test=sys.argv[1:4]
rows=[r for s in subs.split(',') for r in csv.DictReader(open(f'{E}/results/{s}_TRIALS.csv')) if r['valid']=='True']
M=[('auc_psnr',1),('psnr_5000',1),('auc_psnr_5',1),('min_psnr',1),('psnr_1000',1),('psnr_2000',1),('psnr_3000',1),('psnr_10000',1),('auc_ssim',1),('auc_lpips',-1),('ssim_5000',1),('lpips_5000',-1),('fv_ms',-1),('q5',1),('q10',1),('dt_p95',-1),('dt_p99',-1),('dt_max',-1),('jank50',-1),('mb_5s',0),('mb_10s',0),('aborted_bytes',-1),('incomplete_mb_5000',-1),('idle5_frac',-1)]
P=collections.defaultdict(dict)
for r in rows: P[(r['scene'],r['trace'],r['net'],r['pair'])][r['arm']]=r
C=collections.defaultdict(list); out=[]
for k,v in sorted(P.items()):
    if base in v and test in v:
        d={'scene':k[0],'trace':k[1],'net':k[2],'pair':k[3],'base':base,'test':test}
        for m,_ in M:
            try: d['d_'+m]=float(v[test][m])-float(v[base][m]); d['b_'+m]=float(v[base][m]); d['t_'+m]=float(v[test][m])
            except Exception: d['d_'+m]=float('nan')
        out.append(d); C[k[:3]].append(d)
with open(f'{E}/results/PAIRS_{subs.replace(",","+")}_{base}_vs_{test}.csv','w',newline='') as f: w=csv.DictWriter(f,out[0].keys()); w.writeheader(); w.writerows(out)
print(f'{test} - {base}: pairs {len(out)} conditions {len(C)}')
rng=np.random.default_rng(20261125)
for m,sg in M:
    cm=np.array([np.nanmedian([d['d_'+m] for d in v]) for v in C.values()]); bt=[]
    vs=[np.array([d['d_'+m] for d in v]) for v in C.values()]
    for _ in range(4000):
        pick=rng.integers(len(vs),size=len(vs)); bt.append(np.median([np.nanmedian(rng.choice(vs[i],size=len(vs[i]))) for i in pick]))
    al=np.concatenate(vs); b=np.nanmedian([d['b_'+m] for d in out if 'b_'+m in d]); 
    print(f'{m:20s} base_med {b:9.3f} | cross-cond median {np.nanmedian(cm):8.3f} CI[{np.nanpercentile(bt,2.5):.3f},{np.nanpercentile(bt,97.5):.3f}] worst-cond {np.nanmin(cm*(sg or 1))*(sg or 1):8.3f} | cond better {int(np.sum(cm*(sg or 1)>0))}/{len(cm)} | pairs better {int(np.sum(al*(sg or 1)>0))}/{len(al)}')
print('per-condition median (auc_psnr, psnr_5000, fv_ms, min_psnr):')
for k,v in C.items(): print('  ',k,[round(float(np.nanmedian([d["d_"+m] for d in v])),2) for m in('auc_psnr','psnr_5000','fv_ms','min_psnr','auc_lpips')],'n',len(v))
