"""MASTER_TRIALS.csv (one row per trial, all batches), METRICS_COMPLETENESS.csv (per batch x field), QUEUE_STATUS.csv. Derived only; raw logs untouched."""
import csv,glob,json,os,collections
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'
def load(p): return list(csv.DictReader(open(p))) if os.path.exists(p) else []
M={}; 
for r in load(E+'/metrics/METRICS_TRIALS_V2.csv'): M[(r['run'],r['id'])]=dict(r)
for s in sorted(set(k[0] for k in M)):
    for r in load(f'{E}/results/{s}_TRIALS.csv'):
        k=(s,r['id'])
        if k in M: M[k].update({('vis_'+c if c in M[k] else c):v for c,v in r.items() if c not in('id','run')})
    for r in load(f'{E}/results/{s}_NETFEAT.csv'):
        k=(s,r['id'])
        if k in M: M[k].update({c:v for c,v in r.items() if c not in M[k]})
for r in load(E+'/metrics/REAL_NETWORK_TRIALS.csv'):
    k=(r['run'],r['id']); M.setdefault(k,{}); M[k].update({c:v for c,v in r.items()}); M[k]['run']=r['run']
# batches scored after METRICS_TRIALS_V2 was built (PREREG_OPT_OD main and canary 2): taken directly from their scored tables
for s in ('opt','optc2'):
    for r in load(f'{E}/results/{s}_TRIALS.csv'):
        k=(s,r['id']); M.setdefault(k,{}); M[k].update({c:v for c,v in r.items()}); M[k]['run']=s
rows=[]
for (s,i),r in sorted(M.items()):
    d=f'{E}/runs/{s}/{i}'; dn=json.load(open(d+'/DONE.json')) if os.path.exists(d+'/DONE.json') else {}
    r.update(dict(raw_dir=f'runs/{s}/{i}',ended=dn.get('ended',''),pid=dn.get('pid',''),lock_token=dn.get('lock_token',''),exec_error=dn.get('error') or '',arm=r.get('arm') or dn.get('arm'),module_sha=(r.get('module_sha') or dn.get('module_sha','')[:12]),asset_dir=dn.get('asset_dir',''),net_label=dn.get('net',''),cap_code_sha=(dn.get('harness_sha',{}).get('page_v3.mjs') or dn.get('harness_sha',{}).get('page_v2.mjs') or dn.get('harness_sha',{}).get('page.mjs',''))[:12])); rows.append(r)
keys=[]; [keys.append(k) for r in rows for k in r if k not in keys]
with open(E+'/MASTER_TRIALS.csv','w',newline='') as f: w=csv.DictWriter(f,keys); w.writeheader(); w.writerows(rows)
F=['FV_measure_ms','Q5','Q10','E2E_Q5','E2E_Q10','T1M_status','psnr_2000','psnr_5000','psnr_10000','ssim_5000','lpips_5000','auc_lpips','auc_psnr','dt_p99','ttfb_p50','mb_5s','valid']
C=[]; by=collections.defaultdict(list); [by[r['run'] if 'run' in r else ''].append(r) for r in rows]
for s,v in sorted(by.items()):
    o=dict(batch=s,trials=len(v),exec_errors=sum(bool(r['exec_error']) for r in v))
    for f in F:
        n=sum(1 for r in v if r.get(f) not in(None,'') and not str(r.get(f)).startswith('CENSORED') and str(r.get(f)).lower()!='nan'); o[f]=n
    o['Q10_censored']=sum(str(r.get('Q10_status','')).startswith('CENSORED') for r in v); o['T1M_right_censored']=sum('CENSORED' in str(r.get('T1M_status','')) for r in v); o['qc_invalid']=sum(str(r.get('valid'))=='False' for r in v); C.append(o)
keys=[]; [keys.append(k) for r in C for k in r if k not in keys]
with open(E+'/METRICS_COMPLETENESS.csv','w',newline='') as f: w=csv.DictWriter(f,keys); w.writeheader(); w.writerows(C)
Q=[]
for q in sorted(glob.glob(E+'/queue_*.jsonl')):
    t=[json.loads(l) for l in open(q) if l.strip()]; b=os.path.basename(q)[6:-6]
    done=0
    for x in t:
        done+=bool(glob.glob(f"{E}/runs/*/{x['id']}/DONE.json"))
    Q.append(dict(queue=os.path.basename(q),n=len(t),done=done,remaining=len(t)-done))
with open(E+'/QUEUE_STATUS.csv','w',newline='') as f: w=csv.DictWriter(f,list(Q[0])); w.writeheader(); w.writerows(Q)
print(len(rows),'rows',len(keys),'fields'); [print(x['batch'],x['trials'],'Q5',x['Q5'],'Q10 ok',x['Q10'],'cens',x['Q10_censored'],'lpips5',x['lpips_5000'],'inv',x['qc_invalid']) for x in C]
