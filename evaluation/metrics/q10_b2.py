"""B2 (20 s captures): FV-window Q5/Q10 and T1M per trial from raw frames (METRICS_CONTRACT V1 rules, same code as recompute_v2), paired vs od. Read-only."""
import json,glob,numpy as np,collections
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; O={}
for d in sorted(glob.glob(E+'/runs/b2/*/R.json')):
    D=json.load(open(d.replace('R.json','DONE.json'))); R=json.load(open(d)); F=R['frames']; T=np.array([f[0] for f in F],float); V=np.array([f[3] for f in F],float); v=np.where(V>0)[0]; o=dict(arm=D['arm'],scene=D['scene'],trace=D['trace'],pair=D['pair'])
    if len(v):
        fv=T[v[0]]; o['FV']=fv
        for n,w in(('Q5',5e3),('Q10',1e4)):
            m=(T>=fv)&(T<=fv+w); s=T[m]; g=np.diff(np.concatenate([[fv],s,[fv+w]])).max()
            o[n]=float(V[m].max()) if T[-1]>=fv+w and g<=250 else None
    h=np.where(V>=1e6)[0]; o['T1M']=float(T[h[0]]) if len(h) else None; o['E2E_Q10']=float(V[(T>=0)&(T<=1e4)].max()); O[(D['pair'],D['arm'])]=o
P=collections.defaultdict(dict); [P[o['pair']].__setitem__(o['arm'],o) for o in O.values()]
print('trials',len(O),'Q10 ok',sum(o.get('Q10') is not None for o in O.values()),'T1M observed',sum(o['T1M'] is not None for o in O.values()))
for t in('ac4','strict','od16k-ns'):
    print('---',t,'- od'); 
    for k in('Q5','Q10','E2E_Q10'):
        c=collections.defaultdict(list); 
        for v in P.values():
            a,b=v.get(t),v.get('od')
            if a and b and a.get(k) is not None and b.get(k) is not None: c[(a['scene'],a['trace'])].append(a[k]-b[k])
        cm=[np.median(x) for x in c.values()]; print(k,'conds',len(c),'pairs',sum(map(len,c.values())),'median of cond medians %.0f'%np.median(cm),'cond better',sum(x>0 for x in cm),'min %.0f max %.0f'%(min(cm),max(cm)))
    n=collections.Counter(); dd=[]
    for v in P.values():
        a,b=v.get(t),v.get('od')
        if a and b: n[(a['T1M'] is not None,b['T1M'] is not None)]+=1; (dd.append(a['T1M']-b['T1M']) if a['T1M'] and b['T1M'] else None)
    print('T1M (test reached, od reached)',dict(n),'paired dT1M median %s'%(round(float(np.median(dd))) if dd else None),'n',len(dd))
