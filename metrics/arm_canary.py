import json,glob,sys,numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/runs/uc/'; import os; bad=[]; R={}
A=[d for d in sorted(os.listdir(E)) if os.path.exists(E+d+'/DONE.json')]
if len(A)!=10: bad.append(('arm count',len(A)))
rank=json.load(open('/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/assets/sidecar/rank_cozy.json'))
for d in A:
    D=json.load(open(E+d+'/DONE.json')); r=json.load(open(E+d+'/R.json')); n=json.load(open(E+d+'/net.json')); L=[x for x in n['log'] if not x['aborted']]; ev=sorted([(x['t_req'],1) for x in L]+[(x['end'],-1) for x in L if x['end'] and x['end']>1e12]); c=p=0
    for _,s in ev: c+=s; p=max(p,c)
    s=r['sdl'] or {}; la=s.get('lookahead_chunks') or []; fork=r['fork']; print(d,'err',D['error'],'caps',len(r['caps']),'FV',round(r['fv_run'] or -1),'wire',p,'la',la[:8],'ac' if r.get('ac') else '','fork',fork,'module',D['module_sha'][:8],'asset',D['asset_dir'])
    if D['error'] or len(r['caps'])<9 or not r['fv_run'] or p>3: bad.append((d,D['error'],len(r['caps']),p))
    if any(not e.startswith('warn:') for e in r['errs'] if 'KHR' not in e): bad.append((d,'page error',r['errs'][:1]))
    a=D['arm']
    if 'strict' in a or 'partial' in a: 
        if a in('strict','rac4-strict') and not(la and la==sorted(la) and len(la)<=12): bad.append((d,'lookahead order',la))
    if 'progs' in a:
        pos=[rank.index(x) for x in la]; 
        if not la or pos!=sorted(pos): bad.append((d,'not in contribution order',la))
    if a in('od','rac4-od') and la: bad.append((d,'OD has lookahead',la))
    if a.startswith('rac4') or a.startswith('ac4'):
        if not r['ac'] or r['ac']['errors']: bad.append((d,'ac errors',r['ac'] and r['ac']['errors'][:1]))
        if a.startswith('rac4') and (r['ac'].get('head_bytes') or r['ac'].get('commits',0)<1): bad.append((d,'rac4 arm used head stream',r['ac'].get('head_bytes')))
print('BAD',bad); sys.exit(1 if bad else 0)
