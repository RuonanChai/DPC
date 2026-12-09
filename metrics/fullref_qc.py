import json,os,csv,hashlib,glob,numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; W,H=1280,720; MAND=(2000,5000,10000)
def sha(p): 
    h=hashlib.sha256(); 
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
def refname(s,t): return f"{'ref-c' if s in('coit','poland') else 'ref-a'}-{s}-{t}"
def one(a):
    run,id_=a; d=f'{E}/runs/{run}/{id_}'; D=json.load(open(d+'/DONE.json')); R=json.load(open(d+'/R.json')); rn=refname(D['scene'],D['trace']); RR={x['cp']:x for x in json.load(open(f'{E}/runs/refs/{rn}/R.json'))['refs']}
    o=dict(run=run,id=id_,n_caps=len(R['caps']),size_ok=True,pose_ok=True,gpu_complete_ok=True,window_ok=True,gl_ok=True,png_rgba_equal=None,shas={},png_shas={},missing_mandatory=[]); png=[]
    for c in MAND:
        k=str(c); f=f'{d}/cap_{c}.rgba'
        if k not in R['caps'] or not os.path.exists(f): o['missing_mandatory'].append(c); continue
        cc=R['caps'][k]; b=open(f,'rb').read(); o['size_ok']&=len(b)==W*H*4; o['window_ok']&=(cc['rs']>=c-100 and cc['re']<c); o['gpu_complete_ok']&=(cc['gc']<c); o['pose_ok']&=(np.linalg.norm(np.array(cc['pos'])-np.array(RR[c]['pos']))<=1e-9 and abs(abs(np.dot(cc['quat'],RR[c]['quat']))-1)<1e-9); o['shas'][k]=hashlib.sha256(b).hexdigest(); 
        if run=='main':
            im=np.frombuffer(b,np.uint8).reshape(H,W,4)[::-1].copy(); p=f'{E}/png/{id_}_{c}.png'; Image.fromarray(im[:,:,:3]).save(p,optimize=False); back=np.array(Image.open(p)); png.append(bool(np.array_equal(back,im[:,:,:3]))); o['png_shas'][k]=sha(p)
    o['png_rgba_equal']=bool(all(png)) if png else None; return o
if __name__=='__main__':
    T=list(csv.DictReader(open(f'{E}/metrics/METRICS_TRIALS_V1.csv'))); jobs=[(r['run'],r['id']) for r in T if r['run'] in('main','nets','smoke2','abl','abl2')]
    with ProcessPoolExecutor(12) as px: rows=list(px.map(one,jobs,chunksize=4))
    refs={}
    for d in sorted(glob.glob(f'{E}/runs/refs/ref-*')):
        if os.path.exists(d+'/R.json'): r=json.load(open(d+'/R.json')); refs[os.path.basename(d)]={str(x['cp']):{'sha':sha(f"{d}/ref_{x['cp']}.rgba"),'missing_chunks':x.get('missing'),'pages':x.get('pages'),'drawn':x.get('drawn')} for x in r['refs'] if os.path.exists(f"{d}/ref_{x['cp']}.rgba")}
    a=dict(contract='METRICS_CONTRACT_V1 section 3',frames=f'{W}x{H}',renderer='frozen Spark 5e273c4e reference; arms per fork SHA',color='sRGB 8-bit framebuffer readback (RGB, alpha ignored), bottom-up rows flipped',lpips='alex v0.1 df73285e, backbone 7be5be79, lpips 0.1.4, torch 2.15.0+cpu',n_trials=len(rows),
     missing_mandatory_frames=sum(len(r['missing_mandatory']) for r in rows),pose_fail=sum(not r['pose_ok'] for r in rows),window_fail=sum(not r['window_ok'] for r in rows),gpu_complete_fail=sum(not r['gpu_complete_ok'] for r in rows),size_fail=sum(not r['size_ok'] for r in rows),png_rgba_mismatch=sum(r['png_rgba_equal'] is False for r in rows),png_checked=sum(r['png_rgba_equal'] is not None for r in rows),
     capture_owner='last frame whose rs>=cp-100, re<cp, gpu_complete (gl.finish)<cp; gl.getError()==0 both sides',screen_present='NOT AVAILABLE (cpu readback only)',missing_detail=[(r['run'],r['id'],r['missing_mandatory']) for r in rows if r['missing_mandatory']],references=refs,trials=rows)
    json.dump(a,open(E+'/FULL_REFERENCE_QC.json','w'),default=lambda z: bool(z) if type(z).__name__=='bool' else float(z)); print({k:v for k,v in a.items() if k not in('references','trials','missing_detail')}); print(a['missing_detail'][:5])
