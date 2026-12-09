import sys,numpy as np; sys.path.insert(0,'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/analysis'); from radlib import *
def progs(start,size,idx): return min(1,size/32768)*2+3/(1+start/131072)+(.5 if size<49152 else 0)+1/(1+idx*.05)
def sgss(start,size,pose): return 2/(1+start/65536)+min(1,size/65536)-(abs(pose[0])*.1+abs(pose[1])*.1+abs(pose[2])*.01)*.01
def tau(o): n=len(o); r=np.argsort(np.argsort(o)); i=np.arange(n); c=sum(np.sign(r[j]-r[i_]) for i_ in range(n) for j in range(i_+1,n)); return 2*c/(n*(n-1))
for s in A:
    f,m,b=header(A[s]); ch=m['chunks']; st=[b+c['offset'] for c in ch]; sz=[c['bytes'] for c in ch]; P=np.array([progs(st[i],sz[i],i) for i in range(len(ch))]); op=np.argsort(-P)[:40]; orders=[]
    for pose in((0,0,0),(6,2,-1),(-4,2.6,-5.3),(0.1,2.2,-1.1)):
        V=np.array([sgss(st[i],sz[i],pose) for i in range(len(ch))]); orders.append(np.argsort(-V)[:36])
    print(s,'PRoGS-style first 40 == manifest order:',bool((op==np.arange(40)).all()),'| SGSS-style identical for 4 different camera poses:',all((o==orders[0]).all() for o in orders),'| first 12:',orders[0][:12].tolist(),'PRoGS first 12',op[:12].tolist())
