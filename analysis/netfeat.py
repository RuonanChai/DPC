"""Per-trial network/render causal features from server byte log + page log (no image data)."""
import json,sys,os,csv,glob,numpy as np
from radlib import header,A
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'
def feat(d):
    D=json.load(open(d+'/DONE.json')); 
    if D['error'] or D['cfg']['mode']!='trial': return None
    r=json.load(open(d+'/R.json')); n=json.load(open(d+'/net.json')); tw=r['t0_wall']; L=sorted(n['log'],key=lambda x:x['t_req']); B=n['bytes']; f=dict(id=D['id'],arm=D['arm'],scene=D['scene'],trace=D['trace'],net=D['net'],rep=D['rep'],pair=D['pair'])
    T=lambda x:None if x is None else x-tw
    hdr=[x for x in L if x['start']==0]; f['header_reqs']=len(hdr)
    ok=[x for x in L if not x['aborted'] and x['end']]
    native=D['asset_dir'] in('native','fine16k')
    if native:
        root=[x for x in ok if x['start']>0][:1]
        if root:
            f['root_done_ms']=T(root[0]['end']); ch=[x for x in L if x['t_req']>root[0]['t_req']+1]; f['first_child_req_ms']=T(ch[0]['t_req']) if ch else np.nan; f['exposure_gap_ms']=f['first_child_req_ms']-f['root_done_ms'] if ch else np.nan
            b=[x for x in L if T(x['first']) is not None and x['id']!=hdr[0]['id'] and x['id']!=root[0]['id']]; 
    else:
        f['root_done_ms']=np.nan; ch=[x for x in L if x['id']>=2]; f['first_child_req_ms']=T(ch[0]['t_req']) if ch else np.nan; f['exposure_gap_ms']=np.nan
    ab=[x for x in L if x['aborted'] and T(x['end'])<9900]; f['aborted_reqs']=len(ab); f['aborted_frac']=len(ab)/max(1,len(L)); f['aborted_kb']=sum(x['sent'] or 0 for x in ab)/1e3
    f['abort_delay_ms']=float(np.median([x['end']-x['t_req'] for x in ab])) if ab else 0
    f['ttfb_med']=float(np.median([x['first']-x['t_req'] for x in ok if x['first']])) ; f['ttfb_p90']=float(np.percentile([x['first']-x['t_req'] for x in ok if x['first']],90))
    occ=np.zeros(1000); 
    for t,i,k in B:
        j=int((t-tw)//10)
        if 0<=j<1000: occ[j]+=k
    f['idle_0_2s']=float((occ[:200]==0).mean()); f['idle_2_5s']=float((occ[200:500]==0).mean()); f['idle_5_10s']=float((occ[500:]==0).mean())
    # bytes usable at T: od = bytes of completed chunk requests (decodable unit); AC = bytes of completed blocks approximated by total bytes minus < one block per active stream
    for t in (1000,2000,3000,5000,8000):
        tot=sum(k for tt,i,k in B if tt-tw<=t); done={x['id'] for x in ok if x['end']-tw<=t}; cb=sum(k for tt,i,k in B if tt-tw<=t and i in done); f[f'stranded_mb_{t}']=(tot-cb)/1e6 if native else np.nan; f[f'link_mb_{t}']=tot/1e6; f[f'stranded_frac_{t}']=(tot-cb)/tot if native and tot else np.nan
    for t in (1000,2000,3000,5000,8000,10000):
        dr=[x[2] for x in r['frames'] if x[0]<=t]; f[f'drawn_{t}']=dr[-1] if dr else 0
        tot=sum(k for tt,i,k in B if tt-tw<=t); f[f'bytes_per_drawn_{t}']=tot/max(1,f[f'drawn_{t}'])
    return f
if __name__=='__main__':
    sub=sys.argv[1]; rows=[x for x in (feat(d) for d in sorted(glob.glob(f'{E}/runs/{sub}/*')) if os.path.exists(d+'/DONE.json')) if x]; keys=[]; [keys.append(k) for r in rows for k in r if k not in keys]
    with open(f'{E}/results/{sub}_NETFEAT.csv','w',newline='') as fo: w=csv.DictWriter(fo,keys); w.writeheader(); w.writerows(rows)
    print(len(rows))
