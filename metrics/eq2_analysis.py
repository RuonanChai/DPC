"""PREREG_EQ2 analysis: RAC4 vs native under the same residency cap (coit) and native-vs-native noise floor (cozy)."""
import json,os,numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/runs/eq2/'; W,H=1280,720
rd=lambda p: np.frombuffer(open(p,'rb').read(),np.uint8).reshape(H,W,4)[::-1,:,:3].astype(np.float64)
ps=lambda a,b: float(10*np.log10(65025/max(((a-b)**2).mean(),1e-12)))
def load(i): R=json.load(open(E+i+'/R.json')); return {x['cp']:x for x in R['refs']},R.get('ac') or {}
out={}
for scene,pairs in(('coit',[('eq2-coit-rac4-p256','eq2-coit-native-p256')]),('cozy',[('eq2-cozy-native-1','eq2-cozy-native-2'),('eq2-cozy-rac4','eq2-cozy-native-1'),('eq2-cozy-rac4','eq2-cozy-native-2')])):
    for a,b in pairs:
        A,acA=load(a); B,_=load(b); rows=[]
        for cp in sorted(A):
            pa,pb=E+a+f'/ref_{cp}.rgba',E+b+f'/ref_{cp}.rgba'
            if os.path.exists(pa) and os.path.exists(pb): rows.append((cp,round(ps(rd(pa),rd(pb)),1),A[cp].get('drawn'),B.get(cp,{}).get('drawn'),A[cp].get('pages'),B.get(cp,{}).get('pages')))
        out[(a,b)]=rows; med=np.median([r[1] for r in rows])
        low=[r for r in rows if r[1]<60]; expl=all(r[2]!=r[3] for r in low)
        print(f'{a} vs {b}: median {med:.1f} dB; <60 dB at {len(low)}/{len(rows)}; all low ones have differing drawn counts: {expl}; enhanced {acA.get("enhanced")}')
        for r in rows: print('   cp',r[0],'psnr',r[1],'drawn',r[2],r[3],'pages',r[4],r[5])
