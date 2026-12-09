"""Phase 1 terminal-state census: per batch, trials collected (DONE.json), run without exec error, scored rows, statistically valid, censored (Q10/T1M), invalid reasons. Canary/reference batches listed separately."""
import json,glob,os,csv,collections
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
M={r['run']+'|'+r['id']:r for r in csv.DictReader(open(E+'MASTER_TRIALS.csv'))}
CAN={'uc','uc2','uc3','qc4','cn','cn2','cn3','cn4','cn5','cn6','cn7','cn8','cn9','canary','canary3','canary4','cnb','qc1','refs','rac4eq','eq2','gt_smoke','gt_dbg','gt_canary','gt_canary_fb','optc','optc2'}
rows=[]
for b in sorted(d for d in os.listdir(E+'runs') if os.path.isdir(E+'runs/'+d) and not d.startswith('_')):
    D=[json.load(open(f)) for f in glob.glob(E+f'runs/{b}/*/DONE.json')]
    if not D: continue
    tr=[d for d in D if d.get('mode','trial')=='trial']; ok=[d for d in tr if not d.get('error')]
    sc=[M.get(b+'|'+d['id']) for d in tr]; sc=[s for s in sc if s]
    val=[s for s in sc if str(s.get('valid'))=='True']
    q10c=sum(str(s.get('Q10_status','')).startswith('CENSORED') for s in sc); t1c=sum('CENSORED' in str(s.get('T1M_status','')) for s in sc)
    inv=collections.Counter(str(s.get('reasons',''))[:60] for s in sc if str(s.get('valid'))!='True')
    rows.append(dict(batch=b,kind='canary/reference/correctness' if b in CAN else 'experiment',done_json=len(D),trials=len(tr),run_ok=len(ok),scored=len(sc),valid=len(val),q10_censored=q10c,t1m_right_censored=t1c,invalid_reasons=json.dumps(dict(inv))))
with open(E+'EXPERIMENT_TERMINAL_STATE.csv','w',newline='') as f: w=csv.DictWriter(f,list(rows[0])); w.writeheader(); w.writerows(rows)
ex=[r for r in rows if r['kind']=='experiment']
S=lambda k,L: sum(int(r[k]) for r in L)
print('experiment batches',len(ex),'trials',S('trials',ex),'run_ok',S('run_ok',ex),'scored',S('scored',ex),'valid',S('valid',ex),'Q10 censored',S('q10_censored',ex),'T1M right-censored',S('t1m_right_censored',ex))
can=[r for r in rows if r['kind']!='experiment']; print('canary/ref/correctness batches',len(can),'trials',S('trials',can),'done_json',S('done_json',can))
for r in rows:
    if r['batch'] in('rne','rll','rn5','rlc','bw','u1','u1b','u2b','iv','u3','rn4','rn3','main','nets'): print(r['batch'],r['trials'],r['run_ok'],r['scored'],r['valid'],r['q10_censored'],r['t1m_right_censored'],r['invalid_reasons'][:80])
