#!/usr/bin/env python3
"""R15 Task 1 (read-only): PRoGS-style arm in the real-network batches that feed Fig. 7 (rne LAN_ETH/COS_ETH, rn4 LAN_WIFI, rn5 COS_WIFI).
Reads runs/<b>/<id>/{DONE.json,R.json}, queue_*.jsonl, assets/sidecar/rank_<scene>.json, metrics/REAL_NETWORK_TRIALS.csv.
Writes t1_trials.csv, t1_pairs.csv, t1_summary.json, t1_contrasts.txt into the evidence_r15 dir (argv[1])."""
import json, csv, collections, statistics as st, os, sys, numpy as np
A = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; OUT = sys.argv[1]
BATCH = {'rne': ['queue_rne_lan.jsonl', 'queue_rne_cos.jsonl'], 'rn4': ['queue_rn4.jsonl'], 'rn5': ['queue_rn5.jsonl']}
SCENES = ('coit', 'cozy', 'hobbiton', 'poland')
rank = {s: json.load(open(f'{A}/assets/sidecar/rank_{s}.json')) for s in SCENES}
Q = {}
for b, qs in BATCH.items():
    for qf in qs:
        for l in open(f'{A}/{qf}'):
            t = json.loads(l); Q[(b, t['id'])] = t
def parse_init(s):
    if not s or 'window.__rankOrder=' not in s: return None
    return json.loads(s.split('window.__rankOrder=')[1].split(';')[0])
def load(b, tid):
    d = f'{A}/runs/{b}/{tid}/'
    if not os.path.exists(d + 'DONE.json'): return None
    D = json.load(open(d + 'DONE.json')); R = json.load(open(d + 'R.json')); s = R.get('sdl') or {}; ev = R['O']['ev']
    enq = [(e[1], e[2]) for e in ev if e[0] == 'fetch_enqueue']
    q = Q[(b, tid)]; qi = parse_init(q.get('init')); di = parse_init(D.get('init'))
    la = s.get('lookahead_chunks') or []
    return dict(batch=b, id=tid, net=D['net'], arm=D['arm'], scene=D['scene'], trace=D['trace'], rep=D['rep'], pair=D['pair'],
                module_sha=D['module_sha'][:8], fork=R.get('fork'), err=D.get('error'), route_if=D.get('net_if', 'n/a(v3 runner)'),
                gate=s.get('gate'), gate_open=s.get('gate_open_calls'), gate_adm=s.get('gate_admissions'), la_n=s.get('lookahead_enqueued'), la=la,
                la_t=[round(x['perf_ms'] - R['t0']) for x in (s.get('lookahead_dispatch') or [])], la_dem=s.get('lookahead_later_demanded'),
                la_bytes=s.get('lookahead_bytes'), enq=enq, n_enq=len(enq), n_enq10=sum(1 for t, _ in enq if t <= 10000),
                q_init=qi is not None, q_init_eq_sidecar=(qi == rank[D['scene']]) if qi is not None else None,
                done_init_eq_queue=(di == qi) if qi is not None else None)
T = {}
for (b, tid), q in Q.items():
    r = load(b, tid)
    if r: T[(b, tid)] = r
def replay(r):
    """patched loop: persistent index over the rank list, skip chunks already enqueued (resident/fetched/in flight/queued)."""
    order = rank[r['scene']]; idx = 0; picks = []; seen = set(); la = list(r['la']); li = 0
    for t, c in r['enq']:
        if li < len(la) and c == la[li]:
            while idx < len(order) and order[idx] in seen: idx += 1
            picks.append(order[idx] if idx < len(order) else None); idx += 1; li += 1
        seen.add(c)
    return picks
def manifest_counterfactual(r):
    """smallest not-yet-enqueued chunk index at each admission (what a manifest-next walk from the front would pick)."""
    seen = set(); picks = []; la = list(r['la']); li = 0
    for t, c in r['enq']:
        if li < len(la) and c == la[li]:
            k = 0
            while k in seen: k += 1
            picks.append(k); li += 1
        seen.add(c)
    return picks
rows = []
for k, r in T.items():
    if r['arm'] == 'progs-adapt':
        r['rank_replay'] = replay(r); r['rank_replay_ok'] = r['rank_replay'] == r['la']
        r['rank_pos'] = [rank[r['scene']].index(c) for c in r['la']]
        r['manifest_cf'] = manifest_counterfactual(r); r['la_eq_manifest_cf'] = r['manifest_cf'] == r['la']
        r['la_share'] = round(len(r['la']) / max(1, r['n_enq']), 3); r['la_share10'] = round(sum(1 for t in r['la_t'] if t <= 10000) / max(1, r['n_enq10']), 3)
    rows.append(r)
