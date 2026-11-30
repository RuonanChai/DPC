"""Asset-level check: reassemble every RAC4 chunk (base sub-blocks + enhancement layer) and compare every column with the native RAD chunk.
f32/f16/u16/u32/r8/s8/ln_0r8/oct88r8: byte-exact; *_delta encodings: compare decoded values (deltas restart at each sub-block by design)."""
import sys,os,json,struct,zlib,collections,multiprocessing as mp,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from radlib import header,chunk_raw,chunk,A
from repack_rac1 import D
R4='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/assets/rac4/'
inf=lambda b: zlib.decompress(b,-15)
def cols_of(buf,pos,nc):
    lens=struct.unpack_from('<%dI'%nc,buf,pos); p=pos+4*nc; out=[]
    for L in lens: out.append(inf(buf[p:p+L])); p+=L
    return out
def assemble(pr,parts,N):
    enc,name=pr['encoding'],pr['property']; d=D[name]
    if enc=='f32_lebytes': return np.concatenate([np.frombuffer(x,np.uint8).reshape(4,d,-1) for x in parts],axis=2)
    if enc in('f16','u16'): return np.concatenate([np.frombuffer(x,np.uint8).reshape(d,-1,2) for x in parts],axis=1)
    if enc=='u32': return np.concatenate([np.frombuffer(x,np.uint8).reshape(d,-1,4) for x in parts],axis=1)
    if enc in('ln_0r8','s8','r8'): return np.concatenate([np.frombuffer(x,np.uint8).reshape(d,-1) for x in parts],axis=1)
    if enc in('r8_delta','s8_delta'): return np.concatenate([np.cumsum(np.frombuffer(x,np.uint8).reshape(d,-1).astype(np.uint64),axis=1).astype(np.uint8) for x in parts],axis=1)
    if enc=='oct88r8': return np.concatenate([np.frombuffer(x,np.uint8).reshape(-1,3) for x in parts],axis=0)
    raise ValueError(enc)
def native_view(pr,b,N):
    enc,name=pr['encoding'],pr['property']; d=D[name]; u=np.frombuffer(b,np.uint8)
    if enc=='f32_lebytes': return u.reshape(4,d,N)
    if enc in('f16','u16'): return u.reshape(d,N,2)
    if enc=='u32': return u.reshape(d,N,4)
    if enc in('ln_0r8','s8','r8'): return u.reshape(d,N)
    if enc in('r8_delta','s8_delta'): return np.cumsum(u.reshape(d,N).astype(np.uint64),axis=1).astype(np.uint8)
    if enc=='oct88r8': return u.reshape(N,3)
def one(a):
    s,ci=a; fn=os.path.basename(A[s])
    f,m,b=header(A[s]); cm,o=chunk(chunk_raw(f,m,b,ci)); N=cm['count']
    g,m4,b4=header(R4+fn); c=m4['chunks'][ci]; g.seek(b4+c['offset']); base=g.read(c['bytes'])
    nxt=(m4['chunks'][ci+1]['offset'] if ci+1<len(m4['chunks']) else m4['allChunkBytes']); enh=g.read(nxt-c['offset']-c['bytes'])
    mg,cnt,ns,sub,tl=struct.unpack_from('<4sIHHI',base,0); assert mg==b'RAC1' and cnt==N; t=json.loads(base[16:16+tl]); sizes=struct.unpack_from('<%dI'%ns,base,16+tl); p=16+tl+4*ns
    bp,ep=t['props'],t['eprops']; B=collections.defaultdict(list); Ec=collections.defaultdict(list)
    for i in range(ns):
        for pr,x in zip(bp,cols_of(base,p,len(bp))): B[pr['property']].append(x)
        p+=sizes[i]
    el=struct.unpack_from('<%dI'%ns,enh,0); q=4*ns
    for i in range(ns):
        for pr,x in zip(ep,cols_of(enh,q,len(ep))): Ec[pr['property']].append(x)
        q+=el[i]
    bad=[]
    for pr in cm['properties']:
        name=pr['property']; nv=native_view(pr,o[name][1],N)
        if name=='center':
            r=assemble(pr,B['center'],N).copy(); b0=np.concatenate([np.frombuffer(x,np.uint8).reshape(3,-1) for x in Ec['center_b0']],axis=1); r[0]=b0
        elif name=='alpha' or name.startswith('sh'): r=assemble(pr,Ec[name],N)
        else: r=assemble(pr,B[name],N)
        if r.shape!=nv.shape or not np.array_equal(r,nv): bad.append((name,int((r!=nv).sum()) if r.shape==nv.shape else 'shape'))
    return s,ci,N,bad
if __name__=='__main__':
    tot=collections.Counter(); badl=[]
    for s in sys.argv[1:]:
        n=len(header(A[s])[1]['chunks'])
        with mp.Pool(12) as pool:
            for s_,ci,N,bad in pool.imap_unordered(one,[(s,i) for i in range(n)],chunksize=8):
                tot[s_]+=1
                if bad: badl.append((s_,ci,bad))
        print(s,'chunks checked',tot[s],'chunks with any column mismatch',sum(1 for x in badl if x[0]==s),flush=True)
    print('MISMATCHES',badl[:10])
