"""Real-network pilot scorer (contract V1). Byte log = CDP; TCP state = ss -ti samples. usage: score_real.py rn_cos,rn_lan"""
import json,glob,os,csv,sys,re,collections,numpy as np
from concurrent.futures import ProcessPoolExecutor
from skimage.metrics import structural_similarity as ssim
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; W,H=1280,720; CPS=[500,1000,1500,2000,3000,4000,5000,6500,8000,10000]
def rd(p): return np.frombuffer(open(p,'rb').read(),np.uint8).reshape(H,W,4)[::-1,:,:3].astype(np.float64)
BG={'cozy':(0,0,0),'coit':(0xca,0xfe,0xfe),'hobbiton':(0xca,0xfe,0xfe),'poland':(0xca,0xfe,0xfe)}
_N=None
def lp(A,B):
    global _N
    import torch,lpips; torch.set_num_threads(1)
    if _N is None: _N=lpips.LPIPS(net='alex',verbose=False).eval()
    t=lambda x:torch.from_numpy(x.copy()).permute(2,0,1)[None].float()/127.5-1
    with torch.no_grad(): return float(_N(t(A),t(B)))
def one(d):
    D=json.load(open(d+'/DONE.json')); r=dict(run=d.split('/')[-2],id=D['id'],net=D['net'],arm=D['arm'],scene=D['scene'],trace=D['trace'],rep=D['rep'],pair=D['pair'],error=D['error'] or ''); bad=[]
    if D['error'] or not os.path.exists(d+'/R.json'): r['valid']=False; r['reasons']='error'; return r
    R=json.load(open(d+'/R.json')); F=R['frames']; T=np.array([f[0] for f in F]); V=np.array([f[3] for f in F]); rn=f"{'ref-c' if D['scene'] in('coit','poland') else 'ref-a'}-{D['scene']}-{D['trace']}"; prev=None; Q=[]
    for c in CPS:
        p=f'{d}/cap_{c}.rgba'; 
        if str(c) in R['caps'] and os.path.exists(p): A=rd(p)
        else: A=prev if prev is not None else np.full((H,W,3),BG[D['scene']],float); r['stale_cps']=r.get('stale_cps','')+f'{c} '
        prev=A; B=rd(f'{E}/runs/refs/{rn}/ref_{c}.rgba'); m=((A-B)**2).mean(); ps=99. if m==0 else float(10*np.log10(65025/m)); r[f'psnr_{c}']=ps; Q.append(ps)
        if c in(2000,5000,10000): r[f'ssim_{c}']=float(ssim(A,B,channel_axis=2,data_range=255,win_size=7)); r[f'lpips_{c}']=lp(A,B)
    ts=np.array(CPS)/1000; r['auc_psnr']=float(np.trapezoid(Q,ts)/(ts[-1]-ts[0])); nofv=not (V>0).any(); fv=float(T[np.where(V>0)[0][0]]) if not nofv else float('nan'); r['no_first_visible']=nofv; r['FV_measure_ms']=fv; mx=lambda a,b:int(V[(T>=a)&(T<=b)].max()) if ((T>=a)&(T<=b)).any() else ''; r['Q5']=mx(fv,fv+5000); r['Q10']=mx(fv,fv+10000) if T[-1]>=fv+10000 else ''; r['Q10_status']='OK' if T[-1]>=fv+10000 else 'CENSORED'; r['E2E_Q5']=mx(0,5000); r['E2E_Q10']=mx(0,10000); h=np.where(V>=1e6)[0]; r['T1M_ms']=float(T[h[0]]) if len(h) else ''; r['T1M_status']='OBSERVED' if len(h) else f'CENSORED_RIGHT@{T[-1]:.0f}'; dt=np.diff(T); r['dt_p95'],r['dt_p99']=float(np.percentile(dt,95)),float(np.percentile(dt,99))
    ev=json.load(open(d+'/cdp.json')); req={}; off=None
    for e in ev:
        if e[0]=='req': req[e[1]]=dict(t=e[3],range=e[4],wall=e[2]); off=e[2]-e[3] if off is None else off
        elif e[1] in req:
            q=req[e[1]]
            if e[0]=='resp': q.update(resp=e[2],status=e[3],proto=e[4],ip=e[5],conn=e[7],reused=e[8],cache=e[9],timing=e[11])
            elif e[0]=='data': q.setdefault('first',e[2]); q['bytes']=q.get('bytes',0)+e[3]; q.setdefault('ev',[]).append((e[2],e[3]))
            elif e[0]=='fin': q['fin']=e[2]
            elif e[0]=='fail': q['fail']=e[2]; q['err']=e[3]
    z=lambda t:t+off-R['t0_wall']; L=list(req.values()); data=sorted((z(t),k) for q in L for t,k in q.get('ev',[])); b=np.array(data) if data else np.zeros((0,2)); ok=[q for q in L if 'fin' in q]
    st=[q.get('status') for q in L if 'status' in q]; r['n_req']=len(L); r['n_206']=sum(s==206 for s in st); r['n_other_status']=sum(s!=206 for s in st); r['protocols']='|'.join(sorted({q['proto'] for q in L if 'proto' in q})); r['remote_ips']='|'.join(sorted({q['ip'] for q in L if q.get('ip')})); r['n_connections']=len({q['conn'] for q in L if 'conn' in q}); r['n_new_conn']=sum(q.get('reused') is False for q in L); r['from_disk_cache']=sum(bool(q.get('cache')) for q in L); r['failed_or_cancelled']=sum('fail' in q and z(q['fail'])<T[-1]-50 for q in L)
    tf=[q['timing']['ttfb'] for q in ok if q.get('timing')]; r['ttfb_p50'],r['ttfb_p95']=(float(np.percentile(tf,50)),float(np.percentile(tf,95))) if tf else ('','')
    r['goodput_mbps_0_5s']=float(b[(b[:,0]>=0)&(b[:,0]<=5000),1].sum()*8/1e6/5) if len(b) else ''; r['goodput_mbps_0_10s']=float(b[(b[:,0]>=0)&(b[:,0]<=10000),1].sum()*8/1e6/10) if len(b) else ''
    g=np.diff(np.unique(b[(b[:,0]>=0)&(b[:,0]<=10000),0])) if len(b) else np.array([]); g=g[g>=20]; r['idle_gap_p50'],r['idle_gap_p95']=(float(np.percentile(g,50)),float(np.percentile(g,95))) if len(g) else (0,0); r['idle_gap_frac_10s']=float(g.sum()/1e4) if len(g) else 0.; fe=np.array([f[4] for f in F]); d2=np.diff(np.append(T,T[-1]+16.7)); r['fetcher_util']=float((fe*d2).sum()/d2.sum()/3); r['F0_frac_10s']=float(d2[(fe==0)&(T<=10000)].sum()/1e4)
    iv=sorted((q['t'],q.get('fin',q.get('fail',1e18))) for q in L); r['app_concurrency_peak']=max(sum(a<=t<b_ for a,b_ in iv) for t in [a for a,_ in iv]) if iv else 0
    ss=open(d+'/ss.json').read(); rt=[float(x) for x in re.findall(r' rtt:([0-9.]+)/',ss)]; jit=[float(x) for x in re.findall(r' rtt:[0-9.]+/([0-9.]+)',ss)]; oo=[int(x) for x in re.findall(r'rcv_ooopack:(\d+)',ss)]; cw=[int(x) for x in re.findall(r' cwnd:(\d+)',ss)]; r['tcp_rtt_p50']=float(np.median(rt)) if rt else ''; r['tcp_rttvar_p50']=float(np.median(jit)) if jit else ''; r['rcv_ooopack_max']=max(oo) if oo else 0; r['ss_samples']=len(rt); r['downlink_retrans']='UNAVAILABLE(receiver side; rcv_ooopack is only a proxy)'; r['sender_cwnd']='UNAVAILABLE(server side; local cwnd is the client uplink window)'
    r['wifi_signal']=(D['wifi_before'] or ['',''])[1]; r['sys_tcp_retrans_delta']=D['tcp_retrans_system_delta']['retrans']; r['nic_rx_mb']=D['nic_delta']['rx']/1e6; r['load']=D['load_before'][0]
    if r['n_other_status']: bad.append('non206')
    if r['no_first_visible']: bad.append('load_failure(no first visible; '+('|'.join(sorted({q.get('err','') for q in L if q.get('err')})) or 'unknown')+')')
    if r['app_concurrency_peak']>3: r['note']='app_concurrency_peak>3 includes browser-cancelled duplicates' 
    r['valid']=not bad; r['reasons']=';'.join(bad); return r
