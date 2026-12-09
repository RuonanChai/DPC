#!/usr/bin/env python3
"""R15 Task 2a/2b (read-only, independent re-implementation): (a) pooled vs within-network Spearman of rho=goodput/mu with
W_proc (DPC commit wait) and whole-session frame-interval p95, n=120 prefix-class trials; (b) model-check cell subsets from
audits/G_model/CELL_PREDICTIONS.csv. Inputs: audits/G_model/{TRIAL_MEASURES.csv,CELL_PREDICTIONS.csv}. Output: t2ab.txt (argv[1])."""
import sys, numpy as np, pandas as pd
from scipy import stats
A = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; G = A + '/audits/G_model'; OUT = sys.argv[1]; L = []
def P(*a): s = ' '.join(str(x) for x in a); L.append(s); print(s)
sp = lambda x, y: float(stats.spearmanr(x, y, nan_policy='omit')[0])
T = pd.read_csv(G + '/TRIAL_MEASURES.csv', low_memory=False); T = T[T.valid.astype(str) == 'True'].copy()
NATIVE = {'od', 'strict', 'od-ns', 'v3', 'od16k-ns'}; STAGED = {'rac4-od', 'rac4-od-noenh', 'ac4-noprefix'}
T['cls'] = T.arm.map(lambda a: 'fine16k' if a == 'od16k-ns' else 'native' if a in NATIVE else 'staged' if a in STAGED else 'prefix')
const = (T.rtt_cfg_ms > 0) & (T.mbps_cfg > 0) & (T.has_trace_bw == 0)
r = T[const & (T.has_unit_commits == 1) & (T.cls == 'prefix')].copy()
n0 = T[(T.net == 'N0') & (T.has_unit_commits == 1) & (T.arm == 'ac4')]; mu = float(((n0.committed_mb_5000 - n0.committed_mb_1000) / 4).median())
r['rho'] = r.goodput_mbps_3_10 / 8 / mu
P('== (a) n =', len(r), 'arms', r.arm.value_counts().to_dict(), 'nets', r.net.value_counts().to_dict(), f'mu={mu:.4f} MB/s ({mu*8:.1f} Mb/s)')
P(f' pooled Spearman(rho,W_proc)={sp(r.rho, r.W_proc_ms):.3f}  (rho,dt_p95)={sp(r.rho, r.dt_p95):.3f}')
for name, f in (('median', 'median'), ('mean', 'mean')):
    c = r.copy()
    for v in ('rho', 'W_proc_ms', 'dt_p95'): c[v + '_c'] = c[v] - c.groupby('net')[v].transform(f)
    P(f' within-network, centred by network {name}: Spearman W_proc={sp(c.rho_c, c.W_proc_ms_c):.3f}  dt_p95={sp(c.rho_c, c.dt_p95_c):.3f}')
# rank-within-network then pool (alternative definition)
c = r.copy()
for v in ('rho', 'W_proc_ms', 'dt_p95'): c[v + '_r'] = c.groupby('net')[v].rank()
P(f' within-network ranks pooled (Spearman of within-net ranks): W_proc={sp(c.rho_r, c.W_proc_ms_r):.3f} dt_p95={sp(c.rho_r, c.dt_p95_r):.3f}')
pn = []
for n, x in r.groupby('net'):
    a, b = sp(x.rho, x.W_proc_ms), sp(x.rho, x.dt_p95); pn.append((n, len(x), a, b))
    P(f'   per network {n:5s} n={len(x):2d} rho range [{x.rho.min():.3f},{x.rho.max():.3f}]  Spearman W_proc={a:+.3f} dt_p95={b:+.3f}')
