"""Goal deliverables derived from per-batch result files (no raw log is modified).
TRIALS.csv  = MASTER_TRIALS.csv without canary batches (uc, qc4)
PAIRS.csv   = long table of paired condition medians from results/PAIRS_*.csv (base, test, batch, condition, metric, median diff, n)
ABLATION.csv= the subset whose test arm is an ac4-* feature-off arm or a RAC4 control arm"""
import csv,glob,os,collections,re,numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'
R=list(csv.DictReader(open(E+'/MASTER_TRIALS.csv'))); keep=[r for r in R if r['run'] not in('uc','qc4','optc2')]
keys=list(R[0])
with open(E+'/TRIALS.csv','w',newline='') as f: w=csv.DictWriter(f,keys); w.writeheader(); w.writerows(keep)
MET=['auc_psnr','psnr_5000','psnr_10000','ssim_5000','lpips_5000','auc_lpips','fv_ms','q5','q10','dt_p95']
out=[]
for p in sorted(glob.glob(E+'/results/PAIRS_*.csv')):
    n=os.path.basename(p)[6:-4]; rows=list(csv.DictReader(open(p)))
    if not rows: continue
    batch=n[:n.index('_'+rows[0]['base']+'_vs_')] if '_'+rows[0]['base']+'_vs_' in n else n
    c=collections.defaultdict(list)
    for r in rows: c[(r['base'],r['test'],r['net'],r['scene'],r['trace'])].append(r)
    for k,v in c.items():
        for m in MET:
            d=[float(x['d_'+m]) for x in v if x.get('d_'+m) not in(None,'','nan')]
            if d: out.append(dict(batch=batch,base=k[0],test=k[1],net=k[2],scene=k[3],trace=k[4],metric=m,median_diff=round(float(np.median(d)),4),min_diff=round(min(d),4),max_diff=round(max(d),4),n_pairs=len(d)))
with open(E+'/PAIRS.csv','w',newline='') as f: w=csv.DictWriter(f,list(out[0])); w.writeheader(); w.writerows(out)
ab=[o for o in out if re.match(r'(ac4-|rac4-)',o['test']) or re.match(r'(ac4-|rac4-)',o['base'])]
with open(E+'/ABLATION.csv','w',newline='') as f: w=csv.DictWriter(f,list(out[0])); w.writeheader(); w.writerows(ab)
print('TRIALS',len(keep),'of',len(R),'PAIRS',len(out),'ABLATION',len(ab),'contrasts',len({(o['batch'],o['base'],o['test']) for o in out}))
