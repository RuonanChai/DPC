"""Where the transfer-and-commit model errs (descriptive, no new trials).
Inputs: audits/G_model/CELL_PREDICTIONS.csv (48 contrast x network cells, model.py), audits/G_model/TRIAL_MEASURES.csv,
results/laptop/LAPTOP_TRIALS_ALL.csv. A cell is a sign error when sign(dlogA_pred) != sign(median dPSNR).
For each sign error: predicted and measured change of the drawable-splat area (the model's proxy) and the PSNR change.
For the 50 and 80 Mb/s cells (batch bw: Cozy and Coit, stop-and-go, 3 repetitions) the script lists per-condition medians of
PSNR at 5 and 10 s and of drawn splats, and the enhancement bytes received in 10 s, to show the base-layer precision plateau.
Output: results/MODEL_ERRORS.csv and results/MODEL_ERRORS_SUMMARY.txt."""
import csv, statistics as st, collections
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
C = list(csv.DictReader(open(E + 'audits/G_model/CELL_PREDICTIONS.csv')))
T = list(csv.DictReader(open(E + 'audits/G_model/TRIAL_MEASURES.csv')))
f = lambda x: float(x) if x not in ('', 'nan', None) else float('nan')
out, L = [], []
for r in C:
    d, p, m = f(r['dpsnr_med']), f(r['dlogA_pred']), f(r['dlogA_meas'])
    if (d > 0) != (p > 0):
        out.append(dict(contrast=r['contrast'], batch=r['batch'], net=r['net'], n_cond=r['n_cond'], dpsnr_med=round(d, 3), cond_favoring=r['dpsnr_pos'],
                        dlogA_pred=round(p, 3), dlogA_meas=round(m, 3), proxy_sign_matches_psnr=(m > 0) == (d > 0)))
big = [r for r in C if abs(f(r['dpsnr_med'])) > 0.3]
L.append(f'cells {len(C)}; sign errors {len(out)}; cells with |dPSNR|>0.3: {len(big)}, sign errors among them {sum((f(r["dpsnr_med"])>0)!=(f(r["dlogA_pred"])>0) for r in big)}')
for o in out: L.append('  ' + ', '.join(f'{k}={v}' for k, v in o.items()))
L.append('bw cells, per condition (median over 3 repetitions):')
G = collections.defaultdict(list)
for r in T:
    if r['batch'] == 'bw' and r['valid'] in ('True', '1'): G[(r['net'], r['scene'], r['arm'])].append(r)
for k in sorted(G):
    v = G[k]; md = lambda c: round(st.median([f(x[c]) for x in v]), 2)
    L.append(f'  {k[0]} {k[1]:5s} {k[2]:14s} psnr5 {md("psnr_5000"):6} psnr10 {md("psnr_10000"):6} tavg {md("auc_psnr"):6} drawn10 {md("drawn_10000"):10} enh_mb_10 {md("enh_mb_10")}  per-rep psnr10 {[round(f(x["psnr_10000"]),1) for x in v]}')
L.append('laptop, 80 Mb/s (median over 3 repetitions):')
LP = collections.defaultdict(list)
for r in csv.DictReader(open(E + 'results/laptop/LAPTOP_TRIALS_ALL.csv')):
    if r.get('net') == 'B80' and r.get('valid', 'True') in ('True', '1', 'true'): LP[(r['scene'], r['trace'], r['arm'])].append(r)
for k in sorted(LP):
    v = LP[k]; md = lambda c: round(st.median([f(x[c]) for x in v if f(x[c]) == f(x[c])]), 2)
    L.append(f'  {k[0]:5s} {k[1]:8s} {k[2]:14s} n {len(v)} psnr5 {md("psnr_5000")} psnr10 {md("psnr_10000")} tavg {md("auc_psnr")}')
with open(E + 'results/MODEL_ERRORS.csv', 'w', newline='') as fo:
    w = csv.DictWriter(fo, list(out[0])); w.writeheader(); w.writerows(out)
open(E + 'results/MODEL_ERRORS_SUMMARY.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
