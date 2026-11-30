"""ABSOLUTE_DELTA_ALL_BASELINES.csv: per campaign x network x scene x trace x baseline x metric, AC4.1 (arm ac4) vs baseline.
Absolute medians of each arm over the condition's VALID PAIRS ONLY, paired median delta, relative paired delta (not for PSNR/dB metrics),
campaign-level row (condition='ALL') with condition-cluster bootstrap CI. Shaped batches: results/PAIRS_<batch>_<base>_vs_ac4.csv; real: metrics/REAL_NETWORK_TRIALS.csv."""
import csv,glob,os,collections,numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'; rng=np.random.default_rng(20261126); out=[]
M=['auc_psnr','psnr_2000','psnr_5000','psnr_10000','ssim_5000','lpips_5000','fv_ms','q5','q10','dt_p95','dt_p99']
DB={'auc_psnr','psnr_2000','psnr_5000','psnr_10000'}
import json as _j
MOD=_j.load(open('/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/metrics/ac4_module_by_batch.json'))
LAB={'d61af34e':'AC4.1 d61af34e','c11d0ec7':'AC4 c11d0ec7 (pre-fix)','958b64b9':'dev build 958b64b9 (pre-freeze)'}
def meth(c): c=c.split(' ')[0]; return 'ac4 = '+' / '.join(LAB.get(x,x) for x in MOD.get(c,['?']))
SRV={'COS_WIFI':('COS','wlP1p1s0'),'COS_ETH':('COS','enP2p1s0'),'LAN_WIFI':('LAN LAN-HOST','wlP1p1s0'),'LAN_ETH':('LAN LAN-HOST','enP2p1s0')}
def srv(net): return SRV.get(net,('local shaper (loopback)','lo'))
def emit(campaign,net,cond,base,m,b,t,d,ev,ninv=''):
    if not d: return
    md=float(np.median(d)); bb=float(np.median(b)); tt=float(np.median(t))
    q1,q3=np.percentile(d,[25,75]); out.append(dict(campaign=campaign,network=net,server=srv(net)[0],interface=srv(net)[1],scene=cond[0],trace=cond[1],baseline=base,method=meth(campaign),metric=m,baseline_abs=round(bb,4),ac41_abs=round(tt,4),paired_delta=round(md,4),delta_iqr=f'{q1:.4f}..{q3:.4f}',relative_paired_delta=('' if m in DB or bb==0 else round(float(np.median([x/y for x,y in zip(d,b) if y])) ,4)),ci_lo='',ci_hi='',valid_pairs=len(d),favorable_conditions='',unfavorable_conditions='',invalid_or_censored=ninv,evidence=ev))
def campaign_row(campaign,net,base,m,C,ev):
    cm=[np.median(v) for v in C.values()]; vs=list(C.values()); bt=[np.median([np.median(rng.choice(vs[i],len(vs[i]))) for i in rng.integers(len(vs),size=len(vs))]) for _ in range(2000)]
    sign=-1 if m in('fv_ms','dt_p95','dt_p99','lpips_5000') else 1
    q1,q3=np.percentile(cm,[25,75]); out.append(dict(campaign=campaign,network=net,server=srv(net)[0],interface=srv(net)[1],scene='ALL',trace='ALL',baseline=base,method=meth(campaign),metric=m,baseline_abs='',ac41_abs='',paired_delta=round(float(np.median(cm)),4),delta_iqr=f'{q1:.4f}..{q3:.4f} (across condition medians)',relative_paired_delta='',ci_lo=round(float(np.percentile(bt,2.5)),4),ci_hi=round(float(np.percentile(bt,97.5)),4),valid_pairs=sum(map(len,vs)),favorable_conditions=f"{sum(sign*x>0 for x in cm)}/{len(cm)}",unfavorable_conditions=f"{sum(sign*x<0 for x in cm)}/{len(cm)}",invalid_or_censored='',evidence=ev))
