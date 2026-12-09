"""RAC4 full-load correctness: AC4.1 reference capture on RAC4 vs native reference (frozen Spark on RAD), same checkpoint poses."""
import json,glob,os,numpy as np
from skimage.metrics import structural_similarity as ssim
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'; W,H=1280,720
rd=lambda p: np.frombuffer(open(p,'rb').read(),np.uint8).reshape(H,W,4)[::-1,:,:3].astype(np.float64)
out=[]
for d in sorted(glob.glob(E+'runs/rac4eq/rac4eq-*')):
    s=d.split('rac4eq-')[1].split('-')[0]; ref=E+f"runs/refs/{'ref-c' if s in('coit','poland') else 'ref-a'}-{s}-orbit"; R=json.load(open(d+'/R.json')); RR={x['cp']:x for x in json.load(open(ref+'/R.json'))['refs']}; ac=R.get('ac') or {}
    for x in R.get('refs',[]):
        cp=x['cp']; a=d+f'/ref_{cp}.rgba'; b=ref+f'/ref_{cp}.rgba'
        if not(os.path.exists(a) and os.path.exists(b)): continue
        A=rd(a); B=rd(b); m=((A-B)**2).mean(); pose=float(np.linalg.norm(np.array(x['pos'])-np.array(RR[cp]['pos']))) if 'pos' in x and 'pos' in RR.get(cp,{}) else float('nan')
        out.append(dict(scene=s,cp=cp,psnr=99. if m==0 else 10*np.log10(65025/m),ssim=float(ssim(A,B,channel_axis=2,data_range=255,win_size=7)),max_abs=float(np.abs(A-B).max()),frac_px_gt1=float((np.abs(A-B).mean(2)>1).mean()),pose_l2=pose,enhanced=ac.get('enhanced'),chunks=len(ac.get('chunks') or {})))
import csv
if out:
    with open(E+'metrics/RAC4_EQUIVALENCE.csv','w',newline='') as f: w=csv.DictWriter(f,list(out[0])); w.writeheader(); w.writerows(out)
for s in sorted({o['scene'] for o in out}):
    v=[o for o in out if o['scene']==s]; print(s,'cps',len(v),'PSNR min/median %.1f/%.1f'%(min(o['psnr'] for o in v),np.median([o['psnr'] for o in v])),'SSIM min %.4f'%min(o['ssim'] for o in v),'px>1 grey max %.4f'%max(o['frac_px_gt1'] for o in v),'pose max %s'%('NA' if all(np.isnan(o['pose_l2']) for o in v) else '%.2e'%np.nanmax([o['pose_l2'] for o in v])),'enhanced',v[0]['enhanced'],'of chunks',v[0]['chunks'])
