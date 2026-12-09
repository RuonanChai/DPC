"""Offline recomputation of readiness metrics from raw R.json (no raw log is modified). Contract: METRICS_CONTRACT_V1.md"""
import json,glob,os,csv,collections,numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; OUT=E+'/metrics'
GAP=250.0
def wmax(T,V,a,b): m=(T>=a)&(T<=b); return (int(V[m].max()) if m.any() else None)
def at(T,V,t): i=np.searchsorted(T,t,'right')-1; return int(V[i]) if i>=0 else None
def maxgap(T,a,b): s=T[(T>=a)&(T<=b)]; s=np.concatenate([[a],s,[b]]); return float(np.diff(s).max())
rows=[]
for sub in sorted(d for d in os.listdir(E+'/runs') if os.path.isdir(f'{E}/runs/{d}') and not d.startswith('_') and d not in('refs','qc1','canary') and not d.startswith('cn') and not d.startswith('canary')):
    for d in sorted(glob.glob(f'{E}/runs/{sub}/*')):
        if not os.path.exists(d+'/DONE.json') or not os.path.exists(d+'/R.json'): continue
        D=json.load(open(d+'/DONE.json')); 
        if D.get('mode')!='trial': continue
        R=json.load(open(d+'/R.json')); F=R['frames']; T=np.array([f[0] for f in F],float); V=np.array([f[3] for f in F],float); row=dict(run=sub,id=D['id'],arm=D['arm'],scene=D['scene'],trace=D['trace'],net=D['net'],rep=D.get('rep'),pair=D.get('pair'),pin_ms=(D.get('cfg') or {}).get('pin_ms',100),module_sha=D['module_sha'][:12],harness_page_sha=D['harness_sha'].get('page.mjs','')[:12],harness_run_sha=(D['harness_sha'].get('run.mjs') or D['harness_sha'].get('run_dyn.mjs',''))[:12],error=D.get('error') or '')
        row['monotonic']=bool(np.all(np.diff(T)>0)); row['n_samples']=len(T); row['last_sample_ms']=float(T[-1]); row['sample_dt_p99']=float(np.percentile(np.diff(T),99)); row['max_sample_gap_0_10s']=maxgap(T,0,min(10000,T[-1])); row['t0_wall']=R.get('t0_wall'); row['nav_to_measure_ms']=round(R['t0'],1)
        vis=np.where(V>0)[0]
        if len(vis)==0: fv=None; row.update(FV_status='CENSORED',FV_measure_ms='',FV_nav_ms='')
        else: fv=float(T[vis[0]]); row.update(FV_status='OK',FV_measure_ms=round(fv,1),FV_nav_ms=round(fv+R['t0'],1))
        last=T[-1]
        for name,w in (('Q5',5000),('Q10',10000)):
            if fv is None: row.update({f'{name}_status':'CENSORED(no FV)',name:'',f'{name}_lb':''}); continue
            end=fv+w; g=maxgap(T,fv,min(end,last)); ok=last>=end
            if ok and g<=GAP: row.update({f'{name}_status':'OK',name:wmax(T,V,fv,end),f'{name}_lb':''})
            elif ok: row.update({f'{name}_status':f'CENSORED(gap {g:.0f}ms)',name:'',f'{name}_lb':wmax(T,V,fv,end)})
            else: row.update({f'{name}_status':f'CENSORED(window short {end-last:.0f}ms)',name:'',f'{name}_lb':wmax(T,V,fv,end)})   # _lb = lower bound, NOT a value
        for name,w in (('E2E_Q5',5000),('E2E_Q10',10000)):
            if last<w: row.update({f'{name}_status':f'CENSORED({last:.0f})',name:''})
            else: row.update({f'{name}_status':'OK' if maxgap(T,0,w)<=GAP else 'OK(gap)',name:wmax(T,V,0,w)})
        for name,w in (('VIS_AT_5S',5000),('VIS_AT_10S',10000)): row[name]=at(T,V,w) if last>=w else ''; row[name+'_status']='OK' if last>=w else 'CENSORED'
        hit=np.where(V>=1e6)[0]
        if len(hit): row.update(T1M_status='OBSERVED',T1M_measure_ms=round(float(T[hit[0]]),1),T1M_nav_ms=round(float(T[hit[0]])+R['t0'],1),T1M_censor_ms='')
        else: row.update(T1M_status='CENSORED_RIGHT',T1M_measure_ms='',T1M_nav_ms='',T1M_censor_ms=round(float(last),1))
        for w,nm in ((5000,'blank_0_5s'),(10000,'blank_0_10s')):
            if last<w: row[nm]=''; continue
            m=T<=w; tt=np.append(T[m],w); vv=V[m]; dt=np.diff(tt); row[nm]=round(float((dt*(vv==0)).sum()/w),4)+0.0
        row['VIS_AT_FV']=int(V[vis[0]]) if len(vis) else ''
        rows.append(row)
keys=[]; [keys.append(k) for r in rows for k in r if k not in keys]
with open(OUT+'/METRICS_TRIALS_V2.csv','w',newline='') as f: w=csv.DictWriter(f,keys); w.writeheader(); w.writerows(rows)
print('trials',len(rows)); c=collections.Counter()
for r in rows: c[(r['run'],r['Q5_status'].split('(')[0],r['Q10_status'].split('(')[0],r['E2E_Q10_status'].split('(')[0])]+=1
for k,v in sorted(c.items()): print(k,v)
print('FV censored',sum(r['FV_status']!='OK' for r in rows),'non-monotonic',sum(not r['monotonic'] for r in rows),'errors',sum(bool(r['error']) for r in rows))
