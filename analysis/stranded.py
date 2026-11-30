"""Thor OD smoke trials: link bytes vs displayable (completed-request) bytes at D. CDP csv has no partial bytes,
so in-flight bytes are bounded by link capacity since first body byte; busy-link assumption flagged as an inference."""
import csv,json,glob,os,statistics as st,collections
B="/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/work/DLS_NEXT/P5R/EXPERIMENTS/"
R=collections.defaultdict(list); BW=2.5e6
for tid in sorted(os.listdir(B)):
    if not tid.startswith("auto-smoke") or "-od-r" not in tid: continue
    a=[x for x in json.load(open(B+tid+"/attempts.json")) if x["valid"]]
    if not a: continue
    d=B+tid+f"/attempt-{a[0]['attempt']}"; p=json.load(open(d+"/frames/split_payload_public.json"))
    t0=p["runtime_globals"]["meas_t0_abs"]; off=st.median(b["offset_ms"] for b in json.load(open(d+"/run/clock_beacons.json")))
    q=[]
    for r in csv.DictReader(open(d+"/run/cdp_network_audit.csv",encoding="utf-8")):
        if ".rad" not in r["url"] or not r["range_header"]: continue
        f=lambda k: float(r[k])-off-t0 if r[k] not in ("",None) else None
        a_,b_=r["range_header"].split("=")[1].split("-"); q.append(dict(s=f("requestWillBeSent"),h=f("responseReceived"),e=f("loadingFinished"),n=int(b_)-int(a_)+1,o=int(a_)))
    for D in (1000,2000,3000,4000,5000):
        done=sum(x["n"] for x in q if x["e"] is not None and x["e"]<=D)
        infl=[x for x in q if x["s"]<=D and (x["e"] is None or x["e"]>D)]
        body=[x for x in infl if x["h"] is not None and x["h"]<=D]
        # busy time: union of [h,e] of bodies
        iv=sorted((x["h"],min(x["e"] if x["e"] is not None else 1e9,D)) for x in q if x["h"] is not None and x["h"]<=D)
        busy=0;cur=None
        for s,e in iv:
            if cur is None or s>cur: busy+=max(0,e-s);cur=max(e,s)
            elif e>cur: busy+=e-cur;cur=e
        start=min(x["s"] for x in q)
        link=BW*busy/1000
        R[(tid.split("-od-r")[0].split("-",2)[2],D)].append((done/1e6,len(infl),len(body),link/1e6,max(0,link-done)/1e6,busy/(D-start)))
print("cond D done_MB inflight bodies linkMB(busy) stranded_MB(infer) stranded_frac busyfrac")
for k,v in sorted(R.items()):
    m=[st.mean(x[i] for x in v) for i in range(6)]
    print(k[0],k[1],*(round(x,2) for x in m[:5]),round(m[4]/m[3],2) if m[3] else None,round(m[5],2),'n',len(v))
