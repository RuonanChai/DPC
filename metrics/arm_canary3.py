import json,os,sys
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/runs/uc3/'; bad=[]; ROOT={}
for d in sorted(os.listdir(E)):
    if not os.path.exists(E+d+'/DONE.json'): continue
    D=json.load(open(E+d+'/DONE.json')); r=json.load(open(E+d+'/R.json')); n=json.load(open(E+d+'/net.json')); L=[x for x in n['log'] if not x['aborted']]; ev=sorted([(x['t_req'],1) for x in L]+[(x['end'],-1) for x in L if x['end'] and x['end']>1e12]); c=p=0
    for _,s in ev: c+=s; p=max(p,c)
    sg=(r['sdl'] or {}).get('sgss'); dr=(r['caps'].get('10000') or {}).get('drawn',0); ac=r.get('ac') or {}
    print(d,'err',D['error'],'wire',p,'drawn10',dr,'sgss',sg and {k:sg[k] for k in('calls','reorders','gated')},r['fork'],D['module_sha'][:8])
    if D['error'] or p>3 or not r['fv_run'] or len(r['caps'])<9: bad.append((d,D['error'],p))
    if any(not e.startswith('warn:') for e in r['errs'] if 'KHR' not in e): bad.append((d,r['errs'][:1]))
    if 'sgss' in D['arm']:
        if not(sg and sg['reorders']>0): bad.append((d,'not reordering'))
        if dr<1.5*65536: bad.append((d,'no progress past root',dr))
    if ac.get('errors'): bad.append((d,ac['errors'][:1]))
# dependency gate (uses metrics/dependency_block.py on uc3)
import subprocess,csv
subprocess.run([sys.executable,'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/metrics/dependency_block.py','uc3','od,sgss-dep,sgss-res'],check=False)
DP='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/metrics/DEPENDENCY_uc3.csv'
if os.path.exists(DP):
    for r in csv.DictReader(open(DP)):
        if r['arm'] in('sgss-dep','sgss-res'):
            nv=int(r['never_ready'])/max(1,int(r['n']))
            if float(r['r_at_upload'])<0.9 or nv>0.2: bad.append((r['id'],'dependency gate',r['r_at_upload'],round(nv,2)))
else: bad.append('no dependency csv')
print('BAD',bad); sys.exit(1 if bad else 0)