w = np.array([p[1] for p in pn]); P(f' n-weighted mean of per-network Spearman: W_proc={np.average([p[2] for p in pn], weights=w):+.3f} dt_p95={np.average([p[3] for p in pn], weights=w):+.3f}')
g = r.groupby('net')[['rho', 'W_proc_ms', 'dt_p95']].median(); P(f' over 7 network medians: W_proc={sp(g.rho, g.W_proc_ms):.3f} dt_p95={sp(g.rho, g.dt_p95):.3f}')
r2 = r[r.arm == 'ac4']; P(f' excluding the {int((r.arm!="ac4").sum())} ac4-orig (AC4 build) trials, n={len(r2)}: pooled W_proc={sp(r2.rho, r2.W_proc_ms):.3f} dt_p95={sp(r2.rho, r2.dt_p95):.3f}')
c = r2.copy()
for v in ('rho', 'W_proc_ms', 'dt_p95'): c[v + '_c'] = c[v] - c.groupby('net')[v].transform('median')
P(f'   centred (median) W_proc={sp(c.rho_c, c.W_proc_ms_c):.3f} dt_p95={sp(c.rho_c, c.dt_p95_c):.3f}')
# ---------------- (b) ----------------
C = pd.read_csv(G + '/CELL_PREDICTIONS.csv')
def sm(x, lab):
    s = sp(x.dlogA_pred, x.dpsnr_med); k = int((np.sign(x.dlogA_pred) == np.sign(x.dpsnr_med)).sum())
    P(f' {lab:70s} n={len(x):2d} sign {k}/{len(x)} Spearman {s:.3f}'); return x
P('\n== (b) cells', len(C), 'batches', sorted(C.batch.unique()), 'nets', sorted(C.net.unique()))
sm(C, 'all cells')
ac4b = C.contrast.eq('ac4 - od') & C.batch.isin(['abl', 'main']); sm(C[~ac4b], 'without ac4 - od in abl and main (preceding build)')
fit = (C.batch.isin(['u1b', 'b2']) & (C.net == 'H20')) | (C.net == 'N0')
sm(C[~fit], 'non-fitting cells (exclude u1b/b2 at H20 and N0)')
sm(C[~fit & ~ac4b], 'non-fitting and without preceding-build cells')
d = C.groupby(['contrast', 'net']).agg(dpsnr_med=('dpsnr_med', 'median'), dlogA_pred=('dlogA_pred', 'median')).reset_index(); sm(d, 'dedup (contrast,net): median over batches')
sm(C[C.dpsnr_med.abs() > 0.3], '|dPSNR|>0.3'); sm(C[C.n_cond >= 6], 'n_cond>=6'); sm(C[C.net != 'N0'], 'excluding N0 (loopback)')
sm(C[~fit | ac4b].iloc[0:0], '(placeholder)') if False else None
P('\n fitting cells (14 expected):')
for _, x in C[fit].iterrows(): P(f'   {x.contrast:28s} {x.batch:5s} {x.net:5s} n_cond={x.n_cond:2d} dPSNR={x.dpsnr_med:+.3f} pred={x.dlogA_pred:+.3f}')
P(' sign mismatches (all 48):')
for _, x in C[np.sign(C.dlogA_pred) != np.sign(C.dpsnr_med)].iterrows(): P(f'   {x.contrast:28s} {x.batch:5s} {x.net:5s} n_cond={x.n_cond:2d} dPSNR={x.dpsnr_med:+.3f} pred={x.dlogA_pred:+.3f} fitting={bool(fit[_])}')
P(' sign mismatches in the dedup set:')
for _, x in d[np.sign(d.dlogA_pred) != np.sign(d.dpsnr_med)].iterrows(): P(f'   {x.contrast:28s} {x.net:5s} dPSNR={x.dpsnr_med:+.3f} pred={x.dlogA_pred:+.3f}')
P(' all 48 cells:')
for _, x in C.iterrows(): P(f'   {x.contrast:28s} {x.batch:5s} {x.net:5s} n_cond={x.n_cond:2d} dPSNR={x.dpsnr_med:+.3f} pred={x.dlogA_pred:+.3f} fit={bool(fit[_])}')
open(OUT + '/t2ab.txt', 'w').write('\n'.join(L) + '\n')
