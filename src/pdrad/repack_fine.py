"""Strong baseline asset: same RAD format, ~16384-splat chunks (lossless, sibling groups kept intact, pointers renumbered).
Used with the unmodified frozen Spark (OD on finer chunks)."""
import sys,os,json,struct,multiprocessing as mp; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from radlib import *; from repack_rac1 import slices,comp,D
T=16384
def tree(a):
    s,ci=a; f,m,b=header(A[s]); cm,o=chunk(chunk_raw(f,m,b,ci)); return np.frombuffer(o['child_count'][1],'<u2').copy(),np.frombuffer(o['child_start'][1],'<u4').copy()
def build(s):
    global CUT,SC
    f,m,b=header(A[s]); n=len(m['chunks'])
    with mp.Pool(12) as p: tr=p.map(tree,[(s,i) for i in range(n)],chunksize=8)
    cc=np.concatenate([x[0] for x in tr]).astype(np.int64); cs=np.concatenate([x[1] for x in tr]).astype(np.int64); N=len(cc)
    d=np.zeros(N+2,np.int32); z=cc>1; np.add.at(d,cs[z]+1,1); np.add.at(d,cs[z]+cc[z],-1); inner=np.cumsum(d)[:N]>0
    cut=[0]
    while cut[-1]<N:
        t=min(cut[-1]+T,N)
        while t<N and inner[t]: t-=1
        assert t>cut[-1]; cut.append(t)
    cut=np.array(cut); K=len(cut)-1; CUT=cut; SC=s
    ns=np.zeros(N,np.int64); k=np.searchsorted(cut,cs,side='right')-1; ns=(k<<16)|(cs-cut[k]); ns[cc==0]=cs[cc==0]*0
    ke=np.searchsorted(cut,np.maximum(cs+cc-1,0),side='right')-1; assert (k[cc>0]==ke[cc>0]).all()
    global NS; NS=ns.astype(np.uint32)
    out=f'{os.path.dirname(os.path.abspath(__file__))}/../assets/fine16k/{os.path.basename(A[s])}'; chunks=[]; off=0
    with mp.Pool(12) as p, open(out+'.body','wb') as w:
        for x,cnt in p.imap(one,range(K),chunksize=8): w.write(x); chunks.append({'offset':off,'bytes':len(x)}); off+=len(x)
    m2=dict(m); m2['chunks']=chunks; m2['allChunkBytes']=off; j=json.dumps(m2,separators=(',',':')).encode(); hd=b'RAD0'+struct.pack('<I',len(j))+j+b'\0'*((-len(j))%8)
    with open(out,'wb') as g, open(out+'.body','rb') as r:
        g.write(hd)
        for x in iter(lambda:r.read(1<<24),b''): g.write(x)
    os.remove(out+'.body'); print(s,'chunks',K,'native',m['allChunkBytes'],'fine',off,round(off/m['allChunkBytes'],4),'header',len(hd),flush=True)
_c={}
def get(ci):
    if ci not in _c:
        _c.clear(); f,m,b=header(A[SC]); _c[ci]=chunk(chunk_raw(f,m,b,ci))
    return _c[ci]
def raw_slice(pr,b,N,a,e):
    return slices(pr,b,N)(a,e)
def one(k):
    a,e=int(CUT[k]),int(CUT[k+1]); parts=[]; c0,c1=a>>16,(e-1)>>16
    props=None; cols=None; meta=None
    for ci in range(c0,c1+1):
        cm,o=get(ci); la=max(a-(ci<<16),0); le=min(e-(ci<<16),cm['count'])
        sl=[]
        for pr in cm['properties']: sl.append((pr,np.frombuffer(slices(pr,o[pr['property']][1],cm['count'])(la,le),np.uint8),le-la))
        parts.append(sl); meta=cm
    N=e-a; payload=[]; P=[]; off=0
    for i,pr in enumerate(meta['properties']):
        enc,d=pr['encoding'],D[pr['property']]
        if pr['property']=='child_start': buf=NS[a:e].astype('<u4').tobytes()
        else:
            seg=[(parts[q][i][1],parts[q][i][2]) for q in range(len(parts))]
            if enc=='f32_lebytes': X=np.concatenate([x.reshape(4,d,n) for x,n in seg],2)
            elif enc in('f16','u16'): X=np.concatenate([x.reshape(d,n,2) for x,n in seg],1)
            elif enc in('ln_0r8','s8','r8'): X=np.concatenate([x.reshape(d,n) for x,n in seg],1)
            elif enc=='oct88r8': X=np.concatenate([x.reshape(n,3) for x,n in seg],0)
            elif enc=='r8_delta':
                V=np.concatenate([np.cumsum(x.reshape(d,n).astype(np.uint64),1).astype(np.uint8) for x,n in seg],1); X=V.copy(); X[:,1:]=V[:,1:]-V[:,:-1]
            else: raise SystemExit(enc)
            buf=X.tobytes()
        z=comp(buf); P.append({**{q:v for q,v in pr.items()},'offset':off,'bytes':len(z)}); payload.append(z+b'\0'*((-len(z))%8)); off+=len(payload[-1])
    cm=dict(meta); cm['base']=k<<16; cm['count']=N; cm['payloadBytes']=off; cm['properties']=P; j=json.dumps(cm,separators=(',',':')).encode()
    return b'RADC'+struct.pack('<I',len(j))+j+b'\0'*((-len(j))%8)+struct.pack('<Q',off)+b''.join(payload),N
if __name__=="__main__":
    for s in sys.argv[1:]: build(s)
