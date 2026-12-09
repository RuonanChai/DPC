#!/usr/bin/env python3
"""R15 Task 2e (read-only): Fig. 2 waterfall pair u1b-hobbiton-random_walk-r1 (OD vs DPC). Requests issued in the first 3 s from
runs/u1b/<id>/net.json (same window rule as make_v6_trace.py), mapped to chunk indices through the asset headers (analysis/radlib.header),
and commits (R.json O.up, 0..3000 ms). Output t2e.txt (argv[1])."""
import sys, json, numpy as np
sys.dont_write_bytecode = True
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; sys.path.insert(0, E + '/analysis'); from radlib import header
OUT = sys.argv[1]; L = []
def P(*a): s = ' '.join(str(x) for x in a); L.append(s); print(s)
FN = {'hobbiton': 'tijerin_w6_hobbiton-lod.rad'}
S = {}
for arm in ('od', 'ac4'):
    d = f'{E}/runs/u1b/u1b-hobbiton-random_walk-r1-{arm}'; D = json.load(open(d + '/DONE.json')); r = json.load(open(d + '/R.json')); n = json.load(open(d + '/net.json')); tw = r['t0_wall']
    f, m, b = header(f"{E}/assets/{D['asset_dir']}/{FN['hobbiton']}"); off = np.array([c['offset'] for c in m['chunks']]) + b; by = np.array([c['bytes'] for c in m['chunks']])
    Lg = sorted([x for x in n['log'] if x['t_req'] - tw <= 3000], key=lambda x: x['t_req'])
    up = [e for e in (r.get('O') or {}).get('up') or [] if 0 <= e[3] <= 3000]
    P(f'== {arm}: asset {D["asset_dir"]} module {D["module_sha"][:8]} header {b} B, chunks {len(off)}, requests in 0-3 s: {len(Lg)}, commits in 0-3 s: {len(up)}, distinct committed chunks {len({int(e[0]) for e in up})}')
    rows = []
    for x in Lg:
        c = int(np.searchsorted(off, x['start'], side='right') - 1) if x['start'] >= b else -1
        part = 'header' if c < 0 else ('whole chunk' if x['start'] == off[c] and x['len'] == by[c] else f'part of chunk (offset {x["start"]-off[c]}, chunk bytes {by[c]})')
        rows.append((c, x['len'])); P(f'   t_req {(x["t_req"]-tw)/1000:6.3f} s  range {x["range"]:28s} len {x["len"]:8d} sent {x["sent"]:8d} aborted {x["aborted"]!s:5s} chunk {c:3d} {part}')
    S[arm] = dict(chunks=[c for c, _ in rows], lens=[l for _, l in rows], bytes=sum(l for _, l in rows), sent=sum(x['sent'] or 0 for x in Lg), aborted=sum(x['aborted'] for x in Lg))
    P(f'   commits by chunk: {sorted({int(e[0]): 0 for e in up})}  units per chunk: { {c: sum(1 for e in up if int(e[0])==c) for c in sorted({int(e[0]) for e in up})} }')
P('chunk sequences: OD', S['od']['chunks'], '| DPC', S['ac4']['chunks'])
P('requested bytes (range lengths) OD', S['od']['bytes'], 'DPC', S['ac4']['bytes'], '| bytes sent OD', S['od']['sent'], 'DPC', S['ac4']['sent'], '| aborted OD', S['od']['aborted'], 'DPC', S['ac4']['aborted'])
open(OUT + '/t2e.txt', 'w').write('\n'.join(L) + '\n')
