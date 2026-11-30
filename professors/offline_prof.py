"""Offline answers (existing MAIN/NETS raw logs, no new physical runs): idle gaps vs service time, complete-idle fraction I0, strict lookahead usefulness,
camera trace kinematics, chunk sizes."""
import json,glob,os,csv,sys,collections,numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; sys.path.insert(0,E+'/analysis'); from radlib import header,A
def q(x,p): return float(np.percentile(x,p)) if len(x) else float('nan')
# ---- D1: idle gaps vs. time needed to finish one unit
sz={s:[c['bytes'] for c in header(A[s])[1]['chunks']] for s in A}
out=[]
for sub in ('main','nets'):
    for d in sorted(glob.glob(f'{E}/runs/{sub}/*/R.json')):
        D=json.load(open(os.path.dirname(d)+'/DONE.json')); 
        if D['arm'] not in('od','strict','v3'): continue
        net=D['net_profile']; R=json.load(open(d)); n=json.load(open(os.path.dirname(d)+'/net.json')); tw=R['t0_wall']; b=np.unique(np.array([t-tw for t,i,k in n['bytes']])); b=b[(b>=0)&(b<=10000)]
        g=np.diff(b); g=g[g>=20]; F=np.array([[f[0],f[4]] for f in R['frames']]); T=F[:,0]; dt=np.diff(np.append(T,T[-1]+16.7)); fv=R['frames']; started=T>=(b[0] if len(b) else 0)
        # runs of fetchers==0 (application-visible complete idle, F(t)=0) after first byte
        z=(F[:,1]==0)&started; runs=[]; cur=0
        for zz,d_ in zip(z,dt):
            if zz: cur+=d_
            elif cur>0: runs.append(cur); cur=0
        if cur>0: runs.append(cur)
        rate=net['mbps']*125 if net['mbps'] else None; med=np.median(sz[D['scene']]); svc=net['rtt_ms']+med/rate if rate else float('nan'); blk=net['rtt_ms']+85e3/rate if rate else float('nan')
        out.append(dict(run=sub,id=D['id'],arm=D['arm'],scene=D['scene'],trace=D['trace'],net=D['net'],n_gaps=len(g),gap_p50=q(g,50),gap_p95=q(g,95),gap_p99=q(g,99),gap_max=float(g.max()) if len(g) else 0,link_idle_frac_0_10s=float(g.sum()/10000),I0_F0_frac=float(dt[z].sum()/10000),n_F0_runs=len(runs),F0_run_p50=q(runs,50),F0_run_p95=q(runs,95),F0_run_max=max(runs) if runs else 0,whole_chunk_service_ms=svc,block85k_service_ms=blk,gaps_ge_whole_chunk=int((g>=svc).sum()) if rate else '',gaps_ge_block=int((g>=blk).sum()) if rate else ''))
with open(E+'/professors/IDLE_GAP_USABILITY.csv','w',newline='') as f: w=csv.DictWriter(f,list(out[0])); w.writeheader(); w.writerows(out)
G=collections.defaultdict(list); [G[(r['net'],r['arm'])].append(r) for r in out]
for k,v in sorted(G.items()):
    m=lambda c: round(float(np.nanmedian([x[c] for x in v])),3)
    print(k,'n',len(v),'gaps/run',m('n_gaps'),'p50',m('gap_p50'),'p95',m('gap_p95'),'max',m('gap_max'),'link idle frac',m('link_idle_frac_0_10s'),'I0(F=0)',m('I0_F0_frac'),'F0 run max',m('F0_run_max'),'whole-chunk svc',m('whole_chunk_service_ms'),'block svc',m('block85k_service_ms'),'runs with a gap>=chunk svc',sum((x['gaps_ge_whole_chunk'] or 0)>0 for x in v),'>=block',sum((x['gaps_ge_block'] or 0)>0 for x in v))
