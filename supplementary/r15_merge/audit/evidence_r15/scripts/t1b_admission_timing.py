#!/usr/bin/env python3
"""R15 Task 1b (read-only): timing of PRoGS-style lookahead admissions in the real-network batches (rne, rn4, rn5) and the
LA-Strict arm of the same batches; admissions in the scored 10-s window; rank positions used inside 10 s; deviation from manifest head.
Reads runs/<b>/<id>/R.json, DONE.json and assets/sidecar/rank_*.json. Writes t1b_timing.txt (argv[1])."""
import json, os, sys, collections, statistics as st
A = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; OUT = sys.argv[1]
rank = {s: json.load(open(f'{A}/assets/sidecar/rank_{s}.json')) for s in ('coit', 'cozy', 'hobbiton', 'poland')}
G = collections.defaultdict(list)
for b in ('rne', 'rn4', 'rn5', 'u1'):
    for tid in sorted(os.listdir(f'{A}/runs/{b}')):
        d = f'{A}/runs/{b}/{tid}/'
        if not os.path.exists(d + 'DONE.json'): continue
        D = json.load(open(d + 'DONE.json'))
        if D['arm'] not in ('progs-adapt', 'strict', 'partial'): continue
        R = json.load(open(d + 'R.json')); s = R.get('sdl') or {}
        la = s.get('lookahead_chunks') or []; lt = [x['perf_ms'] - R['t0'] for x in (s.get('lookahead_dispatch') or [])]
        enq = [(e[1], e[2]) for e in R['O']['ev'] if e[0] == 'fetch_enqueue']
        la10 = [c for c, t in zip(la, lt) if t <= 10000]
        pos10 = [rank[D['scene']].index(c) for c in la10] if D['arm'] == 'progs-adapt' else []
        G[(b, D['net'], D['arm'])].append(dict(scene=D['scene'], n=len(la), n2=sum(t <= 2000 for t in lt), n5=sum(t <= 5000 for t in lt), n10=len(la10),
            nenq10=sum(1 for t, _ in enq if t <= 10000), dem=s.get('lookahead_later_demanded'), bytes=s.get('lookahead_bytes') or 0,
            outside_head10=sum(1 for c in la10 if c > 3), maxpos10=max(pos10) if pos10 else None))
L = []
def q(v): v = sorted(v); return f'med {st.median(v)} [{v[0]},{v[-1]}]'
for k in sorted(G):
    V = G[k]
    L.append(f"{k[0]}:{k[1]}:{k[2]} n={len(V)} | adm total {q([x['n'] for x in V])} | <=2s {q([x['n2'] for x in V])} | <=5s {q([x['n5'] for x in V])} | <=10s {q([x['n10'] for x in V])} "
             f"| sessions with >3 adm in 10 s {sum(x['n10']>3 for x in V)} | chunks>3 admitted in 10 s {q([x['outside_head10'] for x in V])} | share of 10-s enqueues {q([round(x['n10']/max(1,x['nenq10']),3) for x in V])} "
             f"| later demanded/adm {sum(x['dem'] or 0 for x in V)}/{sum(x['n'] for x in V)} | LA MB med {st.median(x['bytes'] for x in V)/1e6:.1f}")
    if k[2] == 'progs-adapt':
        for s in rank:
            W = [x for x in V if x['scene'] == s]
            if W: L.append(f"    {s:9s} adm<=10s {[x['n10'] for x in W]} maxrankpos<=10s {[x['maxpos10'] for x in W]} total {[x['n'] for x in W]}")
open(f'{OUT}/t1b_timing.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