flds = ['batch', 'id', 'net', 'arm', 'scene', 'trace', 'rep', 'module_sha', 'fork', 'err', 'route_if', 'gate', 'gate_open', 'gate_adm', 'la_n', 'la', 'la_t', 'la_dem', 'la_bytes', 'n_enq', 'n_enq10',
        'q_init', 'q_init_eq_sidecar', 'done_init_eq_queue', 'rank_replay', 'rank_replay_ok', 'rank_pos', 'manifest_cf', 'la_eq_manifest_cf', 'la_share', 'la_share10']
with open(f'{OUT}/t1_trials.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=flds, extrasaction='ignore'); w.writeheader(); [w.writerow(r) for r in rows if r['arm'] in ('progs-adapt', 'strict', 'od', 'ac4')]
# request-sequence overlap: progs vs strict / od / ac4 of the same pair, and progs rep vs progs rep of the same condition
def j(a, b): return round(len(a & b) / max(1, len(a | b)), 3)
def first10(r): return set(c for t, c in r['enq'] if t <= 10000)
def seq10(r): return [c for t, c in r['enq'] if t <= 10000]
pairs = []
for k, r in T.items():
    if r['arm'] != 'progs-adapt': continue
    d = dict(batch=r['batch'], net=r['net'], scene=r['scene'], trace=r['trace'], rep=r['rep'], la=r['la'], rank_pos=r['rank_pos'], la_eq_manifest_cf=r['la_eq_manifest_cf'])
    for other in ('strict', 'od', 'ac4'):
        o = T.get((r['batch'], r['pair'] + '-' + other))
        if o:
            d[f'jacc10_{other}'] = j(first10(r), first10(o))
            a, b_ = seq10(r), seq10(o); d[f'first_div_{other}'] = next((i for i, (x, y) in enumerate(zip(a, b_)) if x != y), min(len(a), len(b_)))
            if other == 'strict': d['la_strict'] = o['la']; d['la_set_eq_strict'] = set(o['la']) == set(r['la']); d['la_t_strict'] = o['la_t']
    pairs.append(d)
# rep-vs-rep within progs
rr = collections.defaultdict(list)
for k, r in T.items():
    if r['arm'] == 'progs-adapt': rr[(r['batch'], r['net'], r['scene'], r['trace'])].append(r)
repj = [j(first10(v[i]), first10(v[k2])) for v in rr.values() for i in range(len(v)) for k2 in range(i + 1, len(v))]
with open(f'{OUT}/t1_pairs.csv', 'w', newline='') as f:
    keys = sorted({kk for p in pairs for kk in p}); w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); [w.writerow(p) for p in pairs]
C = collections.Counter; P = [r for r in rows if r['arm'] == 'progs-adapt']
S = {}
for grp in sorted({(r['batch'], r['net']) for r in P}):
    G = [r for r in P if (r['batch'], r['net']) == grp]; Gp = [p for p in pairs if (p['batch'], p['net']) == grp]
    S[f'{grp[0]}:{grp[1]}'] = dict(
        n=len(G), errors=sum(1 for r in G if r['err']), module=dict(C(r['module_sha'] for r in G)), fork=dict(C(r['fork'] for r in G)), route_if=dict(C(r['route_if'] for r in G)),
        gate=dict(C(r['gate'] for r in G)), queue_init=dict(C(str((r['q_init'], r['q_init_eq_sidecar'], r['done_init_eq_queue'])) for r in G)),
        la_n=dict(sorted(C(r['la_n'] for r in G).items())), gate_open=dict(sorted(C(r['gate_open'] for r in G).items())),
        la_later_demanded_eq_la_n=sum(1 for r in G if r['la_dem'] == r['la_n']), rank_replay_ok=sum(r['rank_replay_ok'] for r in G),
        la_eq_manifest_counterfactual=sum(r['la_eq_manifest_cf'] for r in G),
        la_eq_manifest_by_scene={s: f"{sum(r['la_eq_manifest_cf'] for r in G if r['scene']==s)}/{sum(1 for r in G if r['scene']==s)}" for s in SCENES},
        rank_pos_by_scene={s: dict(C(str(r['rank_pos']) for r in G if r['scene'] == s)) for s in SCENES},
        la_chunks_by_scene={s: dict(C(str(r['la']) for r in G if r['scene'] == s)) for s in SCENES},
        la_t_first_median=st.median(r['la_t'][0] for r in G if r['la_t']), la_t_last_median=st.median(r['la_t'][-1] for r in G if r['la_t']), la_t_max=max(max(r['la_t']) for r in G if r['la_t']),
        n_enq_range=[min(r['n_enq'] for r in G), max(r['n_enq'] for r in G)], n_enq10_range=[min(r['n_enq10'] for r in G), max(r['n_enq10'] for r in G)],
        la_share10_median=st.median(r['la_share10'] for r in G), la_share10_range=[min(r['la_share10'] for r in G), max(r['la_share10'] for r in G)],
        jacc10_strict_median=st.median(p['jacc10_strict'] for p in Gp if 'jacc10_strict' in p), jacc10_od_median=st.median(p['jacc10_od'] for p in Gp if 'jacc10_od' in p),
        la_set_eq_strict=sum(1 for p in Gp if p.get('la_set_eq_strict')), strict_la_n=dict(C(len(p.get('la_strict', [])) for p in Gp)))