# ---- strict lookahead accounting
L=[]
for d in sorted(glob.glob(f'{E}/runs/main/*-strict/R.json')):
    R=json.load(open(d)); s=R['sdl'] or {}; D=json.load(open(os.path.dirname(d)+'/DONE.json')); L.append(dict(scene=D['scene'],trace=D['trace'],enq=s.get('lookahead_enqueued',0),later=s.get('lookahead_later_demanded',0),completed=s.get('la_http_completed_count',0),bytes=s.get('la_http_completed_bytes',0),gate_open=s.get('gate_open_calls',0),fgblock=s.get('foreground_blocked_calls',0),t_first=(s.get('lookahead_dispatch') or [{}])[0].get('perf_ms'),t0=R['t0'],used=[(u['perf_ms']-R['t0']) for u in (s.get('lookahead_used') or [])]))
C=collections.defaultdict(list); [C[(x['scene'],x['trace'])].append(x) for x in L]
print('STRICT: trials',len(L),'with lookahead',sum(x['enq']>0 for x in L))
for k,v in sorted(C.items()): print('  ',k,'enq',[x['enq'] for x in v],'later demanded',[x['later'] for x in v],'completed',[x['completed'] for x in v],'fg blocked calls',[x['fgblock'] for x in v],'first dispatch ms',[round(x['t_first']-x['t0']) if x['t_first'] else None for x in v])
# ---- O8: trace kinematics (exact formulas in harness/traces.mjs)
def pose(m,t,dur=8000):
    ph=t/dur; r=6.;x=0.;y=2.2;z=-1.1
    if m=='orbit': a=ph*2*np.pi; return np.array([np.sin(a)*r,2.2+np.sin(a*.5)*.5,np.cos(a)*r-1.1])
    if m=='stop_go':
        s=int(t//2000)%2; a=ph*2*np.pi; return np.array([np.sin(a)*r,y,np.cos(a)*r-1.1]) if s==0 else np.array([np.sin(a*.1)*r*.2,y,np.cos(a*.1)*r*.2-1.1])
    if m=='burst_turn': b=1 if np.sin(ph*np.pi*8)>.3 else .15; a=ph*4*np.pi; return np.array([np.sin(a)*r*b,y,np.cos(a)*r*b-1.1])
    if m=='random_walk': s=np.sin(t*.0013)*10000; a=(s-np.floor(s))*2*np.pi; return np.array([np.sin(a)*r*(.5+np.fmod(s,1)*.5),y,np.cos(a*1.3)*r-1.1])
    T=t/1000; return np.array([3.2*np.sin(.37*T+.4)+1.5*np.sin(.91*T+1.7)+.4*np.sin(2.3*T),2.2+.15*np.sin(1.9*T)+.2*np.sin(.5*T+1),-1.1+3.6*np.cos(.29*T+.2)+1.2*np.sin(.73*T+.5)])
rows=[]
for m in('orbit','random_walk','stop_go','burst_turn','smooth_walk'):
    t=np.arange(0,10000,1000/60); P=np.array([pose(m,x) for x in t]); F=-P/np.linalg.norm(P,axis=1)[:,None]; v=np.linalg.norm(np.diff(P,axis=0),axis=1)*60; w=np.degrees(np.arccos(np.clip((F[1:]*F[:-1]).sum(1),-1,1)))*60; jump=v>60 # >60 units/s = >1 unit per frame
    slow=(v<0.8); pr=[];c=0
    for s_ in slow:
        if s_: c+=1
        elif c: pr.append(c/60); c=0
    if c: pr.append(c/60)
    rows.append(dict(trace=m,speed_p50=q(v,50),speed_p95=q(v,95),turn_deg_s_p50=q(w,50),turn_deg_s_p95=q(w,95),n_discontinuities_10s=int(jump.sum()),frac_frames_discontinuous=float(jump.mean()),longest_slow_phase_s=max(pr) if pr else 0.,n_slow_phases=len([x for x in pr if x>=.2])))
with open(E+'/professors/CAMERA_TRACE_KINEMATICS.csv','w',newline='') as f: w=csv.DictWriter(f,list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
# ---- chunk sizes
print({s:dict(n=len(v),min=min(v),p50=int(np.median(v)),p95=int(q(v,95)),max=max(v)) for s,v in sz.items()})
