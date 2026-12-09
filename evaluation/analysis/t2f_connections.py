#!/usr/bin/env python3
"""R15 Task 2f (read-only): per real-network batch x arm, number of distinct connections, new connections, responses from disk
cache, response status codes and NIC rx bytes, from raw runs/<b>/<id>/{cdp.json,DONE.json}. Throttled: rll (LAN Ethernet), rlc
(COS Wi-Fi); unthrottled: rne (LAN_ETH, COS_ETH), rn4 (LAN_WIFI), rn5 (COS_WIFI). Output t2f.txt (argv[1])."""
import json, os, sys, collections, statistics as st
A = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; OUT = sys.argv[1]; L = []
def P(*a): s = ' '.join(str(x) for x in a); L.append(s); print(s)
G = collections.defaultdict(list)
for b in ('rll', 'rlc', 'rne', 'rn4', 'rn5'):
    for tid in sorted(os.listdir(f'{A}/runs/{b}')):
        d = f'{A}/runs/{b}/{tid}'
        if not os.path.exists(d + '/DONE.json') or not os.path.exists(d + '/cdp.json'): continue
        D = json.load(open(d + '/DONE.json'))
        if D.get('error'): continue
        ev = json.load(open(d + '/cdp.json')); R = [e for e in ev if e[0] == 'resp']
        conns = {(e[5], e[7]) for e in R}; new = sum(1 for e in R if not e[8]); cache = sum(1 for e in R if e[9]); stat = collections.Counter(e[3] for e in R)
        G[(b, D['net'], D['arm'], 'thr' if D.get('throttle') else 'unthr')].append(dict(conn=len(conns), new=new, cache=cache, nreq=sum(1 for e in ev if e[0] == 'req'), s200=stat.get(200, 0), s206=stat.get(206, 0), rx=D['nic_delta']['rx'] / 1e6, thr=str(D.get('throttle'))))
q = lambda v: f'{st.median(v)} [{min(v)},{max(v)}]'
for k in sorted(G):
    V = G[k]
    P(f'{k[0]:4s} {k[1]:9s} {k[3]:5s} {k[2]:14s} n={len(V):2d} conns {q([x["conn"] for x in V]):14s} new-conn resp {q([x["new"] for x in V]):14s} disk-cache resp {q([x["cache"] for x in V]):12s} '
      f'200 {q([x["s200"] for x in V]):12s} 206 {q([x["s206"] for x in V]):14s} req {q([x["nreq"] for x in V]):14s} NIC rx MB med {st.median(x["rx"] for x in V):.0f} throttle {set(x["thr"] for x in V)}')
open(OUT + '/t2f.txt', 'w').write('\n'.join(L) + '\n')
