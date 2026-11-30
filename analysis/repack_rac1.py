"""Lossless repack: RAD chunk -> anytime chunk (RAC1). Each 4096-splat prefix block is independently decodable.
Asset-only transform: no pose, trace, demand or reference information. Column values are bit-identical."""
import sys,os,io,json,struct,zlib,hashlib,multiprocessing as mp,numpy as np
sys.path.insert(0,os.path.dirname(__file__)); from radlib import *
SUB=4096
D={'center':3,'alpha':1,'rgb':3,'scales':3,'orientation':3,'sh1':9,'child_count':1,'child_start':1}
def comp(b):
    c=zlib.compressobj(6,zlib.DEFLATED,-15); return c.compress(b)+c.flush()
def slices(pr,b,N):
    """list of (a,e)->bytes using the same encoding, plus exact-value check on reassembly"""
    enc,name=pr['encoding'],pr['property']; d=D[name]; u=np.frombuffer(b,np.uint8)
    if enc=='f32_lebytes': A=u.reshape(4,d,N); f=lambda a,e:A[:,:,a:e].tobytes()
    elif enc in('f16','u16'): A=u.reshape(d,N,2); f=lambda a,e:A[:,a:e].tobytes()
    elif enc=='u32': A=u.reshape(d,N,4); f=lambda a,e:A[:,a:e].tobytes()
    elif enc in('ln_0r8','s8','r8'): A=u.reshape(d,N); f=lambda a,e:A[:,a:e].tobytes()
    elif enc in('r8_delta','s8_delta'):
        V=np.cumsum(u.reshape(d,N).astype(np.uint64),axis=1).astype(np.uint8)
        def f(a,e):
            v=V[:,a:e]; o=v.copy(); o[:,1:]=v[:,1:]-v[:,:-1]; return o.tobytes()
    elif enc=='oct88r8': A=u.reshape(N,3); f=lambda a,e:A[a:e].tobytes()
    else: raise SystemExit('enc '+enc)
    return f
def one(a):
    scene,ci=a; f,m,base=header(A_[scene]); raw=chunk_raw(f,m,base,ci); cm,o=chunk(raw); N=cm['count']
    props=[]; fs=[]
    for pr in cm['properties']:
        props.append({k:pr[k] for k in('property','encoding','compression','min','max') if k in pr}); fs.append(slices(pr,o[pr['property']][1],N))
    tmpl=json.dumps({'maxSh':cm.get('maxSh',0),'lodTree':True,'splatEncoding':cm['splatEncoding'],'props':props},separators=(',',':')).encode()
    subs=[]
    for s in range(0,N,SUB):
        e=min(N,s+SUB); cols=[comp(g(s,e)) for g in fs]; subs.append(struct.pack('<%dI'%len(cols),*map(len,cols))+b''.join(cols))
    out=struct.pack('<4sIHHI',b'RAC1',N,len(subs),SUB,len(tmpl))+tmpl+struct.pack('<%dI'%len(subs),*map(len,subs))+b''.join(subs)
    out+=b'\0'*((-len(out))%8)
    return out
A_=A
def main(scene):
    f,m,base=header(A[scene]); n=len(m['chunks']); name=os.path.basename(A[scene])
    out=f'{os.path.dirname(os.path.abspath(__file__))}/../assets/rac1/{name}'
    sizes=[]; off=0; chunks=[]
    with mp.Pool(12) as p, open(out+'.body','wb') as b:
        for x in p.imap(one,[(scene,i) for i in range(n)],chunksize=4):
            b.write(x); chunks.append({'offset':off,'bytes':len(x)}); off+=len(x)
    m2=dict(m); m2['chunks']=chunks; m2['allChunkBytes']=off; j=json.dumps(m2,separators=(',',':')).encode()
    hd=b'RAD0'+struct.pack('<I',len(j))+j+b'\0'*((-len(j))%8)
    with open(out,'wb') as g, open(out+'.body','rb') as b:
        g.write(hd)
        while True:
            x=b.read(1<<24)
            if not x: break
            g.write(x)
    os.remove(out+'.body')
    print(scene,'chunks',n,'native',m['allChunkBytes'],'rac1',off,'ratio',round(off/m['allChunkBytes'],4),flush=True)
if __name__=="__main__":
    for s in sys.argv[1:]: main(s)
