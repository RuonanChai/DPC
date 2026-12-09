#!/usr/bin/env python3
"""R15 Task 2c (read-only): share of received payload that belongs to requests whose last byte has not arrived, at 2 s and 5 s,
recomputed from the server byte logs runs/<batch>/<id>/net.json (definition of analysis/netfeat.py, re-implemented),
plus two variants (exclude aborted requests' bytes; exclude header bytes). Batches main and u1b at H20 (150 ms, 20 Mb/s).
Output: t2c.txt (argv[1])."""
import json, os, sys, glob, collections, numpy as np
A = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; OUT = sys.argv[1]; L = []
def P(*a): s = ' '.join(str(x) for x in a); L.append(s); print(s)
def feat(d):
    D = json.load(open(d + '/DONE.json'))
    if D.get('error') or D['cfg'].get('mode') != 'trial' or D['asset_dir'] != 'native': return None
    r = json.load(open(d + '/R.json')); n = json.load(open(d + '/net.json')); tw = r['t0_wall']
    log = {x['id']: x for x in n['log']}; ok = {i for i, x in log.items() if not x['aborted'] and x['end']}
    ab = {i for i, x in log.items() if x['aborted']}; hdr = {i for i, x in log.items() if x['start'] == 0}
    out = {}
    for t in (2000, 5000):
        B = [(tt, i, k) for tt, i, k in n['bytes'] if tt - tw <= t]; tot = sum(k for _, _, k in B)
        done = {i for i in ok if log[i]['end'] - tw <= t}; cb = sum(k for _, i, k in B if i in done)
        out[f'f{t}'] = (tot - cb) / tot if tot else np.nan
        tot2 = sum(k for _, i, k in B if i not in ab); out[f'f{t}_noabort'] = (tot2 - cb) / tot2 if tot2 else np.nan
        tot3 = sum(k for _, i, k in B if i not in hdr); cb3 = sum(k for _, i, k in B if i in done and i not in hdr); out[f'f{t}_nohdr'] = (tot3 - cb3) / tot3 if tot3 else np.nan
    return D, out
for batch in ('main', 'u1b'):
    G = collections.defaultdict(list); nets = set()
    for d in sorted(glob.glob(f'{A}/runs/{batch}/*')):
        if not os.path.exists(d + '/DONE.json') or not os.path.exists(d + '/net.json'): continue
        x = feat(d)
        if x and x[0]['arm'] in ('od', 'strict', 'od-ns', 'od16k-ns'): G[(x[0]['net'], x[0]['arm'], x[0]['module_sha'][:8])].append(x[1]); nets.add(x[0]['net'])
    for k, v in sorted(G.items()):
        m = lambda c: round(float(np.nanmedian([y[c] for y in v])) * 100, 1)
        P(f'{batch} {k} n={len(v)}: 2 s {m("f2000")}%  5 s {m("f5000")}%  | excl. aborted bytes: {m("f2000_noabort")}% / {m("f5000_noabort")}%  | excl. header: {m("f2000_nohdr")}% / {m("f5000_nohdr")}%  '
          f'IQR 2 s [{np.nanpercentile([y["f2000"] for y in v],25)*100:.1f},{np.nanpercentile([y["f2000"] for y in v],75)*100:.1f}]')
nets = json.load(open(f'{A}/harness/nets.json')) if os.path.exists(f'{A}/harness/nets.json') else {}
P('H20 definition in harness/nets.json:', nets.get('H20'))
open(OUT + '/t2c.txt', 'w').write('\n'.join(L) + '\n')
