"""Dependency readiness of downloaded chunks (offline, read-only). For every chunk c upload: r(c,t)=share of c's splats whose LoD parent chunk is resident (uploaded, GPU fence) at time t.
Reports: r at upload time; wait from upload until r>=0.9; at request time the state of the parents: resident / in flight (requested, not uploaded) / not requested.
Parent map: assets/sidecar/pweights_<scene>.json (node-level, exact). Native chunks: upload = chunk granularity. RAC4: first block upload of the chunk. usage: dependency_block.py run arm1,arm2,.. """
import json,glob,sys,collections,bisect,numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; sys.path.insert(0,E+'/analysis'); from radlib import header,A
run=sys.argv[1]; arms=sys.argv[2].split(','); PW={s:json.load(open(f'{E}/assets/sidecar/pweights_{s}.json')) for s in('cozy','coit','hobbiton','poland')}
def off(s): f,m,b=header(A[s]); return [b+c['offset'] for c in m['chunks']]
OF={s:off(s) for s in PW}
def one(d):
    D=json.load(open(d+'/DONE.json')); R=json.load(open(d+'/R.json')); n=json.load(open(d+'/net.json')); s=D['scene']; w=PW[s]; up=R['O'].get('up') or []
    U={}
    for u in up: U.setdefault(u[0],u[4] if u[4] is not None else u[3])       # first GPU-fenced upload of a chunk
    Q={}; tw=R['t0_wall']
    for x in n['log']:
        if x['start'] is None or D['asset_dir']=='rac4': continue
        c=bisect.bisect_right(OF[s],x['start'])-1
        if c>=0: Q.setdefault(c,x['t_req']-tw)
    rows=[]; ready=lambda c,t: sum(k for p,k in w['parents'][c] if p in U and U[p]<=t)/w['total'][c] if c else 1.
    for c,t in U.items():
        if c==0: continue
        r0=ready(c,t); rows.append((c,t,r0))
    if not rows: return None
    wait=[]
    for c,t,r0 in rows:
        ts=sorted(U[p] for p,_ in w['parents'][c] if p in U and U[p]>t); tt=t
        for x in ts:
            if ready(c,tt)>=0.9: break
            tt=x
        wait.append(max(0.,tt-t) if ready(c,tt)>=0.9 else np.nan)
    st=collections.Counter()
    for c,tq in Q.items():
        if c==0: continue
        for p,k in w['parents'][c]:
            st['resident' if p in U and U[p]<=tq else 'inflight' if p in Q and Q[p]<=tq else 'not_requested']+=k/w['total'][c]
    tot=sum(st.values()) or 1; m=lambda a: round(float(np.median(a)),3) if len(a) else None
    return dict(id=D['id'],arm=D['arm'],scene=s,trace=D['trace'],n=len(rows),r_at_upload=m([r for _,_,r in rows]),share_r_lt_half=round(float(np.mean([r<0.5 for _,_,r in rows])),3),never_ready=int(sum(np.isnan(x) for x in wait)),wait_ready_p50=m([x for x in wait if not np.isnan(x)]),wait_ready_p95=round(float(np.percentile([x for x in wait if not np.isnan(x)],95)),1) if any(not np.isnan(x) for x in wait) else None,**{f'req_parent_{k}':round(v/tot,3) for k,v in st.items()})
out=[]
for d in sorted(glob.glob(f'{E}/runs/{run}/*/DONE.json')):
    a=json.load(open(d))
    if a.get('mode')=='trial' and a['arm'] in arms and not a.get('error'):
        x=one(d[:-10]); 
        if x: out.append(x)
import csv
if out:
    ks=[]; [ks.append(k) for o in out for k in o if k not in ks]
    with open(f'{E}/metrics/DEPENDENCY_{run}.csv','w',newline='') as f: wr=csv.DictWriter(f,ks); wr.writeheader(); wr.writerows(out)
for a in arms:
    v=[o for o in out if o['arm']==a]
    if not v: print(a,'no data'); continue
    md=lambda k:round(float(np.median([o[k] for o in v if o.get(k) is not None])),3) if any(o.get(k) is not None for o in v) else None
    print(a.ljust(18),'n',len(v),{k:md(k) for k in('n','r_at_upload','share_r_lt_half','never_ready','wait_ready_p50','wait_ready_p95','req_parent_resident','req_parent_inflight','req_parent_not_requested')})
