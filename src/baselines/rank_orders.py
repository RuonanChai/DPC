"""Asset-only contribution order for the adapted PRoGS-style baseline. Original PRoGS scores by rendering training views (unavailable for these assets);
this adaptation uses sum over splats of opacity * mean(scale)^2 (opacity-weighted splat area proxy), chunk 0 first. No pose/trace/demand/reference input."""
import sys,json,multiprocessing as mp; sys.path.insert(0,'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/analysis'); from radlib import *
def one(a):
    s,ci=a; f,m,b=header(A[s]); cm,o=chunk(chunk_raw(f,m,b,ci)); N=cm['count']; sc=np.frombuffer(o['scales'][1],np.uint8).reshape(3,N).astype(float); al=np.clip(np.frombuffer(o['alpha'][1],'<f2').astype(float),0,1); z=np.where(sc==0,0,np.exp((np.maximum(sc,1)-1)/254*21-12)); return float((al*(z.mean(0)**2)).sum())
if __name__=='__main__':
    for s in A:
        n=len(header(A[s])[1]['chunks'])
        with mp.Pool(6) as p: c=np.array(p.map(one,[(s,i) for i in range(n)],chunksize=16))
        c[0]=np.inf; o=np.argsort(-c).tolist(); json.dump(o,open(f'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/assets/sidecar/rank_{s}.json','w')); print(s,n,o[:12])
