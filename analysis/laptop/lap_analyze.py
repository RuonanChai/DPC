"""Stage 3: unified per-trial metrics, paired analysis, Thor-matched comparison, checkpoint audit (after scoring with score_portable).
Pairing: trials of one pair id; per condition (scene, trace, net) the median over repetitions; across conditions the median.
Fewer than 6 conditions -> no CI; per-condition values, range and median are reported. Laptop and Thor are never pooled or paired."""
import os, sys, json, csv, glob, collections, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from lap_common import *
import lap_cdp
sys.path.insert(0, E + 'audits/G_model'); import extract as X
W_ = os.environ.get('LAP_WORK', WORK); O_ = os.environ.get('LAP_OUT', OUT); os.makedirs(O_, exist_ok=True)
CPS = [500, 1000, 1500, 2000, 3000, 4000, 5000, 6500, 8000, 10000]
def win(r, s):
    t = np.array([c for c in CPS if c >= s]) / 1000; q = np.array([float(r[f'psnr_{c}']) for c in CPS if c >= s]); return float(np.trapezoid(q, t) / (t[-1] - t[0]))
def fnum(x):
    try: v = float(x); return v if np.isfinite(v) else np.nan
    except (TypeError, ValueError): return np.nan
def load_batch(root, batch, cos=False):
    f = f'{root}results/{batch}_TRIALS.csv'
    if not os.path.exists(f): return []
    rows = list(csv.DictReader(open(f))); out = []
    for r in rows:
        d = f'{root}runs/{batch}/{r["id"]}'; r['batch'] = batch; r['device'] = 'laptop'
        if r['valid'] != 'True': out.append(r); continue
        r['win3_psnr'] = win(r, 3000); r['win05_psnr'] = fnum(r['auc_psnr'])
        D = json.load(open(d + '/DONE.json')); R = json.load(open(d + '/R.json')); O = R.get('O') or {}
        r['heap_end_mb'] = (D.get('cpu') or {}).get('heap', np.nan) / 1e6 if (D.get('cpu') or {}).get('heap') else np.nan
        r['cpu_time'] = 'NA'; r['gpu_time'] = 'NA'; r['system_load'] = 'NA' if D.get('platform') == 'win32' else D.get('load_before')
        LT = [x for x in (O.get('long') or []) if isinstance(x, (list, tuple)) and len(x) >= 2 and 0 <= x[0] <= 10000]
        r['longtask_n_10s'] = len(LT); r['longtask_ms_10s'] = float(sum(x[1] for x in LT)); r['longtask_max_ms'] = float(max([x[1] for x in LT] or [0]))
        r['commit_units_10s'] = sum(1 for e in (O.get('up') or []) if 0 <= e[3] <= 10000) if O.get('up') else np.nan
        try: r.update({f'cdp_{k}': v for k, v in lap_cdp.metrics(d).items()})
        except Exception as e: r['cdp_error'] = str(e)[:100]
        if not cos:
            try:
                m = X.trial(d); m = m[0] if isinstance(m, tuple) else m
                for k in ('t_first_child_req', 'stranded_frac_2000', 'stranded_frac_5000', 'W_intra_ms', 'W_proc_ms', 'goodput_mbps_3_10'):
                    if k in m: r[f'tm_{k}'] = m[k]
            except Exception as e: r['tm_error'] = str(e)[:100]
        out.append(r)
    return out
LAP = load_batch(W_, 'lmain') + load_batch(W_, 'lcos', cos=True)
keys = sorted({k for r in LAP for k in r})
with open(O_ + 'LAPTOP_TRIALS_ALL.csv', 'w', newline='') as f: w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(LAP)
# checkpoint audit: capture window, pose and stale (A1) per trial/checkpoint
CA = []
for r in LAP:
    d = f'{W_}runs/{r["batch"]}/{r["id"]}'
    try: R = json.load(open(d + '/R.json'))
    except Exception: continue
    ref = f"{W_}runs/refs/{'ref-c' if r['scene'] in ('coit', 'poland') else 'ref-a'}-{r['scene']}-{r['trace']}/R.json"
    RR = {x['cp']: x for x in json.load(open(ref))['refs']} if os.path.exists(ref) else {}
    for cp in CPS:
        c = (R.get('caps') or {}).get(str(cp)); row = dict(batch=r['batch'], id=r['id'], arm=r['arm'], net=r['net'], cp=cp, capture=bool(c) and os.path.exists(f'{d}/cap_{cp}.rgba'))
        if c: row.update(rs=c.get('rs'), re=c.get('re'), gc=c.get('gc'), in_window=c['rs'] >= cp - 100 and c['re'] < cp and c['gc'] < cp,
                         pose_err=float(np.linalg.norm(np.array(c['pos']) - np.array(RR[cp]['pos']))) if cp in RR else np.nan)
        row['stale_A1'] = str(cp) in (r.get('stale_cps') or '').split(); CA.append(row)
with open(O_ + 'LAPTOP_CHECKPOINT_AUDIT.csv', 'w', newline='') as f:
    k2 = sorted({k for r in CA for k in r}); w = csv.DictWriter(f, k2); w.writeheader(); w.writerows(CA)
