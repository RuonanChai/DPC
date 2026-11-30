"""G_model: asset structure needed by the analytical model (read-only; RAD headers + LoD tree columns only).
Outputs audits/G_model/ASSET_STRUCT.json with, per scene x asset (native 65,536-splat chunks; fine16k ~16,384-splat chunks;
rac4 base layer): chunk count, bytes per chunk, bytes per splat, header bytes, and the LoD *chunk dependency depth*
d(c) = 0 for chunks with no parent chunk, else 1 + max d(parent chunk), where parent chunk p of c = a chunk p != c that holds
a node whose child range lies in c (same definition as analysis/chunk_parents.py). Depth is the number of serial
request->decode->expose stages that must precede a request for c under parent-before-child exposure.
Run: nice -n 19 python3 audits/G_model/assets_struct.py"""
import sys, os, json, multiprocessing as mp, numpy as np
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; sys.path.insert(0, E + '/analysis')
from radlib import header, chunk_raw, chunk
FN = {'coit': 'coit-40m-sh1-lod.rad', 'cozy': 'cozy-spaceship_2-lod.rad', 'hobbiton': 'tijerin_w6_hobbiton-lod.rad', 'poland': 'poland-lod.rad'}

def tree(a):
    p, ci = a; f, m, b = header(p); cm, o = chunk(chunk_raw(f, m, b, ci))
    cc = np.frombuffer(o['child_count'][1], '<u2').astype(np.int64); cs = np.frombuffer(o['child_start'][1], '<u4').astype(np.int64)
    k = cc > 0; a0 = cs[k] >> 16; e0 = (cs[k] + cc[k] - 1) >> 16
    par = set()
    for x, y in {(int(i), int(j)) for i, j in zip(a0, e0)}:
        for z in range(x, y + 1):
            if z != ci: par.add(z)
    return ci, sorted(par), int(cm.get('count', len(cc)) if isinstance(cm, dict) else len(cc))

def depth_of(n, children_of):
    P = [[] for _ in range(n)]
    for p, ch in children_of.items():
        for c in ch:
            if c < n: P[c].append(p)
    d = [-1] * n; back = 0
    for c in range(n):  # file order is parent-first; parents with index > c would be back edges
        ps = [p for p in P[c] if p < c]; back += len(P[c]) - len(ps)
        d[c] = 0 if not ps else 1 + max(d[p] for p in ps)
    return d, back

def main():
    out = {}
    for s, fn in FN.items():
        for a in ('native', 'fine16k', 'rac4'):
            p = f'{E}/assets/{a}/{fn}'; f, m, b = header(p); ch = m['chunks']; n = len(ch)
            by = np.array([c['bytes'] for c in ch], float)
            rec = dict(n_chunks=n, header_bytes=b, chunk_bytes_med=float(np.median(by)), chunk_bytes_mean=float(by.mean()),
                       chunk_bytes_c0=int(by[0]), splats=int(m['count']), chunk_splats=int(m.get('chunkSize') or 65536),
                       bytes_per_splat=float(by.sum() / m['count']), offsets=[int(c['offset']) for c in ch], bytes=[int(x) for x in by])
            if a in ('native', 'fine16k'):
                with mp.Pool(6) as pool: res = pool.map(tree, [(p, i) for i in range(n)], chunksize=16)
                kids = {ci: par for ci, par, _ in res}  # 'par' here = chunks holding this chunk's children
                d, back = depth_of(n, kids); d = np.array(d)
                rec.update(depth=[int(x) for x in d], depth_max=int(d.max()), back_edges=back,
                           depth_hist={int(k): int(v) for k, v in zip(*np.unique(d, return_counts=True))})
                print(s, a, n, 'depth max', d.max(), 'hist', rec['depth_hist'] if len(rec['depth_hist']) < 30 else '...', 'back', back, flush=True)
            else:
                print(s, a, n, flush=True)
            out[f'{s}/{a}'] = rec
    json.dump(out, open(f'{E}/audits/G_model/ASSET_STRUCT.json', 'w'))

if __name__ == '__main__':
    main()
