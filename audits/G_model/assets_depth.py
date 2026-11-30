"""G_model: exact serial-stage depth of LoD nodes under two chunkings of the SAME native LoD tree.
T(node) = number of chunk boundaries crossed on the root->node ancestry path (root = node 0, T=0).
A node can be traversed only after the T(node)+1 chunks on its ancestry path have been fetched+decoded in sequence,
so T+1 is the minimal number of serial request stages (each >= one RTT) before that node can be drawn.
Chunkings: native (65,536 splats, chunk = idx>>16) and fine16k (re-derived with the same deterministic cut rule as
analysis/repack_fine.py: <=16,384 splats, never splitting a sibling group).
Output: ASSET_DEPTH.json {scene: {chunking: {nodes_by_stage:[...], chunks_by_stage:[...], bytes_by_stage:[...]}}}.
Run: nice -n 19 python3 audits/G_model/assets_depth.py"""
import sys, json, multiprocessing as mp, numpy as np
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; sys.path.insert(0, E + '/analysis')
from radlib import header, chunk_raw, chunk, A
FN = {'coit': 'coit-40m-sh1-lod.rad', 'cozy': 'cozy-spaceship_2-lod.rad', 'hobbiton': 'tijerin_w6_hobbiton-lod.rad', 'poland': 'poland-lod.rad'}
MAXS = 12

def tree(a):
    s, ci = a; f, m, b = header(A[s]); cm, o = chunk(chunk_raw(f, m, b, ci))
    return np.frombuffer(o['child_count'][1], '<u2').copy(), np.frombuffer(o['child_start'][1], '<u4').copy()

def run(s):
    f, m, b = header(A[s]); n = len(m['chunks'])
    with mp.Pool(6) as p: tr = p.map(tree, [(s, i) for i in range(n)], chunksize=8)
    cc = np.concatenate([x[0] for x in tr]).astype(np.int64); cs = np.concatenate([x[1] for x in tr]).astype(np.int64); N = len(cc)
    g = (cs >> 16) * 65536 + (cs & 0xffff)  # global child start index (native encoding)
    # fine16k cut, identical rule to repack_fine.py
    d = np.zeros(N + 2, np.int32); z = cc > 1; np.add.at(d, cs[z] + 1, 1); np.add.at(d, cs[z] + cc[z], -1); inner = np.cumsum(d)[:N] > 0
    cut = [0]
    while cut[-1] < N:
        t = min(cut[-1] + 16384, N)
        while t < N and inner[t]: t -= 1
        cut.append(t)
    cut = np.array(cut)
    ch65 = lambda i: i >> 16; ch16 = lambda i: np.searchsorted(cut, i, side='right') - 1
    T65 = np.full(N, -1, np.int16); T16 = np.full(N, -1, np.int16); T65[0] = 0; T16[0] = 0
    fr = np.array([0], np.int64); lev = 0
    while len(fr):
        k = fr[cc[fr] > 0]
        if not len(k): break
        cnt = cc[k]; st = g[k]; par = np.repeat(k, cnt); kids = np.repeat(st, cnt) + (np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt))
        ok = (kids < N) & (kids > par); kids, par = kids[ok], par[ok]
        T65[kids] = T65[par] + (ch65(kids) != ch65(par)); T16[kids] = T16[par] + (ch16(kids) != ch16(par))
        fr = kids; lev += 1
    out = {'levels': lev, 'nodes': int(N), 'unreached': int((T65 < 0).sum())}
    fine = header(f'{E}/assets/fine16k/{FN[s]}')[1]['chunks']
    for name, T, chf, nch, byts in (('native', T65, ch65, n, [c['bytes'] for c in m['chunks']]), ('fine16k', T16, ch16, len(cut) - 1, [c['bytes'] for c in fine])):
        cidx = chf(np.arange(N)); Dc = np.full(nch, 10**4, np.int64); np.minimum.at(Dc, cidx[T >= 0], T[T >= 0].astype(np.int64))
        byts = np.array(byts[:nch], float)
        out[name] = dict(n_chunks=int(nch), nodes_by_stage=[int((T[T >= 0] <= q).sum()) for q in range(MAXS)],
                         chunks_by_stage=[int((Dc <= q).sum()) for q in range(MAXS)], bytes_by_stage=[float(byts[Dc <= q].sum()) for q in range(MAXS)],
                         node_T_median=float(np.median(T[T >= 0])), node_T_max=int(T.max()))
    print(s, json.dumps({k: (v if not isinstance(v, dict) else {kk: vv[:8] if isinstance(vv, list) else vv for kk, vv in v.items()}) for k, v in out.items()}), flush=True)
    return out

if __name__ == '__main__':
    R = {s: run(s) for s in ('cozy', 'hobbiton', 'coit', 'poland')}
    json.dump(R, open(f'{E}/audits/G_model/ASSET_DEPTH.json', 'w'), indent=1)
