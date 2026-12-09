import json,os,sys
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/runs/uc2/'; bad=[]; A=[d for d in sorted(os.listdir(E)) if os.path.exists(E+d+'/DONE.json')]
if len(A)!=18: bad.append(('count',len(A)))
for d in A:
    D=json.load(open(E+d+'/DONE.json')); r=json.load(open(E+d+'/R.json')); n=json.load(open(E+d+'/net.json')); L=[x for x in n['log'] if not x['aborted']]; ev=sorted([(x['t_req'],1) for x in L]+[(x['end'],-1) for x in L if x['end'] and x['end']>1e12]); c=p=0
    for _,s in ev: c+=s; p=max(p,c)
    sg=(r['sdl'] or {}).get('sgss'); ac=r.get('ac') or {}; a=D['arm']; print(d,'err',D['error'],'caps',len(r['caps']),'FV',round(r['fv_run'] or -1),'wire',p,'sgss',sg,'enh',ac.get('enhanced'),'fork',r['fork'],D['module_sha'][:8],D['asset_dir'])
    if D['error'] or len(r['caps'])<9 or not r['fv_run'] or p>3: bad.append((d,D['error'],len(r['caps']),p))
    if any(not e.startswith('warn:') for e in r['errs'] if 'KHR' not in e): bad.append((d,'page error',r['errs'][:2]))
    if 'sgss' in a and not(sg and sg['reorders']>0 and sg['scored']>0): bad.append((d,'sgss not reordering',sg))
    if 'sgss' not in a and sg: bad.append((d,'sgss active in non-sgss arm'))
    if a=='rac4-od-noenh' and (ac.get('enhanced') or ac.get('enh_bytes')): bad.append((d,'noenh fetched enhancement'))
    if D['trace'].startswith('iv_'):
        P=[f[11:14] for f in r['frames'] if len(f)>=14]
        if not P or max(abs(P[-1][i]-P[0][i]) for i in range(3))<0.05: bad.append((d,'camera did not move or no pose log'))
    if ac.get('errors'): bad.append((d,'ac errors',ac['errors'][:1]))
    if a=='rac4-sgss-adapt' and (ac.get('head_bytes')): bad.append((d,'head stream used'))
print('BAD',bad); sys.exit(1 if bad else 0)
