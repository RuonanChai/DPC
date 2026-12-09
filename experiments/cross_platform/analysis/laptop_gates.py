"""Canary/validity gates from logs only (no image metrics). usage: python analysis/laptop_gates.py runs/<batch>"""
import json, glob, os, sys
E = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = json.load(open(os.path.join(E, 'prereg', 'PREREG_LAPTOP.json')))['frozen']
WANT = {'od': P['fork/spark.frozen.module.js'], 'od-opt': P['fork/spark.od-opt.module.js'], 'ac4': P['fork/spark.dls-v5-ac41.module.js'], 'rac4-od-noenh': P['fork/spark.dls-v5-ac41.module.js']}
def maxconc(iv):
    ev = sorted([(a, 1) for a, b in iv] + [(b, -1) for a, b in iv]); c = m = 0
    for _, d in ev: c += d; m = max(m, c)
    return m
rows = []
for d in sorted(glob.glob(os.path.join(E, sys.argv[1], '*', 'DONE.json'))):
    D = json.load(open(d)); r = os.path.dirname(d); g = {'id': D['id'], 'arm': D['arm']}
    g['harness_ok'] = D.get('error') is None; g['module_ok'] = D['module_sha'] == WANT[D['arm']]
    try:
        R = json.load(open(os.path.join(r, 'R.json'))); g['gpu_ok'] = 'NVIDIA' in (R.get('gpu') or ''); g['fv_ok'] = any(f[3] > 0 for f in R['frames'])
    except Exception as e: g['gpu_ok'] = g['fv_ok'] = False
    L = json.load(open(os.path.join(r, 'net.json')))['log'] if not D.get('cos') else []
    g['wire_ok'] = maxconc([(x['t_req'], x['end'] or x['t_req']) for x in L if not x['aborted']]) <= 3 if L else True
    if D['arm'] == 'od-opt' and L:
        o = (D.get('ext') or {}).get('opt') or {}; z = [x for x in L if x['start'] == 0]
        g['head_ok'] = o.get('head_reqs') == 1 and len(z) == 1 and z[0]['len'] == 1048576 and not o.get('errors')
    g['pass'] = all(v for k, v in g.items() if k.endswith('_ok')); rows.append(g)
for g in rows: print(json.dumps(g))
json.dump(rows, open(os.path.join(E, sys.argv[1].rstrip('/\\') + '_GATES.json'), 'w'), indent=1)
print('ALL PASS' if rows and all(g['pass'] for g in rows) else 'GATE FAILURE')
