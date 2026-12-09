import json,hashlib,datetime,random,itertools,sys
h=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest(); rng=random.Random(20261130); S=("cozy","hobbiton","coit","poland"); T=("orbit","random_walk","stop_go","burst_turn")
B={s:json.load(open(f'assets/sidecar/bounds_{s}.json')) for s in S}; RK={s:json.load(open(f'assets/sidecar/rank_{s}.json')) for s in S}
def init(x,s): return (f"window.__chunkBounds={json.dumps(B[s],separators=(',',':'))};" if 'sgss' in x else '')+(f"window.__rankOrder={json.dumps(RK[s])};" if 'progs' in x else '')
def task(pre,rep,s,t,x,net="H20",**k):
    d={"id":f"{pre}-{s}-{t}-r{rep}-{x}","arm":x,"scene":s,"trace":t,"net":net,"rep":rep,"pair":f"{pre}-{s}-{t}-r{rep}","obs":1,**k}; i=init(x,s)
    if i: d["init"]=i
    return d
def w(p,q): open(p,'w').write("\n".join(json.dumps(d) for d in q)+"\n"); return len(q)
def block(pre,conds,arms,reps,net="H20"):
    q=[]
    for rep in range(1,reps+1):
        cs=list(conds); rng.shuffle(cs)
        for s,t in cs: ar=arms[:]; rng.shuffle(ar); q+=[task(pre,rep,s,t,x,net) for x in ar]
    return q
U2=block('u2',itertools.product(S,T),["od","sgss-adapt","rac4-od","rac4-sgss-adapt","ac4"],2)
U3=block('u3n',itertools.product(S,("orbit","stop_go")),["ac4","ac4-orig","od"],2,"N0")+block('u3w',itertools.product(S,("orbit","stop_go")),["ac4","ac4-orig","od"],2,"WANS")
IVT=("iv_figure8","iv_dolly","iv_spline"); IV=[]
for net in("IVM","IVV"): IV+=block(f'iv{net}',itertools.product(S,IVT),["od","strict","rac4-od","ac4"],2,net)
refs=[{"id":f"{'ref-c' if s in('coit','poland') else 'ref-a'}-{s}-{t}","arm":"od","scene":s,"trace":t,"net":"N0","mode":"ref",**({"max_pages":512} if s in('coit','poland') else {})} for s,t in itertools.product(S,IVT)]
def rn(tag,net,arms,reps=3):
    q=[]
    for rep in range(1,reps+1):
        cs=list(itertools.product(S,("stop_go","random_walk"))); rng.shuffle(cs)
        for s,t in cs:
            ar=arms[:]; rng.shuffle(ar)
            for x in ar: d=task(f'{tag}-{net}',rep,s,t,x,net); d.pop('obs'); q.append(d)
    return q
RNL=rn('rn3','LAN_WIFI',["od","rac4-od","strict","rac4-strict","progs-adapt","sgss-adapt","ac4"]); RNC=rn('rn3','COS_WIFI',["od","strict","progs-adapt","sgss-adapt"])
UC2=[task('uc2',1,s,t,x) for s,t in(("cozy","orbit"),("coit","stop_go")) for x in("od","sgss-adapt","rac4-sgss-adapt","rac4-od-noenh","rac4-od","ac4")]
CN=[]
for l in open('queue_cn8.jsonl'):
    x=json.loads(l); x['id']=x['id'].replace('cn8-','cn9-'); x['pair']='cn9'; CN.append(x)
# new-trace functional smoke goes to uc2 (canary_check.py has no analytic pose for new traces)
UC2+=[{"id":f"uc2-cozy-{t}-r1-{x}","arm":x,"scene":"cozy","trace":t,"net":"H20","rep":1,"pair":f"uc2-{t}","obs":1} for t in IVT for x in("od","ac4")]
print({k:w(f'queue_{k}.jsonl',v) for k,v in dict(u2=U2,u3=U3,iv=IV,ivref=refs,rn3lan=RNL,rn3cos=RNC,uc2=UC2,cn9=CN).items()})
P={"written":datetime.datetime.now().astimezone().isoformat(),
"U2":"SGSS-style adapted arm (reorders waiting demanded chunks by log10(rho*V/(z+eps)), no prefetch, no abort) vs od, and on RAC4 vs rac4-od, with ac4; H20 16 conditions x 2 reps; primary AUC-PSNR",
"U3":"AC4.1 vs AC4 (and od) at N0 and WANS, where enhancement fetches can occur (slot-accounting path); orbit/stop_go, 4 scenes x 2 reps; equivalence margin +-0.5 dB on AUC-PSNR condition-median CI (frozen now); also report wire peak <=3 and enhancement counts",
"IV":"INDEPENDENT VALIDATION: 3 new traces (traces_v3, never used before) and 2 new networks (IVM, IVV) frozen here before any trial; arms od/strict/rac4-od/ac4, 4 scenes x 3 traces x 2 nets x 2 reps = 192; primary AUC-PSNR (paired, per-condition median, condition bootstrap). Mechanism and parameters are frozen at AC4.1 sha d61af34e; no tuning on IV results. Scenes are the same four (NOT new-scene generalisation; hobbiton/poland assets were touched offline on orbit by sim_vs.py/frustum.py)",
"RN3":"real Wi-Fi, no shaping: LAN (only if verify_rac4_origin LAN is DEPLOYABLE) 7 arms x 8 conditions x 3 reps; COS native arms only (RAC4 not deployed there): 4 arms. Interleaved in random order per condition; COS and LAN reported separately; no pooling with RN2",
"canary":"uc2 arms, cn9 full canary on page_v4; batches start only if cn9 has zero hard failures and uc2 passes",
"sha":{f:h(f) for f in('harness/run_v4.mjs','harness/page_v4.mjs','harness/traces_v3.mjs','harness/arms_v4.json','harness/nets_v4.json','harness/origins_v2.json','harness/run_real_v2.mjs','fork/spark.sgss-native.module.js','fork/spark.sgss-rac4.module.js','fork/spark.dls-v5-ac41.module.js','fork/spark.dls-v5-ac4.module.frozen-main.js')}}
json.dump(P,open('prereg/PREREG_V4.json','w'),indent=1); open('prereg/PREREG_V4.sha256','w').write(h('prereg/PREREG_V4.json'))
