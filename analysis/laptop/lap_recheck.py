"""Independent recomputation of Table II (main text) from raw trial tables, written separately from lap_analyze.py.
Pairs by (batch, pair id); condition median over repetitions; median over conditions; count of conditions with positive difference."""
import csv, collections, statistics as st, json
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
def rows(path, nets, traces=('orbit', 'stop_go')):
    return [r for r in csv.DictReader(open(path)) if r['valid'] == 'True' and r['net'] in nets and r['scene'] in ('cozy', 'coit') and r['trace'] in traces]
def contrast(R, a, b, m, sign=1):
    P = collections.defaultdict(dict)
    for r in R: P[(r.get('_b', ''), r['pair'])][r['arm']] = r
    C = collections.defaultdict(list)
    for k, v in P.items():
        if a in v and b in v: C[(v[a]['scene'], v[a]['trace'])].append(sign * (float(v[a][m]) - float(v[b][m])))
    cm = [st.median(x) for x in C.values()]
    return round(st.median(cm), 2), f'{sum(c > 0 for c in cm)}/{len(cm)}'
LAP = rows(E + 'laptop_handoff/work/results/lmain_TRIALS.csv', ('H20', 'B80'))
TH = []
for b in ('u1b', 'opt'): TH += [dict(r, _b=b) for r in rows(E + f'results/{b}_TRIALS.csv', ('H20',))]
TB = [dict(r, _b='bw') for r in rows(E + 'results/bw_TRIALS.csv', ('B80',), ('stop_go',))]
out = {}
for net, L, T in (('H20', [r for r in LAP if r['net'] == 'H20'], TH), ('B80', [r for r in LAP if r['net'] == 'B80' and r['trace'] == 'stop_go'], TB), ('B80all', [r for r in LAP if r['net'] == 'B80'], [])):
    for name, a, b, m, sg in (('dPSNR_OD', 'ac4', 'od', 'auc_psnr', 1), ('dPSNR_PDOD', 'ac4', 'rac4-od-noenh', 'auc_psnr', 1), ('dPSNR_OPT', 'ac4', 'od-opt', 'auc_psnr', 1),
                              ('FV_s', 'ac4', 'od', 'fv_ms', 1), ('p95_ms', 'ac4', 'od', 'dt_p95', 1)):
        for dev, R in (('laptop', L), ('thor', T)):
            try: v = contrast(R, a, b, m, sg); out[f'{net}|{name}|{dev}'] = (round(v[0] / 1000, 2), v[1]) if name == 'FV_s' else v
            except Exception: pass
print(json.dumps(out, indent=0)); json.dump(out, open(E + 'results/laptop/TABLE_II_RECHECK.json', 'w'), indent=1)
