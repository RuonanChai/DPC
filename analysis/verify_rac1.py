"""Lossless check: reassembled RAC1 columns == native RAD columns, byte for byte (sampled + all cozy)."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from radlib import *; from repack_rac1 import slices,SUB,D
import multiprocessing as mp
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../assets/rac1/')
def chk(a):
    scene,ci=a; f,m,b=header(A[scene]); cm,o=chunk(chunk_raw(f,m,b,ci)); N=cm['count']
    f2,m2,b2=header(R+os.path.basename(A[scene])); raw=chunk_raw(f2,m2,b2,ci)
    mg,n,ns,sub,tl=struct.unpack('<4sIHHI',raw[:16]); assert mg==b'RAC1' and n==N and sub==SUB
    t=json.loads(raw[16:16+tl]); p=16+tl; sz=struct.unpack('<%dI'%ns,raw[p:p+4*ns]); p+=4*ns
    assert [x['property'] for x in t['props']]==[x['property'] for x in cm['properties']]
    for i in range(ns):
        nc=len(t['props']); ln=struct.unpack('<%dI'%nc,raw[p:p+4*nc]); q=p+4*nc; s,e=i*SUB,min(N,(i+1)*SUB)
        for pr,l in zip(cm['properties'],ln):
            got=zlib.decompress(raw[q:q+l],-15); q+=l
            if got!=slices(pr,o[pr['property']][1],N)(s,e): return (scene,ci,i,pr['property'])
        assert q-p==sz[i]; p+=sz[i]
    return None
if __name__=='__main__':
    rng=np.random.default_rng(7); jobs=[]
    for s in A:
        n=len(header(A[s])[1]['chunks']); jobs+=[(s,i) for i in (range(n) if s=='cozy' else sorted(set([0,1,2,n-1]+rng.choice(n,60,replace=False).tolist())))]
    with mp.Pool(12) as p: bad=[x for x in p.imap_unordered(chk,jobs) if x]
    print('checked',len(jobs),'bad',bad)
    import hashlib
    for s in A:
        h=hashlib.sha256()
        with open(R+os.path.basename(A[s]),'rb') as g:
            for b in iter(lambda:g.read(1<<24),b''): h.update(b)
        print(s,h.hexdigest())
