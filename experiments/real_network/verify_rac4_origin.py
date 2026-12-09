#!/usr/bin/env python3
"""Read-only verification of RAC4 assets on an origin. usage: verify_rac4_origin.py COS|LAN [cozy,coit,...]   (exit 0 = deployable)"""
import subprocess,os,sys,random,json
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; N={"cozy":"cozy-spaceship_2-lod.rad","coit":"coit-40m-sh1-lod.rad","hobbiton":"tijerin_w6_hobbiton-lod.rad","poland":"poland-lod.rad"}
B={"COS":"https://CLOUD-BUCKET.example.com/rac4/","LAN":"https://LAN-HOST:8080/models/rac4/"}
o=sys.argv[1]; sc=(sys.argv[2] if len(sys.argv)>2 else "cozy,coit").split(','); env={k:v for k,v in os.environ.items() if 'proxy' not in k.lower()}; k=["-k"] if o=="LAN" else []
crc={l.split()[0].split('/')[-1]:l.split()[2] for l in open(E+'/realnet/rac4_crc64.txt')}; rng=random.Random(11); allok=True; out=[]
def cur(*a): return subprocess.run(["curl","-s","-m","40",*k,*a],capture_output=True,env=env).stdout
for s in sc:
    n=N[s]; loc=f'{E}/assets/rac4/{n}'; sz=os.path.getsize(loc); u=B[o]+n; h=cur("-o","/dev/null","-D","-","-r","0-99",u).decode(errors='ignore'); H={x.split(':',1)[0].strip().lower():x.split(':',1)[1].strip() for x in h.splitlines() if ':' in x}; st=h.split()[1] if h else None; r=dict(scene=s,url=u,status=st,content_range=H.get('content-range'),size_ok=H.get('content-range','').endswith('/'+str(sz)),accept_ranges=H.get('accept-ranges'),etag=H.get('etag'),crc64_ok=(H['x-cos-hash-crc64ecma']==crc[n]) if 'x-cos-hash-crc64ecma' in H else 'n/a')
    f=open(loc,'rb'); good=0; tot=24
    for i in range(tot):
        a=0 if i==0 else sz-65536 if i==1 else rng.randrange(0,sz-65536); f.seek(a); good+=cur("-r",f"{a}-{a+65535}",u)==f.read(65536)
    r['ranges_identical']=f'{good}/{tot}'; r['ok']=bool(st=='206' and r['size_ok'] and r['crc64_ok'] in(True,'n/a') and good==tot); allok&=r['ok']; out.append(r); print(json.dumps(r))
print('DEPLOYABLE' if allok else 'NOT DEPLOYABLE'); sys.exit(0 if allok else 1)