S['progs_rep_vs_rep_jacc10_median'] = st.median(repj) if repj else None; S['progs_rep_vs_rep_jacc10_range'] = [min(repj), max(repj)] if repj else None
S['rank_head'] = {s: dict(head12=o[:12], identity_prefix=next(i for i, c in enumerate(o) if c != i)) for s, o in rank.items()}
S['other_arms_have_rankorder_init'] = sum(1 for (b, tid), q in Q.items() if q['arm'] != 'progs-adapt' and 'init' in q and '__rankOrder' in q['init'])
json.dump(S, open(f'{OUT}/t1_summary.json', 'w'), indent=1)
# ---- image-quality contrasts (project estimator, replicated read-only; plus absolute_delta point estimate) ----
RT = [r for r in csv.DictReader(open(f'{A}/metrics/REAL_NETWORK_TRIALS.csv'))]
PP = collections.defaultdict(dict)
for r in RT:
    if r['valid'] == 'True' and r['run'] in BATCH: PP[(r['run'], r['net'], r['pair'])][r['arm']] = r
def est(run, net, base, test, m='auc_psnr'):
    Cn = collections.defaultdict(list)
    for (rn, n, p), v in PP.items():
        if rn != run or n != net or base not in v or test not in v: continue
        try: d = float(v[test][m]) - float(v[base][m])
        except ValueError: continue
        if np.isnan(d): continue
        Cn[(v[test]['scene'], v[test]['trace'])].append(d)
    vs = [np.array(x) for x in Cn.values()]; cm = np.array([np.median(x) for x in vs]); rng = np.random.default_rng(20261125); bt = []
    for _ in range(4000):
        pick = rng.integers(len(vs), size=len(vs)); bt.append(np.median([np.median(rng.choice(vs[i], size=len(vs[i]))) for i in pick]))
    return dict(med=float(np.median(cm)), lo=float(np.percentile(bt, 2.5)), hi=float(np.percentile(bt, 97.5)), n_pairs=int(sum(map(len, vs))), n_cond=len(vs), pos=int((cm > 0).sum()),
                by_cond={f'{k[0]}/{k[1]}': round(float(np.median(v)), 3) for k, v in Cn.items()})
lines = []
for run, net in (('rne', 'LAN_ETH'), ('rn4', 'LAN_WIFI'), ('rne', 'COS_ETH'), ('rn5', 'COS_WIFI')):
    for base, test, lab in (('progs-adapt', 'ac4', 'DPC - PRoGS-style (Fig. 7 cell)'), ('od', 'progs-adapt', 'PRoGS-style - OD'), ('strict', 'progs-adapt', 'PRoGS-style - LA-Strict'), ('od', 'ac4', 'DPC - OD (Fig. 7 cell)')):
        e = est(run, net, base, test)
        lines.append(f"{run}:{net:9s} {lab:32s} median {e['med']:+.3f} dB CI[{e['lo']:+.3f},{e['hi']:+.3f}] pairs {e['n_pairs']} cond {e['n_cond']} cond>0 {e['pos']}/{e['n_cond']}")
        if lab.startswith('PRoGS-style - OD'): lines.append('    by condition: ' + json.dumps(e['by_cond']))
open(f'{OUT}/t1_contrasts.txt', 'w').write('\n'.join(lines) + '\n')
print(json.dumps(S, indent=1)); print('\n'.join(lines))
