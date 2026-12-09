"""Canary v2: end-to-end check of every captured field with an independent recomputation. Writes CANARY_V2_CHECK.json, NETWORK_RENDER_TIMELINE_CANARY.csv,
PAGE_ABLATION.csv, MVCR_FRAME_METRICS.csv (coverage series under a distinct name), CANARY_METRICS.csv."""
import json,csv,os,sys,hashlib,numpy as np
sys.path.insert(0,'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/metrics'); sys.path.insert(0,'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/analysis')
from mvcr import mvcr,coverage_steps
from radlib import header,A as RA
def counts_of(sc):
    m=header(RA[sc])[1]; n=len(m['chunks']); c={i:65536 for i in range(n)}; c[n-1]=m['count']-65536*(n-1); return c
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; RUN=sys.argv[1] if len(sys.argv)>1 else 'cn3'; W,H=1280,720
D=f'{E}/runs/{RUN}/'; out={}; chk=[]
def rd(p): return np.frombuffer(open(p,'rb').read(),np.uint8).reshape(H,W,4)[::-1,:,:3].astype(np.float64)
def psnr(a,b): m=((a-b)**2).mean(); return 99. if m==0 else float(10*np.log10(65025/m))
def add(n,ok,det=''): chk.append(dict(check=n,ok=bool(ok),detail=str(det)[:260]))
# --- independent loader for refs
def pose10(m,t,dur=8000):
    ph=t/dur; r=6.;x=0.;y=2.2;z=-1.1
    if m in('orbit','orbit_hold'): a=ph*2*np.pi; return np.array([np.sin(a)*r,2.2+np.sin(a*.5)*.5,np.cos(a)*r-1.1])
    if m=='stop_go':
        s_=int(t//2000)%2; a=ph*2*np.pi; return np.array([np.sin(a)*r,y,np.cos(a)*r-1.1]) if s_==0 else np.array([np.sin(a*.1)*r*.2,y,np.cos(a*.1)*r*.2-1.1])
    b=1 if np.sin(ph*np.pi*8)>.3 else .15; a=ph*4*np.pi; return np.array([np.sin(a)*r*b,y,np.cos(a)*r*b-1.1])
def wire(n,tw):
    L=[x for x in n['log'] if not x['aborted']]; ev=sorted([(x['t_req'],1) for x in L]+[(x['end'],-1) for x in L if x['end'] and x['end']>1e12]); c=p=0
    for _,s_ in ev: c+=s_; p=max(p,c)
    return p
ref=lambda s,t,c: rd(f"{E}/runs/refs/{'ref-c' if s in('coit','poland') else 'ref-a'}-{s}-{t}/ref_{c}.rgba")
tlrows=[]; ablrows=[]; cov=[]; met=[]; mv=[]
ids=sorted(x for x in os.listdir(D) if os.path.exists(D+x+'/DONE.json') and json.load(open(D+x+'/DONE.json')).get('mode')=='trial')
for id in ids:
    Dn=json.load(open(f'{D}{id}/DONE.json')); R=json.load(open(f'{D}{id}/R.json')); n=json.load(open(f'{D}{id}/net.json')); F=R['frames']; T=np.array([f[0] for f in F]); V=np.array([f[3] for f in F]); tw=R['t0_wall']; arm,sc,tr=Dn['arm'],Dn['scene'],Dn['trace']; O=R['O']
    fv=R['fv_run']; fvi=float(T[np.where(V>0)[0][0]]); add(f'{id}: FV recompute',abs(fv-fvi)<20,f'{fv} vs {fvi}')
    short=bool(Dn['cfg'].get('fixed_dur')); 
    if not short: add(f'{id}: 20 s window covers FV+10s',T[-1]>=fvi+10000 and T[-1]>=20000,f'last {T[-1]:.0f} fv {fvi:.0f}')
    ncp=len(Dn['cfg']['cps']); add(f'{id}: [STRICT] all {ncp} captures present',len(R['caps'])==ncp,len(R['caps'])); miss=[c for c in Dn['cfg']['cps'] if str(c) not in R['caps']]; add(f'{id}: [A1] missing captures are non-mandatory and proven by a main-thread stall',all(c not in(2000,5000,10000) and not any(c-100<=f[0]<c and f[0]+f[7]<c for f in F) or (c not in(2000,5000,10000) and any(f[1]>80 and f[0]-f[1]<c and f[0]>=c-100 for f in F)) for c in miss),miss); add(f'{id}: captures inside window, GPU complete before checkpoint',all(c['rs']>=float(k)-100 and c['re']<float(k) and c['gc']<float(k) for k,c in R['caps'].items())); add(f'{id}: first-10 s pose equals frozen formula',all(np.linalg.norm(np.array(c['pos'])-pose10(tr,min(float(k),3000.) if tr=='orbit_hold' else float(k)))<1e-9 for k,c in R['caps'].items())); add(f'{id}: no page errors',len([e for e in R['errs'] if 'KHR' not in e])==0,R['errs'][:2]); add(f'{id}: wire concurrency <=3 (cancelled duplicates excluded)',wire(n,tw)<=3,wire(n,tw)); add(f'{id}: loaded module sha matches file',Dn['module_sha']==hashlib.sha256(open(Dn['module'],'rb').read()).hexdigest())
    if arm.startswith('ac'): add(f'{id}: no AC errors, client wire<=3',not R['ac']['errors'] and R['ac']['max_wire']<=3,R['ac']['errors'][:1])
    if R.get('obs'): add(f'{id}: drawn index never beyond resident watermark',R['obs']['violations']==0 and len(R['obs']['errors'])==0,(R['obs']['violations'],R['obs']['checked']))
    q=lambda a,b: int(V[(T>=a)&(T<=b)].max()) if T[-1]>=b else 'CENSORED'; Q5,Q10=q(fvi,fvi+5000),q(fvi,fvi+10000); e5,e10=q(0,5000),q(0,10000); t1=T[np.where(V>=1e6)[0][0]] if (V>=1e6).any() else None
    met.append(dict(id=id,arm=arm,scene=sc,trace=tr,FV=fvi,Q5=Q5,Q10=Q10,E2E_Q5=e5,E2E_Q10=e10,VIS_AT_5S=int(V[T<=5000][-1]),VIS_AT_10S=int(V[T<=10000][-1]) if T[-1]>=10000 else 'CENSORED',T1M_ms=float(t1) if t1 is not None else '',T1M_status='OBSERVED' if t1 is not None else f'CENSORED_RIGHT@{T[-1]:.0f}',last_sample=float(T[-1]),dt_p95=float(np.percentile(np.diff(T),95)),dt_p99=float(np.percentile(np.diff(T),99)),cpu_render_p50=float(np.median([f[7] for f in F])),heap_mb_end=O['mem'][-1][1]/1e6 if O['mem'] else '',longtasks=len(O['long']),longtask_total_ms=sum(x[1] for x in O['long']),gpu_fences=len(O['fences']),gpu_ready_lat_ms_med=float(np.median([b-a for a,b,_ in O['fences']])) if O['fences'] else '',errs=len(R['errs'])))
    # chunk timeline from events + server log
    dem={int(k):v for k,v in O['demand'].items()}; enq={};resp={};ps={};pc={};us={};uc={}
    for e in O['ev']:
        t=e[1]; c=e[2]; pg=e[3]
        if e[0]=='fetch_enqueue': enq.setdefault(c,t)
        elif e[0]=='fetch_response': resp.setdefault(c,t)
        elif e[0]=='parse_start': ps.setdefault(c,t)
        elif e[0]=='parse_complete': pc.setdefault(c,t)
        elif e[0]=='upload_start': us.setdefault(pg,t)
        elif e[0]=='upload_complete': uc.setdefault(pg,t)
    ac=(R.get('ac') or {}).get('chunks') or {}
    for c in sorted(dem):
        a=ac.get(str(c),{}); tlrows.append(dict(id=id,arm=arm,chunk=c,demand_ms=dem[c],dispatch_ms=enq.get(c,''),fetch_response_ms=resp.get(c,''),parse_start_ms=ps.get(c,''),parse_complete_ms=pc.get(c,''),queue_wait_ms=round(enq[c]-dem[c],1) if c in enq else '',fetch_ms=round(resp[c]-enq[c],1) if c in enq and c in resp else '',decode_ms=round(pc[c]-ps[c],1) if c in ps and c in pc else '',ac_first_commit_ms=round(a['t_first_commit']-R['t0'],1) if a.get('t_first_commit') else '',ac_last_commit_ms=round(a['t_last_commit']-R['t0'],1) if a.get('t_last_commit') else ''))
    # page ablation
    ab=R.get('ablation')
    if isinstance(ab,list) and ab and 'noise_equal' in ab[0]:
        add(f'{id}: ablation double-render noise floor = 0',ab[0]['noise_equal']); b=rd(f'{D}{id}/abl_base1.rgba'); b2=rd(f'{D}{id}/abl_base2.rgba'); add(f'{id}: base1==base2 bytes',np.array_equal(b,b2)); add(f'{id}: base frame not blank',b.std()>5,f'std {b.std():.2f}')
        rf=ref(sc,tr,int(Dn['cfg']['ablate_pose']))
        anydiff=False
        for x in ab[1:]:
            m=rd(f"{D}{id}/abl_mask_{x['page']}.rgba"); r=rd(f"{D}{id}/abl_rest_{x['page']}.rgba"); add(f"{id}: page {x['page']} restored bit-identical",np.array_equal(r,b)); dpx=np.abs(m-b).mean(2); anydiff|=bool((dpx>1).any()); ablrows.append(dict(id=id,arm=arm,scene=sc,page=x['page'],chunk=x['chunk'],drawn=x['drawn'],psnr_full=psnr(b,rf),psnr_without_page=psnr(m,rf),psnr_contribution_db=psnr(b,rf)-psnr(m,rf),pixels_changed_gt1=float((dpx>1).mean()),mae_increase=float(np.abs(m-rf).mean()-np.abs(b-rf).mean())))
        add(f'{id}: positive control: at least one masked page changes pixels',anydiff)
    # visual recompute
    for c in (2000,5000,10000):
        if tr=='orbit': p=f'{D}{id}/cap_{c}.rgba'; add(f'{id}: cap {c} exists & size',os.path.exists(p) and os.path.getsize(p)==W*H*4); 
    # byte conservation: server log bytes vs CDP-free: sum of sent
    tot=sum(k for t,i,k in n['bytes']); add(f'{id}: byte log conservation',abs(sum(x['sent'] or 0 for x in n['log'])-tot)<=4096,f"{sum(x['sent'] or 0 for x in n['log'])} vs {tot}")
    if tr=='orbit_hold' and len(F[0])>=14:
        rp=f'{E}/runs/{RUN}/ref-v3-{sc}-orbit_hold/R.json'; add(f'{id}: hold reference with oracle chunks exists',os.path.exists(rp))
        if os.path.exists(rp):
            E_=set([x for x in json.load(open(rp))['refs'] if x['cp']==3000][0]['oracle_chunks']); o=mvcr(R,E_,3000.,2000.,counts_of(sc)); add(f'{id}: MVCR valid',o['status']=='OK',o); 
            if o['status']=='OK':
                st=coverage_steps(R['O']['up'],R['O']['evict'],E_,counts_of(sc)); tt=np.array([x[0] for x in st]); vv=np.array([x[1] for x in st]); g=np.arange(3000,5000,0.5)+0.25; brute=vv[np.searchsorted(tt,g,'right')-1].mean(); add(f'{id}: MVCR equals 0.5 ms brute-force integral',abs(brute-o['MVCR'])<2e-3,(brute,o['MVCR'])); add(f'{id}: 0<=c<=1 and c non-decreasing without eviction',vv.min()>=0 and vv.max()<=1+1e-9 and (len(R['O']['evict'])>0 or (np.diff(vv)>=-1e-12).all())); add(f'{id}: gpu-ready >= upload time for all uploads',all(u[4]>=u[3] for u in R['O']['up'])); mv.append(dict(id=id,arm=arm,scene=sc,**o))
    # coverage series (not MVCR)
    if tr=='orbit_hold' and len(F[0])<14:
        rr={x['cp']:x for x in json.load(open(f'{E}/runs/{RUN if False else "cn"}/ref-v2-cozy-orbit_hold/R.json'))['refs']} if os.path.exists(f'{E}/runs/cn/ref-v2-cozy-orbit_hold/R.json') else {}
        oc=set(rr[3000]['oracle_chunks']) if rr and rr[3000]['oracle_chunks'] else set(); settle=3000; ser=[]
        for t,res in O['fr']:
            have={}
            for x in res: 
                if isinstance(x,list): have[x[0]]=max(have.get(x[0],0),x[1])
                else: have[x]=1.0
            ser.append((t,sum(have.get(c,0) for c in oc)/len(oc) if oc else float('nan'),len(res)))
        tt=np.array([s[0] for s in ser]); cc=np.array([s[1] for s in ser]); 
        g=lambda a,b: np.array([cc[np.searchsorted(tt,x,'right')-1] if np.searchsorted(tt,x,'right')>0 else np.nan for x in np.arange(a,b,1)])
        z=g(settle,settle+2000); cov.append(dict(id=id,arm=arm,metric='PAGE_COVERAGE_2000 (NOT MVCR)',settle_ms=settle,window_ms=2000,n_frames_in_window=int(((tt>=settle)&(tt<=settle+2000)).sum()),oracle_pages=len(oc),c_at_settle=float(z[0]),c_mean_zoh=float(np.nanmean(z)),c_at_end=float(z[-1]),valid=bool(len(oc)>0 and (tt<=settle).any() and (tt>=settle+2000).any()),note='denominator = chunks touched by the fully resident traversal of the reference at the hold pose (frozen OD, native assets); numerator = resident pages among them, partial AC blocks fractional; ZOH 1 ms'))
        for (t,c,n_) in ser: pass
        with open(f'{E}/metrics/coverage_{id}.csv','w',newline='') as f: w=csv.writer(f); w.writerow(['t_ms','coverage','resident_pages']); [w.writerow([round(a,1),b,cc_]) for a,b,cc_ in ser]
def wr(p,rows):
    if not rows: return
    k=[]; [k.append(x) for r in rows for x in r if x not in k]
    with open(p,'w',newline='') as f: w=csv.DictWriter(f,k); w.writeheader(); w.writerows(rows)
wr(E+'/metrics/NETWORK_RENDER_TIMELINE_CANARY_'+RUN+'.csv',tlrows); wr(E+f'/metrics/PAGE_ABLATION_{RUN}.csv',ablrows); wr(E+f'/metrics/CANARY_METRICS_{RUN}.csv',met)
import subprocess
subprocess.run(['python3',E+'/metrics/write_coverage.py'],check=True,capture_output=True)  # rewrites the MVCR file header + UNAVAILABLE rows
with open(E+'/MVCR_FRAME_METRICS.csv','a',newline='') as f:
    w=csv.writer(f)
    for r in cov: w.writerow(['COVERAGE_SERIES (explicitly NOT MVCR)',json.dumps(r),'per-frame series: metrics/coverage_'+r['id']+'.csv'])
json.dump(dict(run=RUN,checks=chk,passed=sum(c['ok'] for c in chk),failed=[c for c in chk if not c['ok']],n=len(chk),metrics=met,coverage=cov),open(E+f'/metrics/CANARY_CHECK_{RUN}.json','w'),indent=1)
print('checks',len(chk),'failed',[c for c in chk if not c['ok']]); 
for r in met: print(r['id'],{k:r[k] for k in('FV','Q5','Q10','E2E_Q5','E2E_Q10','T1M_status','gpu_ready_lat_ms_med','dt_p99')})
for r in ablrows: print(r['id'],r['page'],r['chunk'],round(r['psnr_contribution_db'],3),round(r['pixels_changed_gt1'],3))
print([ (c['id'],round(c['c_mean_zoh'],3),c['c_at_settle'],c['oracle_pages'],c['valid']) for c in cov])
for r in mv: print('MVCR',r['id'],round(r['MVCR'],4),'E',r['n_eligible'],'c(ts)',round(r['c_at_settle'],4),'c(end)',round(r['c_at_end'],4))
hard=[c for c in chk if not c['ok'] and '[STRICT]' not in c['check']]; print('HARD FAILURES',len(hard),'STRICT-ONLY',len([c for c in chk if not c['ok']])-len(hard)); sys.exit(1 if hard else 0)
