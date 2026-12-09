"""R15: recompute the model-cell checks of ER Sec. 8 from the frozen audits/G_model/CELL_PREDICTIONS.csv (read-only).
Sign check: sign(dlogA_pred) == sign(dpsnr_med) (as audits/G_model/model.py). Rank check: Spearman(dlogA_pred, dpsnr_med).
Fitting cells (14): cells whose trials supplied model constants in audits/G_model/model.py:
  W_proc per class and c_start fitted on u1b (H20); W_proc fine16k on b2 H20 (od16k-ns); mu from all N0 (loopback) trials.
  -> every cell with (batch in {u1b,b2} and net H20) or net N0.
Preceding-build cells (2): contrast 'ac4 - od' in batches abl and main (module c11d0ec7).
Writes analysis/er_r15/model_cells_flagged.csv and prints the statistics."""
import csv, sys, numpy as np, scipy.stats as ss, os
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
OUT = E + 'TMM_R15_AUTHOR_MERGE_20261202/analysis/er_r15/'
MC = list(csv.DictReader(open(E + 'audits/G_model/CELL_PREDICTIONS.csv')))
for r in MC:
    r['p'] = float(r['dlogA_pred']); r['q'] = float(r['dpsnr_med']); r['m'] = float(r['dlogA_meas'])
    r['fit'] = (r['batch'] in ('u1b', 'b2') and r['net'] == 'H20') or r['net'] == 'N0'
    r['prev'] = r['contrast'] == 'ac4 - od' and r['batch'] in ('abl', 'main')
    r['sign_ok'] = np.sign(r['p']) == np.sign(r['q'])
def stat(S, lab):
    rho = ss.spearmanr([r['p'] for r in S], [r['q'] for r in S])[0]
    print(f'{lab:60s} n={len(S):2d} sign {sum(r["sign_ok"] for r in S)}/{len(S)}  Spearman {rho:.3f}')
    return rho
stat(MC, 'all cells')
stat([r for r in MC if not r['prev']], 'without the two preceding-build cells')
stat([r for r in MC if not r['fit']], 'non-fitting cells')
stat([r for r in MC if r['fit']], 'fitting cells')
stat([r for r in MC if not r['fit'] and not r['prev']], 'non-fitting, without preceding-build')
print('fitting cells:', sorted((r['contrast'], r['batch'], r['net']) for r in MC if r['fit']))
print('sign mismatches:', [(r['contrast'], r['batch'], r['net'], round(r['q'], 3), round(r['p'], 3)) for r in MC if not r['sign_ok']])
print('Spearman pred vs meas dlogA (all):', round(ss.spearmanr([r['p'] for r in MC], [r['m'] for r in MC])[0], 3))
# collapse to distinct contrast x network pairs
import collections
for agg in ('median', 'mean'):
    G = collections.defaultdict(list)
    for r in MC: G[(r['contrast'], r['net'])].append(r)
    f = np.median if agg == 'median' else np.mean
    P = [f([r['p'] for r in v]) for v in G.values()]; Q = [f([r['q'] for r in v]) for v in G.values()]
    print(f'collapsed ({agg} over batches) n={len(G)} sign {sum(np.sign(a) == np.sign(b) for a, b in zip(P, Q))}/{len(G)} Spearman {ss.spearmanr(P, Q)[0]:.3f}')
for excl in (False, True):
    G = collections.defaultdict(list)
    for r in MC:
        if excl and r['prev']: continue
        G[(r['contrast'], r['net'])].append(r)
    for agg, f in (('median', np.median), ('mean', np.mean), ('first', lambda x: x[0])):
        P = [f([r['p'] for r in v]) for v in G.values()]; Q = [f([r['q'] for r in v]) for v in G.values()]
        print(f'  excl_prev={excl} {agg}: n={len(G)} sign {sum(np.sign(a) == np.sign(b) for a, b in zip(P, Q))}/{len(G)} rho {ss.spearmanr(P, Q)[0]:.3f}')
with open(OUT + 'model_cells_flagged.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['contrast', 'batch', 'net', 'n_cond', 'dlogA_pred', 'dlogA_meas', 'dpsnr_med', 'fitting_cell', 'preceding_build', 'sign_agrees'])
    for r in MC: w.writerow([r['contrast'], r['batch'], r['net'], r['n_cond'], r['dlogA_pred'], r['dlogA_meas'], r['dpsnr_med'], int(r['fit']), int(r['prev']), int(r['sign_ok'])])
# variant: strict arm-level definition (b2 contributed only the od16k-ns arm to W_proc fine16k, so 'ac4 - od' b2 H20 did not supply fitting data)
strict_fit = lambda r: r['fit'] and not (r['contrast'] == 'ac4 - od' and r['batch'] == 'b2')
stat([r for r in MC if not strict_fit(r)], 'non-fitting cells, arm-level definition (35 expected)')