if __name__=='__main__':
    ds=[d for s in sys.argv[1].split(',') for d in sorted(glob.glob(f'{E}/runs/{s}/*')) if os.path.exists(d+'/DONE.json')]
    with ProcessPoolExecutor(int(os.environ.get('W','3'))) as px: rows=list(px.map(one,ds))
    keys=[]; [keys.append(k) for q in rows for k in q if k not in keys]
    with open(E+'/metrics/REAL_NETWORK_TRIALS.csv','w',newline='') as f: w=csv.DictWriter(f,keys); w.writeheader(); w.writerows(rows)
    P=collections.defaultdict(dict); [P[(q['net'],q['pair'])].__setitem__(q['arm'],q) for q in rows if q['valid']]; pr=[]
    M=['FV_measure_ms','Q5','Q10','E2E_Q5','E2E_Q10','psnr_2000','psnr_5000','psnr_10000','auc_psnr','ssim_5000','lpips_5000','ttfb_p50','goodput_mbps_0_5s','dt_p95','dt_p99','idle_gap_frac_10s']
    for (n,p),v in sorted(P.items()):
        if 'od' in v and 'od-ns' in v:
            o=dict(net=n,pair=p,scene=v['od']['scene'],trace=v['od']['trace'],base='od',test='od-ns')
            for m in M:
                try: o['od_'+m]=float(v['od'][m]); o['d_'+m]=float(v['od-ns'][m])-float(v['od'][m])
                except (ValueError,TypeError): o['d_'+m]=''
            pr.append(o)
    if pr:
        with open(E+'/REAL_NETWORK_PAIRS.csv','w',newline='') as f: w=csv.DictWriter(f,list(pr[0])); w.writeheader(); w.writerows(pr)
    for n in sorted({q['net'] for q in rows}):
        for a in('od','od-ns'):
            x=[q for q in rows if q['net']==n and q['arm']==a and q['valid']]
            if x: print(n,a,'n',len(x),{m:round(float(np.median([float(q[m]) for q in x if q.get(m) not in('',None)])),2) for m in('tcp_rtt_p50','tcp_rttvar_p50','ttfb_p50','ttfb_p95','goodput_mbps_0_5s','goodput_mbps_0_10s','n_req','failed_or_cancelled','n_new_conn','idle_gap_frac_10s','F0_frac_10s','fetcher_util','FV_measure_ms','Q5','E2E_Q5','psnr_5000','auc_psnr','dt_p95','dt_p99')})
    print('valid',sum(q['valid'] for q in rows),'/',len(rows),[ (q['id'],q['reasons']) for q in rows if not q['valid']][:5])
