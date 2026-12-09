"""Which early bytes matter (B1): per page removal at the 5 s frame. Contract: useful page := removal lowers PSNR by >=0.05 dB (frozen in PREREG_PROF)."""
import json,glob,os,csv,collections,sys,numpy as np
from concurrent.futures import ProcessPoolExecutor
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; sys.path.insert(0,E+'/analysis'); W,H=1280,720
def rd(p): return np.frombuffer(open(p,'rb').read(),np.uint8).reshape(H,W,4)[::-1,:,:3].astype(np.float32)
def psnr(a,b): m=((a-b)**2).mean(); return 99. if m==0 else float(10*np.log10(65025/m))
def job(d):
    D=json.load(open(d+'/DONE.json')); R=json.load(open(d+'/R.json')); ab=R.get('ablation'); rows=[]
    if not isinstance(ab,list): return [dict(id=D['id'],status='NO_ABLATION',detail=str(ab)[:120])]
    s,t=D['scene'],D['trace']; ref=rd(f"{E}/runs/refs/{'ref-c' if s in('coit','poland') else 'ref-a'}-{s}-{t}/ref_5000.rgba"); b=rd(d+'/abl_base1.rgba'); base=psnr(b,ref); cap=d+'/cap_5000.rgba'
    n=json.load(open(d+'/net.json')); by={}
    for x in ab[1:]:
        m=rd(f"{d}/abl_mask_{x['page']}.rgba"); dm=np.abs(m-b).mean(2); e0=np.abs(b-ref).mean(2); e1=np.abs(m-ref).mean(2)
        rows.append(dict(id=D['id'],status='OK',arm=D['arm'],scene=s,trace=t,rep=D['rep'],page=x['page'],chunk=x['chunk'],lookahead=x['lookahead'],drawn=x['drawn'],noise_equal=ab[0]['noise_equal'],restored=x['restored_equals_base'],psnr_base=base,psnr_without=psnr(m,ref),contribution_db=base-psnr(m,ref),pixels_changed_gt1=float((dm>1).mean()),pixels_helped=float(((e1-e0)>1).mean()),pixels_hurt=float(((e0-e1)>1).mean())))
    return rows
if __name__=='__main__':
    ds=[os.path.dirname(p) for p in sorted(glob.glob(f'{E}/runs/b1/*/R.json'))]
    with ProcessPoolExecutor(int(os.environ.get('W','2'))) as px: rows=[r for l in px.map(job,ds) for r in l]
    keys=[]; [keys.append(k) for r in rows for k in r if k not in keys]
    with open(E+'/professors/PAGE_USEFULNESS.csv','w',newline='') as f: w=csv.DictWriter(f,keys); w.writeheader(); w.writerows(rows)
    ok=[r for r in rows if r['status']=='OK']; print('trials',len(ds),'pages',len(ok),'restored all',all(r['restored'] for r in ok),'noise ok',all(r['noise_equal'] for r in ok),'bad',[r for r in rows if r['status']!='OK'][:3])
    for arm in('od','strict','ac4'):
        x=[r for r in ok if r['arm']==arm]; nr=[r for r in x if r['chunk']!=0]
        us=[r for r in x if r['contribution_db']>=0.05]; print(arm,'pages',len(x),'useful(>=0.05dB)',len(us),round(len(us)/len(x),3),'drawn splats on useful pages',round(sum(r['drawn'] for r in us)/max(1,sum(r['drawn'] for r in x)),3),'zero-pixel pages (<0.1% px)',sum(r['pixels_changed_gt1']<0.001 for r in x),'harmful pages (removal raises PSNR >0.05)',sum(r['contribution_db']<-0.05 for r in x))
    la=[r for r in ok if r['lookahead']]; print('STRICT lookahead pages',len(la),'useful',sum(r['contribution_db']>=0.05 for r in la),'zero-pixel',sum(r['pixels_changed_gt1']<0.001 for r in la),'harmful',sum(r['contribution_db']<-0.05 for r in la),'median contribution',round(float(np.median([r['contribution_db'] for r in la])),3) if la else None)
    C=collections.defaultdict(list); [C[(r['scene'],r['trace'])].append(r) for r in la]
    for k,v in sorted(C.items()): print('  lookahead',k,[(r['chunk'],round(r['contribution_db'],2)) for r in v])
    d=np.array([r['drawn'] for r in ok],float); c=np.array([r['contribution_db'] for r in ok]); rk=lambda a:np.argsort(np.argsort(a)); print('Spearman(drawn splats, PSNR contribution)',round(float(np.corrcoef(rk(d),rk(c))[0,1]),3),'n',len(d))
