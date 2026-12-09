import csv, json, collections, numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
CPS=[0,500,1000,2000,3000,5000,8000,10000]
def cum(batch,tid):
    R=json.load(open(f'{E}runs/{batch}/{tid}/R.json')); n=json.load(open(f'{E}runs/{batch}/{tid}/net.json')); tw=R['t0_wall']
    b=np.array(n['bytes'],float); t=b[:,0]-tw; o=np.argsort(t); t,k=t[o],np.cumsum(b[o,2])
    first=n['log'][0]['len']+ (n['log'][1]['len'] if len(n['log'])>1 else 0)
    return [float(k[t<=c][-1]) if (t<=c).any() else 0.0 for c in CPS], n['log'][0]['len']
for batch,A,B in [('u1b','ac4','od'),('u1b','ac4','rac4-od-noenh'),('opt','ac4','od-opt'),('opt','od-opt','od')]:
    T=[r for r in csv.DictReader(open(f'{E}results/{batch}_TRIALS.csv')) if r['valid']=='True']
    P=collections.defaultdict(dict)
    for r in T: P[(r['scene'],r['trace'],r['pair'])][r['arm']]=r
    G=[];F=[]
    for v in P.values():
        if A in v and B in v:
            a,fa=cum(batch,v[A]['id']); b,fb=cum(batch,v[B]['id']); G.append(np.array(a)-np.array(b)); F.append((fa,fb))
    G=np.array(G)/1e6
    print(batch,A,'-',B,'median byte gap (MB) at t=',CPS,':',np.round(np.median(G,0),2),' first-req len med',np.median([f[0] for f in F])/1e6,np.median([f[1] for f in F])/1e6)
