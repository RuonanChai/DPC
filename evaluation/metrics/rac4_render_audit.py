"""RAC4 correctness audit (render level + metadata): PSNR/SSIM/LPIPS/max abs/pixel-diff distribution for rac4eq (512-page cap) and eq2 runs; header-level count/chunk equality."""
import json,os,glob,csv,numpy as np,torch,lpips,sys
from skimage.metrics import structural_similarity as ssim
sys.path.insert(0,'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/analysis'); from radlib import header,A
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'; W,H=1280,720; torch.set_num_threads(8); net=lpips.LPIPS(net='alex',verbose=False).eval()
rd=lambda p: np.frombuffer(open(p,'rb').read(),np.uint8).reshape(H,W,4)[::-1,:,:3].astype(np.float64)
T=lambda x: torch.from_numpy(x.copy()).permute(2,0,1)[None].float()/127.5-1
meta=[]
for s in A:
    f,m,b=header(A[s]); g,m4,b4=header(E+'assets/rac4/'+os.path.basename(A[s]))
    meta.append(dict(scene=s,count_native=m['count'],count_rac4=m4['count'],chunks_native=len(m['chunks']),chunks_rac4=len(m4['chunks']),lodTree_equal=m.get('lodTree')==m4.get('lodTree'),other_keys_equal=all(m.get(k)==m4.get(k) for k in m if k not in('chunks','allChunkBytes'))))
pairs=[]
for s in('cozy','coit','hobbiton','poland'):
    pairs.append(('rac4eq-512pages',s,f'runs/rac4eq/rac4eq-{s}-orbit',f"runs/refs/{'ref-c' if s in('coit','poland') else 'ref-a'}-{s}-orbit"))
pairs+= [('eq2-256pages','coit','runs/eq2/eq2-coit-rac4-p256','runs/eq2/eq2-coit-native-p256'),('eq2-native-vs-native','cozy','runs/eq2/eq2-cozy-native-1','runs/eq2/eq2-cozy-native-2'),('eq2-rac4-vs-native','cozy','runs/eq2/eq2-cozy-rac4','runs/eq2/eq2-cozy-native-1')]
out=[]
for tag,s,a,b in pairs:
    for cp in(500,1000,1500,2000,3000,4000,5000,6500,8000,10000):
        pa,pb=E+a+f'/ref_{cp}.rgba',E+b+f'/ref_{cp}.rgba'
        if not(os.path.exists(pa) and os.path.exists(pb)): continue
        X,Y=rd(pa),rd(pb); d=np.abs(X-Y).mean(2); m=((X-Y)**2).mean()
        with torch.no_grad(): lp=float(net(T(X),T(Y)))
        out.append(dict(comparison=tag,scene=s,cp=cp,psnr=99.0 if m==0 else round(float(10*np.log10(65025/m)),2),ssim=round(float(ssim(X,Y,channel_axis=2,data_range=255,win_size=7)),5),lpips=round(lp,5),max_abs=float(np.abs(X-Y).max()),px_gt1=round(float((d>1).mean()),5),px_gt8=round(float((d>8).mean()),5),px_gt32=round(float((d>32).mean()),5)))
with open(E+'metrics/RAC4_RENDER_AUDIT.csv','w',newline='') as f: w=csv.DictWriter(f,list(out[0])); w.writeheader(); w.writerows(out)
with open(E+'metrics/RAC4_HEADER_AUDIT.csv','w',newline='') as f: w=csv.DictWriter(f,list(meta[0])); w.writeheader(); w.writerows(meta)
for m in meta: print(m)
import collections
g=collections.defaultdict(list); [g[(o['comparison'],o['scene'])].append(o) for o in out]
for k,v in g.items(): print(k,'n',len(v),'psnr med %.1f min %.1f'%(np.median([o['psnr'] for o in v]),min(o['psnr'] for o in v)),'ssim min %.4f'%min(o['ssim'] for o in v),'lpips max %.4f'%max(o['lpips'] for o in v),'px>8 max %.4f'%max(o['px_gt8'] for o in v),'px>32 max %.4f'%max(o['px_gt32'] for o in v))