# paired contrasts
MET = ['win05_psnr', 'win3_psnr', 'psnr_2000', 'psnr_5000', 'ssim_5000', 'lpips_5000', 'fv_ms', 't1m_ms', 'q5', 'q10', 'dt_p50', 'dt_p95', 'dt_p99', 'heap_end_mb',
       'longtask_ms_10s', 'mb_10s', 'cdp_rx_mb_10s', 'cdp_ttfb_p50', 'cdp_goodput_mbps_0_10s', 'cdp_n_connections', 'tm_t_first_child_req', 'tm_stranded_frac_2000', 'commit_units_10s']
CON = [('ac4', 'od'), ('ac4', 'rac4-od-noenh'), ('ac4', 'od-opt'), ('od-opt', 'od'), ('rac4-od-noenh', 'od')]
def pairs(rows, device):
    G = collections.defaultdict(dict)
    for r in rows:
        if r.get('valid') == 'True': G[(r['batch'], r['pair'])][r['arm']] = r
    P = []
    for (b, p), v in G.items():
        for t, base in CON:
            if t in v and base in v:
                row = dict(device=device, batch=b, pair=p, scene=v[t]['scene'], trace=v[t]['trace'], net=v[t]['net'], test=t, base=base)
                for m in MET: row[f'd_{m}'] = fnum(v[t].get(m)) - fnum(v[base].get(m))
                P.append(row)
    return P
PL = pairs(LAP, 'laptop')
# Thor matched data (identical estimator), restricted to laptop conditions
THOR = []
for b in ('u1b', 'opt', 'bw'):
    for r in csv.DictReader(open(f'{E}results/{b}_TRIALS.csv')):
        if r['valid'] != 'True' or r['scene'] not in ('cozy', 'coit') or r['trace'] not in ('orbit', 'stop_go') or r['net'] not in ('H20', 'B80'): continue
        r['batch'] = b; r['win05_psnr'] = fnum(r['auc_psnr']); r['win3_psnr'] = win(r, 3000); THOR.append(r)
PT = pairs(THOR, 'thor')
for r in csv.DictReader(open(E + 'metrics/REAL_NETWORK_TRIALS.csv')):   # Thor cloud store over Wi-Fi with the same throttle as laptop COS_THR
    pass
RT = [r for r in csv.DictReader(open(E + 'metrics/REAL_NETWORK_TRIALS.csv')) if r['run'] == 'rlc' and r['scene'] in ('cozy', 'coit') and r['trace'] == 'stop_go' and r.get('error', '') == '']
G = collections.defaultdict(dict)
for r in RT: G[r['pair']][r['arm']] = r
for p, v in G.items():
    for t, base in CON:
        if t in v and base in v:
            row = dict(device='thor', batch='rlc', pair=p, scene=v[t]['scene'], trace=v[t]['trace'], net='COS_THR', test=t, base=base)
            for m, src in (('win05_psnr', 'auc_psnr'), ('fv_ms', 'FV_measure_ms'), ('dt_p95', 'dt_p95'), ('dt_p99', 'dt_p99'), ('psnr_2000', 'psnr_2000'), ('psnr_5000', 'psnr_5000'), ('cdp_ttfb_p50', 'ttfb_p50'), ('cdp_n_connections', 'n_connections')):
                row[f'd_{m}'] = fnum(v[t].get(src)) - fnum(v[base].get(src))
            PT.append(row)
for r in PL:
    if r['net'] == 'COS_THR' or r['batch'] == 'lcos': r['net'] = 'COS_THR'
ALLP = PL + PT
k3 = sorted({k for r in ALLP for k in r})
with open(O_ + 'CROSS_DEVICE_PAIRS.csv', 'w', newline='') as f: w = csv.DictWriter(f, k3); w.writeheader(); w.writerows(ALLP)
S = []
for dev in ('laptop', 'thor'):
    for net in ('H20', 'B80', 'COS_THR'):
        for t, base in CON:
            for m in MET:
                C = collections.defaultdict(list)
                for r in ALLP:
                    if r['device'] == dev and r['net'] == net and r['test'] == t and r['base'] == base and np.isfinite(r.get(f'd_{m}', np.nan)): C[(r['scene'], r['trace'])].append(r[f'd_{m}'])
                if not C: continue
                s = cond_summary(C); lap_conds = {(r['scene'], r['trace']) for r in PL if r['net'] == net}
                S.append(dict(device=dev, net=net, contrast=f'{t} - {base}', metric=m, n_cond=s['n_cond'], median=s['median'], lo=s['lo'], hi=s['hi'], favorable=s['favorable'],
                              ci='' if s['ci'] is None else f"[{s['ci'][0]:.3f}, {s['ci'][1]:.3f}]", matched_conditions=';'.join(sorted(f'{a}/{b}' for a, b in C if (a, b) in lap_conds)) if dev == 'thor' else '',
                              per_condition=json.dumps({f'{a}/{b}': round(v, 3) for (a, b), v in s['per_condition'].items()})))
with open(O_ + 'CROSS_DEVICE_SUMMARY.csv', 'w', newline='') as f: w = csv.DictWriter(f, list(S[0].keys())); w.writeheader(); w.writerows(S)
for s in S:
    if s['metric'] in ('win05_psnr', 'win3_psnr', 'fv_ms', 'dt_p95') and s['contrast'] in ('ac4 - od', 'ac4 - rac4-od-noenh', 'ac4 - od-opt', 'od-opt - od'):
        print(s['device'], s['net'], s['contrast'], s['metric'], s['n_cond'], round(s['median'], 3), f"[{s['lo']:.2f},{s['hi']:.2f}]", s['favorable'], s['per_condition'])