for p in sorted(glob.glob(E+'results/PAIRS_*_vs_ac4.csv')):
    n=os.path.basename(p)[6:-4]; batch,base=n.split('_')[0],n[len(n.split('_')[0])+1:-len('_vs_ac4')]
    R=list(csv.DictReader(open(p)))
    if not R: continue
    for m in M:
        C=collections.defaultdict(list); B=collections.defaultdict(list); T=collections.defaultdict(list)
        for r in R:
            try: d=float(r['d_'+m]); b=float(r['b_'+m]); t=float(r['t_'+m])
            except (KeyError,ValueError): continue
            if np.isnan(d): continue
            k=(r['net'],r['scene'],r['trace']); C[k].append(d); B[k].append(b); T[k].append(t)
        for k in C: emit(batch,k[0],k[1:],base,m,B[k],T[k],C[k],os.path.relpath(p,E))
        nets=sorted({k[0] for k in C})
        for net in nets:
            Cn={k:v for k,v in C.items() if k[0]==net}
            if Cn: campaign_row(batch,net,base,m,Cn,os.path.relpath(p,E))
# real network
RT=[r for r in csv.DictReader(open(E+'metrics/REAL_NETWORK_TRIALS.csv'))]
RM={'auc_psnr':'auc_psnr','psnr_2000':'psnr_2000','psnr_5000':'psnr_5000','psnr_10000':'psnr_10000','ssim_5000':'ssim_5000','lpips_5000':'lpips_5000','fv_ms':'FV_measure_ms','q10':'Q10','dt_p95':'dt_p95','dt_p99':'dt_p99'}
inv=collections.Counter((r['run'],r['arm']) for r in RT if r['valid']!='True')
P=collections.defaultdict(dict); [P[(r['run'],r['net'],r['pair'])].__setitem__(r['arm'],r) for r in RT if r['valid']=='True' and r['arm']!='sgss-adapt']
for run in sorted({k[0] for k in P}):
    arms=sorted({a for k,v in P.items() if k[0]==run for a in v})
    if 'ac4' not in arms: continue
    for base in [a for a in arms if a!='ac4']:
        for m,col in RM.items():
            C=collections.defaultdict(list); B=collections.defaultdict(list); T=collections.defaultdict(list)
            for (rn,net,p),v in P.items():
                if rn!=run or 'ac4' not in v or base not in v: continue
                try: b=float(v[base][col]); t=float(v['ac4'][col])
                except (ValueError,TypeError): continue
                k=(net,v['ac4']['scene'],v['ac4']['trace']); C[k].append(t-b); B[k].append(b); T[k].append(t)
            for k in C: emit(run+(' [CONTAMINATED]' if run=='rn3' else ''),k[0],k[1:],base,m,B[k],T[k],C[k],'metrics/REAL_NETWORK_TRIALS.csv',f"base {inv[(run,base)]} / ac4 {inv[(run,'ac4')]} load failures")
            for net in sorted({k[0] for k in C}):
                Cn={k:v for k,v in C.items() if k[0]==net}
                if Cn: campaign_row(run+(' [CONTAMINATED]' if run=='rn3' else ''),net,base,m,Cn,'metrics/REAL_NETWORK_TRIALS.csv')
BASE=['od','strict','partial','progs-adapt','sgss-dep','sgss-res','rac4-od','rac4-od-noenh','rac4-strict','rac4-partial','rac4-progs-adapt','rac4-sgss-dep','rac4-sgss-res','ac4-orig','od-ns','od16k-ns','v3']
seen={(o['campaign'],o['network'],o['baseline']) for o in out}; camps=sorted({(o['campaign'],o['network']) for o in out})
for c,n in camps:
    for b in BASE:
        if (c,n,b) not in seen: out.append(dict(campaign=c,network=n,server=srv(n)[0],interface=srv(n)[1],scene='ALL',trace='ALL',baseline=b,method=meth(c),metric='*',baseline_abs='NOT_TESTED',ac41_abs='',paired_delta='',delta_iqr='',relative_paired_delta='',ci_lo='',ci_hi='',valid_pairs=0,favorable_conditions='',unfavorable_conditions='',invalid_or_censored='',evidence='no paired trials of this baseline with ac4 in this campaign'))
ks=list(out[0]); 
with open(E+'ABSOLUTE_DELTA_ALL_BASELINES.csv','w',newline='') as f: w=csv.DictWriter(f,ks); w.writeheader(); w.writerows(out)
print(len(out),len({(o['campaign'],o['baseline']) for o in out}))
