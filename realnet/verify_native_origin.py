#!/usr/bin/env python3
"""Read-only check of the ORIGINAL RAD objects at the COS bucket root against local originals: 206, total size, x-cos-hash-crc64ecma vs local CRC64, 24 random 64 KiB ranges byte-identical."""
import subprocess,os,sys,random,json
L={l.split()[0].split('/')[-1]:(int(l.split()[1]),l.split()[2]) for l in open('/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/realnet/local_crc64.txt')}
P={'cozy-spaceship_2-lod.rad':'/home/ruonanchai/research/DLS/spark-main/paper_materials/cozy-spaceship_2-lod.rad','coit-40m-sh1-lod.rad':'/home/ruonanchai/research/DLS/spark-main/examples/streaming-lod/coit-40m-sh1-lod.rad','poland-lod.rad':'/home/ruonanchai/research/DLS/spark-main/paper_materials/poland-lod.rad','tijerin_w6_hobbiton-lod.rad':'/home/ruonanchai/research/DLS/spark-main/paper_materials/tijerin_w6_hobbiton-lod.rad'}
env={k:v for k,v in os.environ.items() if 'proxy' not in k.lower()}; B='https://CLOUD-BUCKET.example.com/'; rng=random.Random(12); ok=True
cur=lambda *a: subprocess.run(['curl','-s','-m','40',*a],capture_output=True,env=env).stdout
for n,loc in P.items():
    sz,crc=L[n]; h=cur('-o','/dev/null','-D','-','-r','0-99',B+n).decode(errors='ignore'); H={x.split(':',1)[0].strip().lower():x.split(':',1)[1].strip() for x in h.splitlines() if ':' in x}; st=h.split()[1] if h else None
    f=open(loc,'rb'); good=0
    for i in range(24):
        a=0 if i==0 else sz-65536 if i==1 else rng.randrange(0,sz-65536); f.seek(a); good+=cur('-r',f'{a}-{a+65535}',B+n)==f.read(65536)
    r=dict(object=n,status=st,content_range=H.get('content-range'),size_ok=H.get('content-range','').endswith('/'+str(sz)),crc64_remote=H.get('x-cos-hash-crc64ecma'),crc64_local=crc,crc64_ok=H.get('x-cos-hash-crc64ecma')==crc,last_modified=H.get('last-modified'),ranges_identical=f'{good}/24'); r['ok']=st=='206' and r['size_ok'] and r['crc64_ok'] and good==24; ok&=r['ok']; print(json.dumps(r))
print('ORIGINALS_OK' if ok else 'ORIGINALS_PROBLEM'); sys.exit(0 if ok else 1)
