#!/usr/bin/env python3
"""R-12 audit (read-only): PRoGS-style arms vs LA-Partial in campaign u1.
Reads runs/u1/*/R.json, DONE.json, queue_u1.jsonl, assets/sidecar/rank_*.json. Writes CSV + JSON summary to the r14 audit dir."""
import json, csv, collections, statistics as st, os, sys
A='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; OUT=sys.argv[1]
q={}
for l in open(f'{A}/queue_u1.jsonl'):
    t=json.loads(l); q[t['id']]=t
rank={s:json.load(open(f'{A}/assets/sidecar/rank_{s}.json')) for s in ('coit','cozy','hobbiton','poland')}
ARMS={'progs-adapt':'partial','rac4-progs-adapt':'rac4-partial'}
def load(tid):
    d=f'{A}/runs/u1/{tid}/'
    D=json.load(open(d+'DONE.json')); R=json.load(open(d+'R.json'))
    s=R.get('sdl') or {}; ev=R['O']['ev']
    enq=[(e[1],e[2]) for e in ev if e[0]=='fetch_enqueue']
    return dict(id=tid,arm=D['arm'],scene=D['scene'],trace=D['trace'],rep=D['rep'],pair=D['pair'],module_sha=D['module_sha'][:8],fork=R.get('fork'),err=D.get('error'),
        gate=s.get('gate'),gate_open=s.get('gate_open_calls'),gate_adm=s.get('gate_admissions'),la_n=s.get('lookahead_enqueued'),la=s.get('lookahead_chunks') or [],
        la_t=[round(x['perf_ms']-R['t0']) for x in (s.get('lookahead_dispatch') or [])],la_dem=s.get('lookahead_later_demanded'),
        enq=enq,n_enq=len(enq),n_enq10=sum(1 for t,_ in enq if t<=10000),has_init=('init' in q[tid]),
        init_ok=(json.loads(q[tid]['init'].split('window.__rankOrder=')[1].rstrip(';'))==rank[D['scene']]) if 'init' in q[tid] else None)
rows=[];pairs=[]
ids=sorted(os.listdir(f'{A}/runs/u1'))
T={}
for tid in ids:
    arm=q[tid]['arm'] if tid in q else None
    if arm in ARMS or arm in ARMS.values(): T[tid]=load(tid)
def expected_rank_picks(r):
    """Replay the patched loop: walk the rank list once (persistent index), skip chunks enqueued earlier (resident/fetched/in flight/queued)."""
    order=rank[r['scene']]; idx=0; picks=[]; seen=set()
    # enqueue log in time order; a lookahead pick is logged as fetch_enqueue too
    la=list(r['la']); li=0
    for t,c in r['enq']:
        if li<len(la) and c==la[li]:
            # what would the walk return now?
            while idx<len(order) and order[idx] in seen: idx+=1
            picks.append(order[idx] if idx<len(order) else None); idx+=1; li+=1
        seen.add(c)
    return picks
for tid,r in T.items():
    if r['arm'] in ARMS:
        r['rank_replay']=expected_rank_picks(r); r['rank_replay_ok']=(r['rank_replay']==r['la'])
        o=rank[r['scene']]; r['rank_pos']=[o.index(c) for c in r['la']]
    rows.append(r)
for tid,r in T.items():
    if r['arm'] not in ARMS: continue
    pid=r['pair']+'-'+ARMS[r['arm']]; p=T[pid]
    a=[c for _,c in r['enq']]; b=[c for _,c in p['enq']]
    a10=[c for t,c in r['enq'] if t<=10000]; b10=[c for t,c in p['enq'] if t<=10000]
    fd=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y), min(len(a),len(b)))
    pairs.append(dict(pair=r['pair'],asset='native' if r['arm']=='progs-adapt' else 'rac4',scene=r['scene'],trace=r['trace'],rep=r['rep'],
        la_progs=r['la'],la_partial=p['la'],la_set_equal=set(r['la'])==set(p['la']),la_order_equal=r['la']==p['la'],la_n_diff=len(set(r['la'])^set(p['la']))//2 if len(r['la'])==len(p['la']) else None,
        la_t_progs=r['la_t'],la_t_partial=p['la_t'],n_enq_progs=r['n_enq'],n_enq_partial=p['n_enq'],n10_progs=len(a10),n10_partial=len(b10),
        jacc10=round(len(set(a10)&set(b10))/max(1,len(set(a10)|set(b10))),3),jacc20=round(len(set(a)&set(b))/max(1,len(set(a)|set(b))),3),first_seq_div=fd,
        la_share_progs=round(len(r['la'])/max(1,r['n_enq']),3)))
