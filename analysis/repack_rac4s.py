"""RAC4 = RAC1 prefix blocks, each split into a base layer (drawable) and an enhancement layer (restores bit-exact native values).
Base: center without the lowest mantissa byte (0x80 placeholder), alpha as 8-bit, no SH. Enhancement: center byte 0, alpha f16, SH. Asset-only."""
import sys,os,json,struct,multiprocessing as mp; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from radlib import *; from repack_rac1 import slices,comp
SUB=int(os.environ.get("SUB","4096")); OD=os.environ.get("OUTDIR","rac4")
def one(a):
    s,ci=a; f,m,base=header(A[s]); cm,o=chunk(chunk_raw(f,m,base,ci)); N=cm['count']; B=[];E=[]; bp=[]; ep=[]
    for pr in cm['properties']:
        name=pr['property']; b=o[name][1]; g=slices(pr,b,N); p={k:pr[k] for k in('property','encoding','compression','min','max') if k in pr}
        if name=='center':
            u=np.frombuffer(b,np.uint8).reshape(4,3,N); w=u.copy(); w[0]=0x80; B.append((lambda x,y,w=w:w[:,:,x:y].tobytes())); bp.append(p); E.append(lambda x,y,u=u:u[0,:,x:y].tobytes()); ep.append({'property':'center_b0'})
        elif name=='alpha':
            al=np.frombuffer(b,'<f2').astype(np.float64); mx=max(2.0,float(al.max())) if al.max()>2 else 2.0; q=np.clip(np.round(al/mx*255),0,255).astype(np.uint8); B.append(lambda x,y,q=q:q[x:y].tobytes()); bp.append({'property':'alpha','encoding':'r8','compression':'gz','min':0.0,'max':mx}); E.append(g); ep.append(p)
        elif name.startswith('sh'): E.append(g); ep.append(p)
        else: B.append(g); bp.append(p)
    def pack(cols):
        out=[]
        for x in range(0,N,SUB):
            z=[comp(c(x,min(N,x+SUB))) for c in cols]; out.append(struct.pack('<%dI'%len(z),*map(len,z))+b''.join(z))
        return out
    bs,es=pack(B),pack(E); t=json.dumps({'maxSh':cm.get('maxSh',0),'lodTree':True,'splatEncoding':cm['splatEncoding'],'props':bp,'eprops':ep,'order':[p['property'] for p in cm['properties']]},separators=(',',':')).encode()
    h=struct.pack('<4sIHHI',b'RAC1',N,len(bs),SUB,len(t))+t+struct.pack('<%dI'%len(bs),*map(len,bs))+b''.join(bs); h+=b'\0'*((-len(h))%8)
    e=struct.pack('<%dI'%len(es),*map(len,es))+b''.join(es); e+=b'\0'*((-len(e))%8); return h,e
def main(s):
    f,m,base=header(A[s]); n=len(m['chunks']); out=f'{os.path.dirname(os.path.abspath(__file__))}/../assets/{OD}/{os.path.basename(A[s])}'; off=0; ch=[]; bb=0
    with mp.Pool(12) as p, open(out+'.body','wb') as w:
        for h,e in p.imap(one,[(s,i) for i in range(n)],chunksize=4): w.write(h); w.write(e); ch.append({'offset':off,'bytes':len(h)}); off+=len(h)+len(e); bb+=len(h)
    m2=dict(m); m2['chunks']=ch; m2['allChunkBytes']=off; j=json.dumps(m2,separators=(',',':')).encode(); hd=b'RAD0'+struct.pack('<I',len(j))+j+b'\0'*((-len(j))%8)
    with open(out,'wb') as g, open(out+'.body','rb') as r:
        g.write(hd)
        for x in iter(lambda:r.read(1<<24),b''): g.write(x)
    os.remove(out+'.body'); print(s,'native',m['allChunkBytes'],'total',off,round(off/m['allChunkBytes'],3),'base',bb,round(bb/m['allChunkBytes'],3),flush=True)
if __name__=='__main__':
    for s in sys.argv[1:]: main(s)
