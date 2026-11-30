"""Independent scorer for one run dir set: QC + PSNR/SSIM/LPIPS at each checkpoint, AUC, readiness, network. usage: score.py <runs_subdir> [--nolpips]"""
import sys,os,json,glob,csv,numpy as np,torch,lpips
from skimage.metrics import structural_similarity as ssim
from concurrent.futures import ProcessPoolExecutor
import os as _os; E=_os.environ.get('DLS_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); W,H=1280,720; CPS=[500,1000,1500,2000,3000,4000,5000,6500,8000,10000]
def img(p): return np.frombuffer(open(p,'rb').read(),np.uint8).reshape(H,W,4)[::-1,:,:3]
def one(a):
    torch.set_num_threads(1); d,nol=a; D=json.load(open(d+'/DONE.json')); row=dict(id=D['id'],arm=D['arm'],scene=D['scene'],trace=D['trace'],net=D['net'],rep=D['rep'],pair=D['pair'],module_sha=D['module_sha'][:12],load=D['load_before'][0]); bad=[]
    if D['error']: bad.append('error'); row.update(valid=False,reasons=';'.join(bad)); return row
    r=json.load(open(d+'/R.json')); n=json.load(open(d+'/net.json')); tw=r['t0_wall']; L=n['log']
    ref=f"{E}/runs/refs/{'ref-c' if D['scene'] in('coit','poland') else 'ref-a'}-{D['scene']}-{D['trace']}"; RR={x['cp']:x for x in json.load(open(ref+'/R.json'))['refs']}
    if 'NVIDIA' not in (r['gpu'] or ''): bad.append('gpu')
    if D['cfg']['mode']!='trial': bad.append('mode')
    if any(x['range'] is None for x in L): bad.append('non-range')
    crit=[e for e in r['errs'] if 'KHR' not in e]
    row['errs']='|'.join(crit)[:160]
    if any(not e.startswith('warn:') for e in crit): bad.append('page-error')
    net=lpips_net(nol); Q={}; prev=None
    for cp in CPS:
        c=r['caps'].get(str(cp)); f=f'{d}/cap_{cp}.rgba'
        if not c or not os.path.exists(f):  # amendment A1: main thread stalled through the whole window -> what the user still sees (previous capture, else background)
            row['stale_cps']=row.get('stale_cps','')+f'{cp} '; A=prev if prev is not None else np.full((H,W,3),BG[D['scene']],np.float64)
        else:
            if not(c['rs']>=cp-100 and c['re']<cp and c['gc']<cp): bad.append(f'window{cp}')
            if np.linalg.norm(np.array(c['pos'])-np.array(RR[cp]['pos']))>1e-9: bad.append(f'pose{cp}')
            A=img(f).astype(np.float64)
        prev=A; B=img(f'{ref}/ref_{cp}.rgba').astype(np.float64); m=((A-B)**2).mean(); p=99. if m==0 else 10*np.log10(65025/m)
        s=ssim(A,B,channel_axis=2,data_range=255,win_size=7)
        lp=float('nan')
        if net is not None:
            t=lambda x:torch.from_numpy(x.copy()).permute(2,0,1)[None].float()/127.5-1
            with torch.no_grad(): lp=float(net(t(A),t(B)))
        Q[cp]=(p,s,lp); row[f'psnr_{cp}']=p; row[f'ssim_{cp}']=s; row[f'lpips_{cp}']=lp; row[f'drawn_{cp}']=c['drawn'] if c else np.nan
    fr=r['frames']; row['fv_ms']=next((f[0] for f in fr if f[3]>0),np.nan); row['fv_drawn_ms']=next((f[0] for f in fr if f[2]>0),np.nan)
    row['t1m_ms']=next((f[0] for f in fr if f[3]>=1e6),np.nan); fv=row['fv_ms']
    row['q5']=max([f[3] for f in fr if f[0]<=fv+5000] or [0]); row['q10']=max([f[3] for f in fr if f[0]<=10000] or [0])
    row['blank_frac5']=np.mean([f[3]==0 for f in fr if f[0]<=5000]); dt=np.array([f[1] for f in fr[1:]]); dt5=dt
    for q in(50,95,99): row[f'dt_p{q}']=float(np.percentile(dt5,q))
    row['dt_max']=float(dt.max()); row['frames']=len(fr); row['jank50']=int((dt>50).sum())
    if len(Q)==len(CPS):
        ts=np.array(CPS)/1000
        for i,k in enumerate(('psnr','ssim','lpips')):
            v=np.array([Q[c][i] for c in CPS]); row[f'auc_{k}']=float(np.trapezoid(v,ts)/(ts[-1]-ts[0])); row[f'min_{k}']=float(v.min() if k!='lpips' else v.max())
        v=np.array([Q[c][0] for c in CPS if c<=5000]); t5=np.array([c for c in CPS if c<=5000])/1000; row['auc_psnr_5']=float(np.trapezoid(v,t5)/(t5[-1]-t5[0]))
    # network, from server bytes: everything before 10 s
    B=[(t-tw,i,k) for t,i,k in n['bytes']]; row['mb_10s']=sum(k for t,i,k in B if t<=1e4)/1e6; row['mb_5s']=sum(k for t,i,k in B if t<=5e3)/1e6; row['reqs']=len(L)
    ab=[x for x in L if x['aborted'] and (x['end'] or 1e18)-tw<1.0e4]; row['aborted']=len(ab); row['aborted_bytes']=sum(x['sent'] or 0 for x in ab)
    row['dup_bytes']=dup(L,tw); row['ttfb_p50']=float(np.median([x['first']-x['t_req'] for x in L if x['first']])); 
    lat=sorted((x['first']-tw,(x['end'] or 1e18)-tw) for x in L if x['first']); row['max_bodies']=max(sum(1 for a,b in lat if a<=t<b) for t in range(0,10000,20)) if lat else 0
    row['max_wire_raw']=max(sum(1 for x in L if x['t_req']-tw<=t<((x['end'] or 1e18)-tw)) for t in range(0,10000,10)); row['max_wire']=max(sum(1 for x in L if not(x['aborted'] and (x['end'] or 1e18)-tw<1.0e4) and x['t_req']-tw<=t<((x['end'] or 1e18)-tw)) for t in range(0,10000,10))
    if row['max_wire']>3: bad.append(f"wire{row['max_wire']}")
    tt=np.array([b[0] for b in B if b[0]<=5e3]); row['idle5_frac']=float(1-len(set((tt//10).astype(int)))/500)
    done=[(x['start'],x['len'],x['end']-tw) for x in L if not x['aborted'] and x['end']]; 
    for T in (1000,2000,3000,5000,8000):
        tot=sum(k for t,i,k in B if t<=T); ok={x['id'] for x in L if not x['aborted'] and x['end'] and x['end']-tw<=T}; cb=sum(k for t,i,k in B if t<=T and i in ok); row[f'link_mb_{T}']=tot/1e6; row[f'incomplete_mb_{T}']=(tot-cb)/1e6
    if r.get('ac'):
        for k in('commits','mask_ms','decode_ms','max_wire','stream_errors','resumed','mask_ranges'): row['ac_'+k]=r['ac'][k]
        row['ac_errors']=len(r['ac']['errors']); 
        if r['ac']['errors']: bad.append('ac-errors')
    row['valid']=not bad; row['reasons']=';'.join(bad); return row
def dup(L,tw):
    iv=sorted((x['start'],x['start']+(x['sent'] or 0)) for x in L if x['sent']); d=0; cur=0
    for a,b in iv:
        if a<cur: d+=min(b,cur)-a
        cur=max(cur,b)
    return d
_N=None
BG={'cozy':(0,0,0),'hobbiton':(0xca,0xfe,0xfe),'coit':(0xca,0xfe,0xfe),'poland':(0xca,0xfe,0xfe)}
def lpips_net(nol):
    global _N
    if nol: return None
    if _N is None: _N=lpips.LPIPS(net='alex',verbose=False).eval()
    return _N
if __name__=='__main__':
    sub=sys.argv[1]; nol='--nolpips' in sys.argv; ds=sorted(d for d in glob.glob(f'{E}/runs/{sub}/*') if os.path.exists(d+'/DONE.json') and json.load(open(d+'/DONE.json'))['mode']=='trial' and True)
    with ProcessPoolExecutor(int(os.environ.get('SCORE_WORKERS','10'))) as p: rows=list(p.map(one,[(d,nol) for d in ds]))
    keys=[]; [keys.append(k) for r in rows for k in r if k not in keys]
    out=f'{E}/results/{sub}_TRIALS.csv'; os.makedirs(f'{E}/results',exist_ok=True)
    with open(out,'w',newline='') as f: w=csv.DictWriter(f,keys); w.writeheader(); w.writerows(rows)
    print(out,len(rows),'valid',sum(r['valid'] for r in rows)); [print(r['id'],r['reasons']) for r in rows if not r['valid']]