flds=['id','arm','scene','trace','rep','module_sha','fork','err','gate','gate_open','gate_adm','la_n','la','la_t','la_dem','n_enq','n_enq10','has_init','init_ok','rank_replay','rank_replay_ok','rank_pos']
with open(f'{OUT}/R12_trials.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=flds,extrasaction='ignore'); w.writeheader(); [w.writerow(r) for r in rows]
with open(f'{OUT}/R12_pairs.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(pairs[0].keys())); w.writeheader(); [w.writerow(r) for r in pairs]
C=collections.Counter
S={}
S['trials_by_arm']=dict(C(r['arm'] for r in rows)); S['errors']=sum(1 for r in rows if r['err']); S['fork_by_arm']={a:dict(C(r['fork'] for r in rows if r['arm']==a)) for a in S['trials_by_arm']}
S['module_by_arm']={a:dict(C(r['module_sha'] for r in rows if r['arm']==a)) for a in S['trials_by_arm']}
S['init_by_arm']={a:dict(C((r['has_init'],r['init_ok']) .__str__() for r in rows if r['arm']==a)) for a in S['trials_by_arm']}
S['gate_by_arm']={a:dict(C(r['gate'] for r in rows if r['arm']==a)) for a in S['trials_by_arm']}
for k in ('la_n','gate_open','gate_adm','la_dem'):
    S[k+'_by_arm']={a:dict(sorted(C(r[k] for r in rows if r['arm']==a).items())) for a in S['trials_by_arm']}
S['n_enq_median_by_arm']={a:st.median(r['n_enq'] for r in rows if r['arm']==a) for a in S['trials_by_arm']}
S['n_enq_range_by_arm']={a:[min(r['n_enq'] for r in rows if r['arm']==a),max(r['n_enq'] for r in rows if r['arm']==a)] for a in S['trials_by_arm']}
S['la_chunks_by_arm_scene']={a:{s:dict(C(str(r['la']) for r in rows if r['arm']==a and r['scene']==s)) for s in rank} for a in S['trials_by_arm']}
S['la_time_max_ms']=max(max(r['la_t']) for r in rows if r['la_t'])
S['la_time_by_position_median']={a:[st.median(r['la_t'][i] for r in rows if r['arm']==a and len(r['la_t'])>i) for i in range(3)] for a in S['trials_by_arm']}
S['rank_replay_ok']=dict(C(r['rank_replay_ok'] for r in rows if r['arm'] in ARMS)); S['rank_pos']=dict(C(str(r['rank_pos']) for r in rows if r['arm'] in ARMS))
S['pairs_n']=len(pairs)
for asset in ('native','rac4'):
    P=[p for p in pairs if p['asset']==asset]
    S[f'pairs_{asset}']=dict(n=len(P),la_set_equal=sum(p['la_set_equal'] for p in P),la_order_equal=sum(p['la_order_equal'] for p in P),
       by_scene={s:dict(n=sum(1 for p in P if p['scene']==s),set_equal=sum(p['la_set_equal'] for p in P if p['scene']==s),order_equal=sum(p['la_order_equal'] for p in P if p['scene']==s)) for s in rank},
       jacc10_median=st.median(p['jacc10'] for p in P),jacc10_min=min(p['jacc10'] for p in P),jacc20_median=st.median(p['jacc20'] for p in P),
       first_seq_div_median=st.median(p['first_seq_div'] for p in P),first_seq_div_by_scene={s:sorted(C(p['first_seq_div'] for p in P if p['scene']==s).items()) for s in rank},
       la_share_median=st.median(p['la_share_progs'] for p in P),la_share_max=max(p['la_share_progs'] for p in P))
# how far is the contribution order from manifest order?
def spear(o,n):
    import math
    x=list(range(n)); y=[o.index(i) for i in range(n)] if n==len(o) else None
    pos={c:i for i,c in enumerate(o)}; y=[pos[i] for i in range(n)]
    mx=sum(x)/n; my=sum(y)/n; return sum((a-mx)*(b-my) for a,b in zip(x,y))/math.sqrt(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y))
S['rank_vs_manifest']={s:dict(n=len(o),head12=o[:12],identity_prefix=next(i for i,c in enumerate(o) if c!=i),spearman_all=round(spear(o,len(o)),4),
      top16_within_first=max(o[:16])+1,top64_within_first=max(o[:64])+1,frac_top64_in_manifest_first64=round(len(set(o[:64])&set(range(64)))/64,3)) for s,o in rank.items()}
json.dump(S,open(f'{OUT}/R12_summary.json','w'),indent=1)
print(json.dumps(S,indent=1))
