#!/usr/bin/env python3
"""S-12 audit (read-only): runner provenance of the SGSS-style campaign u2b. Prints digests, statement-level diffs, preregistration and
amendment records, trial-record digests, timing, and for every campaign with a recorded launch command whether the executing runner
has a preregistered digest."""
import hashlib, json, glob, re, os, difflib, collections, datetime
A='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'; H=A+'harness/'
sha=lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest()
mt=lambda p: datetime.datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec='seconds')
print('## 1. digests and modification times')
for f in ('run_v3.mjs','run_v4.mjs','run_v5.mjs','page_v3.mjs','page_v4.mjs','page_v3.html','page_v4.html','traces_v2.mjs','traces_v3.mjs','arms_ext.json','arms_v4.json','arms_v5.json','nets_ext.json','nets_v4.json','server_dyn.mjs'):
    print(f'{f:16s} {sha(H+f)}  mtime {mt(H+f)}  {os.path.getsize(H+f)} bytes')
def stm(p): return open(p,encoding='utf-8').read().replace('; ',';\n').split('\n')
def d(a,b):
    out=[l for l in difflib.unified_diff(stm(H+a),stm(H+b),a,b,n=0,lineterm='') if not l.startswith('@@')]
    print(f'\n## diff {a} -> {b}: {sum(1 for l in out if l.startswith("-") and not l.startswith("---"))} statements removed, {sum(1 for l in out if l.startswith("+") and not l.startswith("+++"))} added')
    for l in out: print('   '+l[:330])
d('run_v4.mjs','run_v5.mjs'); d('run_v3.mjs','run_v5.mjs'); d('page_v3.mjs','page_v4.mjs'); d('page_v3.html','page_v4.html')
print('\n## traces_v3.mjs head (delegation to traces_v2)'); print('   '+open(H+'traces_v3.mjs').read()[:260].replace('\n','\n   '))
t3=open(H+'traces_v3.mjs').read(); print('   modes defined in traces_v3:',re.findall(r'mode === "(\w+)"',t3),'| falls through to pose2(mode, t):','return pose2(mode, t)' in t3)
ne=json.load(open(H+'nets_ext.json')); n4=json.load(open(H+'nets_v4.json')); ae=json.load(open(H+'arms_ext.json')); a4=json.load(open(H+'arms_v4.json')); a5=json.load(open(H+'arms_v5.json'))
print('\n## tables'); print('   nets common identical:',all(ne[k]==n4[k] for k in ne),'| added in nets_v4:',sorted(set(n4)-set(ne)),'| H20:',n4['H20'])
print('   arms_v5 minus arms_v4:',sorted(set(a5)-set(a4)),'| common entries identical:',all(a4[k]==a5[k] for k in a4),'| arms_v4 minus arms_ext:',sorted(set(a4)-set(ae)),'| ext entries identical in v5:',all(ae[k]==a5[k] for k in ae))
print('\n## preregistration and amendments')
P=json.load(open(A+'prereg/PREREG_V4.json')); print('   PREREG_V4 written',P['written']); [print('     ',k,v) for k,v in P['sha'].items() if k.startswith('harness/')]
print('   PREREG_V4 mentions run_v5:', 'run_v5' in json.dumps(P))
for f in ('AMENDMENT_V4_1.md','AMENDMENT_V4_2.md','AMENDMENT_V4_3.md'):
    t=open(A+'prereg/'+f).read(); print(f'   {f}: {t.splitlines()[0][:110]} | mentions run_v5: {"run_v5" in t} | sha line: {[l[:160] for l in t.splitlines() if l.startswith("sha")]}')
print('   any prereg/amendment file containing the run_v5 digest or name:',[os.path.basename(f) for f in glob.glob(A+'prereg/*') if ('run_v5' in open(f,errors='ignore').read() or sha(H+'run_v5.mjs') in open(f,errors='ignore').read())])
print('\n## u2b trial records')
st=[];hs=collections.Counter();arms=collections.Counter();mods=collections.Counter();pid=set();err=0
for f in glob.glob(A+'runs/u2b/*/DONE.json'):
    D=json.load(open(f)); st.append(D['started']); arms[D['arm']]+=1; mods[(D['arm'],D['module_sha'][:8])]+=1; pid.add(D['pid']); err+=D['error'] is not None
    for k,v in D['harness_sha'].items(): hs[(k,v[:8])]+=1
st.sort(); print('   trials',len(st),'errors',err,'first start',st[0],'last start',st[-1],'runner pids',len(pid)); print('   arms',dict(arms)); print('   modules',dict(mods)); print('   harness_sha',dict(hs))
q=[json.loads(l) for l in open(A+'queue_u2b.jsonl')]; print('   queue_u2b: tasks',len(q),'arms',len(set(t['arm'] for t in q)),'conditions',len(set((t['scene'],t['trace'],t['net']) for t in q)),'reps',sorted(set(t['rep'] for t in q)),'nets',sorted(set(t['net'] for t in q)),'mtime',mt(A+'queue_u2b.jsonl'))
print('   launch command:',[l.strip()[:120] for f in glob.glob(A+'run_*.sh') for l in open(f) if 'queue_u2b' in l])
M=json.load(open(A+'DLS_REPRODUCIBILITY_MANIFEST.json')); s=json.dumps(M); m=re.search(r'"harness/run_v5.mjs": "([0-9a-f]{64})"',s); print('   manifest written',M['written'],'run_v5 digest in manifest equals current file:',bool(m) and m.group(1)==sha(H+'run_v5.mjs'))
print('\n## executing runner vs preregistered digest, campaigns with a recorded launch command')
runs=collections.defaultdict(set)
for f in sorted(glob.glob(A+'run_*.sh')):
    for m in re.finditer(r'harness/(run[\w]*\.mjs)\s+(queue_[\w]+\.jsonl)\s+(\w+)',open(f).read()): runs[m.group(3)].add(m.group(1))
PR={os.path.basename(f)[7:-5]:json.dumps(json.load(open(f))) for f in glob.glob(A+'prereg/PREREG_*.json')}
for b in sorted(runs):
    if not os.path.isdir(A+'runs/'+b): continue
    for r in sorted(runs[b]):
        cur=sha(H+r); pr=[k for k,s in PR.items() if cur in s]; rec=collections.Counter()
        for dn in glob.glob(A+f'runs/{b}/*/DONE.json'):
            for k,v in (json.load(open(dn)).get('harness_sha') or {}).items():
                if k.startswith('run'): rec[k+':'+v[:8]]+=1
        print(f'   {b:10s} executed {r:16s} {cur[:8]} | preregistered in: {pr or "NONE"} | runner label in trial records: {dict(rec)}')
