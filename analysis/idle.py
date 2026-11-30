import json,sys,numpy as np
for d in sys.argv[1:]:
    r=json.load(open(d+'/R.json')); n=json.load(open(d+'/net.json')); tw=r['t0_wall']; B=np.array([(t-tw,k) for t,i,k in n['bytes']])
    occ=lambda a,b: len(set((B[(B[:,0]>=a)&(B[:,0]<b),0]//5).astype(int)))/((b-a)/5)
    L=n['log']; req=[x for x in L]; cnt=lambda t:sum(1 for x in L if x['t_req']-tw<=t<((x['end'] or 1e18)-tw))
    print(d.split('/')[-1],'MB5',round(B[B[:,0]<=5000,1].sum()/1e6,2),'MB10',round(B[B[:,0]<=10000,1].sum()/1e6,2),'busy 0.3-1/1-2/2-5/5-10',[round(occ(a,b),2) for a,b in((300,1000),(1000,2000),(2000,5000),(5000,10000))],'mean inflight reqs',round(np.mean([cnt(t) for t in range(300,10000,50)]),2))
