"""Per-chunk p1-p99 AABB (object space) and density from the NATIVE asset; asset-only. Output assets/sidecar/bounds_<scene>.json = [[x0,y0,z0,x1,y1,z1,density],...]"""
import sys,json,multiprocessing as mp; sys.path.insert(0,'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/analysis'); from radlib import *
def one(a):
    s,ci=a; f,m,b=header(A[s]); cm,o=chunk(chunk_raw(f,m,b,ci)); N=cm['count']; c=np.frombuffer(o['center'][1],np.uint8).reshape(4,3,N); X=np.frombuffer(c.transpose(2,1,0).tobytes(),'<f4').reshape(N,3).astype(float); lo=np.percentile(X,1,0); hi=np.percentile(X,99,0); v=float(np.prod(np.maximum(hi-lo,1e-6))); return [round(float(z),5) for z in (*lo,*hi)]+[float(N/v)]
if __name__=='__main__':
    for s in A:
        n=len(header(A[s])[1]['chunks'])
        with mp.Pool(8) as p: r=p.map(one,[(s,i) for i in range(n)],chunksize=16)
        json.dump(r,open(f'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/assets/sidecar/bounds_{s}.json','w')); print(s,n,r[0],r[-1])
