"""RN3/RN3b real Wi-Fi: paired differences vs od (and ac4 vs each baseline). COS and LAN separate. No pooling with shaped data. BROKEN_ADAPTATION trials (arm sgss-adapt, v1) excluded."""
import csv,collections,numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; R=[r for r in csv.DictReader(open(E+'/metrics/REAL_NETWORK_TRIALS.csv')) if r['id'].startswith(('rn3-','rn3b-','rn4-','rn5-','rlc-','rne-','rll-'))]
print('rows',len(R),'valid',sum(r['valid']=='True' for r in R),collections.Counter((r['net'],r['arm']) for r in R if r['valid']=='True')); bad=[(r['id'],r['reasons']) for r in R if r['valid']!='True']; print('invalid',bad[:8],len(bad))
R=[r for r in R if r['valid']=='True' and r['arm']!='sgss-adapt']; M=['auc_psnr','psnr_5000','FV_measure_ms','Q10','E2E_Q10','goodput_mbps_0_10s','ttfb_p50','dt_p95']
P=collections.defaultdict(dict); [P[(r['run'],r['net'],r['pair'])].__setitem__(r['arm'],r) for r in R]
rng=np.random.default_rng(20261126); out=[]
def line(tag,pairs):
    for m in M:
        c=collections.defaultdict(list)
        for s,t,x in pairs:
            if x.get(m) is not None: c[(s,t)].append(x[m])
        if not c: continue
        cm=[np.median(v) for v in c.values()]; vs=list(c.values()); bt=[]
        for _ in range(2000):
            pk=rng.integers(len(vs),size=len(vs)); bt.append(np.median([np.median(rng.choice(vs[i],len(vs[i]))) for i in pk]))
        al=np.concatenate(vs); out.append(dict(tag=tag,metric=m,n_cond=len(cm),n_pairs=len(al),median_of_cond=round(float(np.median(cm)),3),ci_lo=round(float(np.percentile(bt,2.5)),3),ci_hi=round(float(np.percentile(bt,97.5)),3),cond_pos=sum(x>0 for x in cm),worst=round(float(min(cm) if m not in('FV_measure_ms','ttfb_p50','dt_p95') else max(cm)),3)))
        print(tag.ljust(34),m.ljust(18),'cond median %+.2f CI[%+.2f,%+.2f] cond>0 %d/%d pairs %d worst %+.2f'%(out[-1]['median_of_cond'],out[-1]['ci_lo'],out[-1]['ci_hi'],out[-1]['cond_pos'],len(cm),len(al),out[-1]['worst']))
def diff(net,base,test,run=None):
    pr=[]
    for (rn,n,p),v in P.items():
        if n!=net or (run and rn!=run): continue
        if base in v and test in v: pr.append((v[base]['scene'],v[base]['trace'],{m:(float(v[test][m])-float(v[base][m])) if v[test].get(m) not in('',None) and v[base].get(m) not in('',None) else None for m in M}))
    if pr: line(f'{net} {test} - {base}'+(f' [{run}]' if run else ''),pr)
for net in('LAN_WIFI','COS_WIFI'):
    arms=sorted({r['arm'] for r in R if r['net']==net})
    for t in arms:
        if t!='od': diff(net,'od',t,'rn3')
    for b in('rac4-od','strict','rac4-strict','progs-adapt'):
        if b in arms and 'ac4' in arms: diff(net,b,'ac4','rn3')
    if 'rac4-od' in arms and 'rac4-strict' in arms: diff(net,'rac4-od','rac4-strict','rn3')
for t in('sgss-dep','ac4'):
    diff('LAN_WIFI','od',t,'rn3b')
for t in('rac4-od','strict','rac4-strict','progs-adapt','sgss-res','ac4'): diff('LAN_WIFI','od',t,'rn4')
for b in('rac4-od','strict','rac4-strict','progs-adapt','sgss-res'): diff('LAN_WIFI',b,'ac4','rn4')
for t in('rac4-od','strict','rac4-strict','progs-adapt','sgss-res','ac4'): diff('COS_WIFI','od',t,'rn5')
for b in('rac4-od','strict','rac4-strict','progs-adapt','sgss-res'): diff('COS_WIFI',b,'ac4','rn5')
for t in('rac4-od-noenh','ac4'): diff('COS_WIFI','od',t,'rlc')
diff('COS_WIFI','rac4-od-noenh','ac4','rlc')
for net in('LAN_ETH','COS_ETH'):
    for t in('rac4-od','strict','rac4-strict','progs-adapt','sgss-res','ac4'): diff(net,'od',t,'rne')
    for b in('rac4-od','strict','rac4-strict','progs-adapt','sgss-res'): diff(net,b,'ac4','rne')
for t in('rac4-od-noenh','ac4'): diff('LAN_ETH','od',t,'rll')
diff('LAN_ETH','rac4-od-noenh','ac4','rll')
diff('LAN_WIFI','sgss-dep','ac4','rn3b')
with open(E+'/metrics/REAL_NETWORK_PAIRS_ALL.csv','w',newline='') as f: w=csv.DictWriter(f,list(out[0])); w.writeheader(); w.writerows(out)
