"""G_model: transfer-unit / decode-unit / commit-unit model of paged 3DGS LoD streaming, and its validation on existing logs.
Inputs : TRIAL_MEASURES.csv, CHUNK_MEASURES.csv (extract.py), ASSET_STRUCT.json (assets_struct.py), ASSET_DEPTH.json (assets_depth.py)
Outputs: MODEL_RESULTS.txt (all numbers quoted in MODEL.md), MODEL_PREDICTIONS.csv (per-trial predictions),
         CELL_PREDICTIONS.csv (per contrast x network), model_vs_measured.pdf
Labels used in the output: MEASURED (read from logs), FITTED (estimated from a named training subset), PRED (model output
on data not used for fitting), INFERRED (assumption / proxy).
Run: nice -n 19 python3 audits/G_model/model.py"""
import json, numpy as np, pandas as pd
from scipy import stats
G = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/audits/G_model'
rng = np.random.default_rng(7)
OUT = []
def P(*a):
    s = ' '.join(str(x) for x in a); OUT.append(s); print(s)

T = pd.read_csv(f'{G}/TRIAL_MEASURES.csv', low_memory=False); T = T[T.valid.astype(str) == 'True'].copy()
C = pd.read_csv(f'{G}/CHUNK_MEASURES.csv', low_memory=False); C = C[C.id.isin(set(T.id))].copy()
AS = json.load(open(f'{G}/ASSET_STRUCT.json')); AD = json.load(open(f'{G}/ASSET_DEPTH.json'))
T['Bk'] = T.mbps_cfg * 0.125          # link rate in kB/ms (= MB/s)  [config]
T['R'] = T.rtt_cfg_ms                   # base RTT [config]
SHAPED = (T.R > 0) & (T.mbps_cfg > 0)
CONST = SHAPED & (T.has_trace_bw == 0)  # constant-rate shaped links (H5,H20,WANS,B30/50/80,IVM)
NATIVE = {'od', 'strict', 'od-ns', 'v3', 'od16k-ns'}
STAGED = {'rac4-od', 'rac4-od-noenh', 'ac4-noprefix'}
def cls(a):
    if a == 'od16k-ns': return 'fine16k'
    if a in NATIVE: return 'native'
    if a in STAGED: return 'staged'
    return 'prefix'   # AC4.1 and its ablations with prefix commit on (sub-block commit)
T['cls'] = T.arm.map(cls); C['cls'] = C.arm.map(cls)
def beta(row):
    a = 'fine16k' if row.asset == 'fine16k' else ('native' if row.asset == 'native' else 'rac4')
    return AS[f'{row.scene}/{a}']['bytes_per_splat']
T['beta'] = T.apply(beta, axis=1)

def boot_med(x, n=2000):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 2: return (np.nan, np.nan)
    b = np.median(rng.choice(x, (n, len(x))), axis=1); return tuple(np.percentile(b, [2.5, 97.5]).round(3))

# ------------------------------------------------------------------ S1 emulator conformance
P('== S1 network abstraction check (MEASURED vs config) ==')
s = T[SHAPED]
P(' TTFB reused socket / R : median %.3f IQR %s' % ((s.ttfb_reuse_med / s.R).median(), np.percentile((s.ttfb_reuse_med / s.R).dropna(), [25, 75]).round(3)))
P(' TTFB new socket / 2R   : median %.3f IQR %s' % ((s.ttfb_new_med / (2 * s.R)).median(), np.percentile((s.ttfb_new_med / (2 * s.R)).dropna(), [25, 75]).round(3)))
c = T[CONST]; ps = c.flow_rate_med_kBms * c.n_body_3_10 / c.Bk
P(' per-flow rate x mean bodies / B (processor sharing): median %.3f IQR %s n=%d' % (ps.median(), np.percentile(ps.dropna(), [25, 75]).round(3), ps.notna().sum()))

# ------------------------------------------------------------------ S2 granularity wait
P('\n== S2 granularity wait W_intra = S_commit * n_body / (2B)  (no fitted parameter) ==')
d = T[CONST & (T.has_unit_commits == 1)].copy()
d['Wi_pred'] = d.unit_bytes_med / 1e3 * d.n_body_mean / (2 * d.Bk)
ok = d.W_intra_ms.notna() & d.Wi_pred.notna() & (d.W_intra_ms > 0)
lx, ly = np.log10(d.Wi_pred[ok]), np.log10(d.W_intra_ms[ok]); sl, ic, r, _, _ = stats.linregress(lx, ly)
P(' trials %d  log-log slope %.3f  R^2 %.3f  median meas/pred %.3f  IQR %s' % (ok.sum(), sl, r * r, (d.W_intra_ms / d.Wi_pred)[ok].median(), np.percentile((d.W_intra_ms / d.Wi_pred)[ok], [25, 75]).round(2)))
g = d[ok].groupby(['batch', 'net', 'arm'])[['unit_bytes_med', 'n_body_mean', 'Wi_pred', 'W_intra_ms']].median().round(1)
P(g.to_string())
P(' N0 (unshaped): measured W_intra median by arm:', T[(T.net == 'N0') & (T.has_unit_commits == 1)].groupby('arm').W_intra_ms.median().round(2).to_dict(), '(model: -> 0 as B -> inf)')
S2 = d[ok]

# ------------------------------------------------------------------ S3 per-chunk first-drawable latency
P('\n== S3 per-chunk latency: L = R(1+new_socket) + S_unit/b + c_class ; c fitted on u1b (H20) only ==')
C['R'] = C.rtt_cfg_ms; C['b'] = C.req_bytes / 1e3 / C.xfer_ms
base = (C.R > 0) & (C.chunk > 0) & C.t_req.notna() & (C.t_req > 300) & (C.b > 0) & C.ttfb.notna()
for RATE in ('cfg', 'meas'):
  P(f' --- rate variant: {RATE} ({"b = B/n_bodies(during transfer): config + measured concurrency" if RATE == "cfg" else "b = measured rate of this transfer (tests only the client-side offset)"})')
  rows = []
  for name, mask, Lcol, Scol in (
        ('first sub-block (prefix arms)', C.cls == 'prefix', 't_first_commit', 'sub'),
        ('whole chunk, prefix arms (last sub-block)', C.cls == 'prefix', 't_last_commit', 'chunk'),
        ('whole chunk, staged RAC4 arms', C.cls == 'staged', 't_last_commit', 'chunk'),
        ('whole chunk, native arms', C.cls.isin(['native', 'fine16k']), 't_last_commit', 'chunk')):
      x = C[base & mask & C[Lcol].notna() & (C[Lcol] <= 10000)].copy()
      S = np.where(Scol == 'sub', x.chunk_bytes / x.n_subs.fillna(16), x.req_bytes) / 1e3
      x['L'] = x[Lcol] - x.t_req
      if RATE == 'cfg':   # config-level rate: b = B / (mean number of bodies sharing the link during this transfer)
          x = x[x.n_body_during.notna() & (x.mbps_cfg > 0)].copy(); S = np.where(Scol == 'sub', x.chunk_bytes / x.n_subs.fillna(16), x.req_bytes) / 1e3
          x['b'] = x.mbps_cfg * 0.125 / x.n_body_during.clip(lower=1)
      x['L0'] = x.R * (1 + x.new_socket) + S / x.b
      tr = x.batch == 'u1b'; cfit = float((x.L - x.L0)[tr].median()); x['Lp'] = x.L0 + cfit
      te = ~tr
      e = (x.L - x.Lp)[te]; r2 = 1 - ((x.L - x.Lp)[te] ** 2).sum() / ((x.L[te] - x.L[te].mean()) ** 2).sum()
      P(f' {name}: c_fit(u1b)={cfit:.1f} ms [FITTED]; test chunks={te.sum()} median|err|={e.abs().median():.0f} ms  median err={e.median():.0f} ms  R^2={r2:.3f}')
      for net, xx in x[te].groupby('net'):
          ee = xx.L - xx.Lp; P(f'    {net:5s} n={len(xx):5d} meas med {xx.L.median():7.0f}  pred med {xx.Lp.median():7.0f}  med|err| {ee.abs().median():6.0f}')
      x['model'] = name; rows.append(x[['id', 'batch', 'net', 'arm', 'chunk', 'L', 'Lp', 'model']])
  if RATE == 'cfg': CH = pd.concat(rows)

# ratio first sub-block (AC) vs whole chunk (native OD), per network
P(' ratio median L_first(prefix) / median L_whole(native OD), measured vs predicted, by net:')
for net in ['H5', 'H20', 'VAR', 'IVM', 'IVV', 'B30', 'B50', 'B80', 'WANS']:
    a = CH[(CH.net == net) & (CH.model.str.startswith('first')) & (CH.arm == 'ac4')]; b = CH[(CH.net == net) & (CH.model.str.contains('native')) & (CH.arm == 'od')]
    if len(a) and len(b): P(f'    {net:5s} meas {a.L.median() / b.L.median():.3f}  pred {a.Lp.median() / b.Lp.median():.3f}  (n {len(a)}/{len(b)})')
x = C[(C.net == 'N0') & (C.chunk > 0) & C.t_first_commit.notna() & (C.t_first_commit <= 10000)]
P(' N0 (model without queue term fails): median L_first-commit by arm (ms):', x.assign(L=x.t_first_commit - x.t_req).groupby('arm').L.median().round(0).to_dict())

# ------------------------------------------------------------------ S4 closed-loop goodput (MVA)
P('\n== S4 closed-loop link utilisation: exact MVA, N=3 slots, PS link demand D=S/B, delay Z=(R(1+nu)+H)(1+a) ==')
def mva(N, D, Z):
    Q = 0.0
    for n in range(1, N + 1):
        Rq = D * (1 + Q); X = n / (Z + Rq); Q = X * Rq
    return min(1.0, X * D)
Ch = C.assign(H=C.t_parse_done - C.t_last_byte)
H_nat = float(Ch[(Ch.batch.isin(['u1b', 'b2'])) & (Ch.arm == 'od')].H.median()); H_16 = float(Ch[(Ch.batch == 'b2') & (Ch.arm == 'od16k-ns')].H.median())
H_stg = float(T[(T.batch == 'u1b') & (T.arm == 'rac4-od-noenh')].tail_commit_med.median())
HMAP = {'native': H_nat, 'fine16k': H_16, 'staged': H_stg, 'prefix': 0.0}
P(f' slot hold after last byte H [MEASURED at H20, reused elsewhere]: native {H_nat:.1f} ms, fine16k {H_16:.1f} ms, staged RAC4 {H_stg:.1f} ms, prefix arms 0 (early slot release)')
m = T[CONST].copy()
m['nu'] = m.n_newsock_10 / m.n_req_10; m['ab'] = m.n_abort_10 / (m.n_req_10 - m.n_abort_10).clip(lower=1)
m['Z'] = (m.R * (1 + m.nu) + m.cls.map(HMAP)) * (1 + m.ab); m['D'] = m.req_bytes_med / 1e3 / m.Bk
m['U_pred'] = [mva(3, D, Z) for D, Z in zip(m.D, m.Z)]
e = (m.util_3_10.clip(upper=1) - m.U_pred)
P(' trials %d  median err %.3f  median|err| %.3f  Spearman(pred,meas) %.3f' % (e.notna().sum(), e.median(), e.abs().median(), stats.spearmanr(m.U_pred, m.util_3_10, nan_policy='omit')[0]))
P(m.groupby(['net', 'arm'])[['D', 'Z', 'U_pred', 'util_3_10', 'slots_free_mean']].median().round(3).to_string())
def ucell(batch, net, a):
    x = m[(m.batch == batch) & (m.net == net) & (m.arm == a)]; return x.U_pred.median(), x.util_3_10.median()
for batch, net in [('nets', 'H5'), ('nets', 'H20'), ('main', 'H20'), ('b2', 'H20'), ('nets', 'WANS')]:
    p1, m1 = ucell(batch, net, 'od16k-ns'); p0, m0 = ucell(batch, net, 'od')
    P(f'  od16k-ns vs od {batch}/{net}: util pred {p1:.3f} vs {p0:.3f} (ratio {p1 / p0:.3f}); meas {m1:.3f} vs {m0:.3f} (ratio {m1 / m0:.3f})')

# ------------------------------------------------------------------ S5 client capacity and regime
P('\n== S5 client capacity mu (committed rate on N0, 1-5 s) and load factor rho = goodput/mu ==')
n0 = T[(T.net == 'N0') & (T.has_unit_commits == 1)].copy()
n0['mu_MBs'] = (n0.committed_mb_5000 - n0.committed_mb_1000) / 4.0; n0['mu_Ms'] = (n0.committed_msplats_5000 - n0.committed_msplats_1000) / 4.0
mu = n0.groupby('arm')[['mu_MBs', 'mu_Ms']].median(); P(' [MEASURED, N0]'); P(mu.round(3).to_string())
for a in mu.index: P(f'   {a}: mu = {mu.loc[a, "mu_MBs"] * 8:.0f} Mbps of committed bytes; 95% CI {tuple(np.round(np.array(boot_med(n0[n0.arm == a].mu_MBs)) * 8, 0))}')
MU = {'native': mu.loc['od', 'mu_MBs'], 'prefix': mu.loc['ac4', 'mu_MBs'], 'staged': mu.loc['rac4-od', 'mu_MBs']}
MUS = {'native': mu.loc['od', 'mu_Ms'], 'prefix': mu.loc['ac4', 'mu_Ms'], 'staged': mu.loc['rac4-od', 'mu_Ms']}
r = T[CONST & (T.has_unit_commits == 1) & T.cls.isin(MU)].copy()
r['rho'] = (r.goodput_mbps_3_10 / 8) / r.cls.map(MU); r['backlog_growth_mb'] = r.stranded_mb_5000 - r.stranded_mb_2000
P(r.groupby(['net', 'arm'])[['goodput_mbps_3_10', 'rho', 'W_proc_ms', 'stranded_mb_2000', 'stranded_mb_5000', 'backlog_growth_mb', 'dt_p95']].median().round(2).to_string())
for k in ('prefix', 'native', 'staged'):
    x = r[r.cls == k]; P(f'  {k}: Spearman(rho, W_proc) = {stats.spearmanr(x.rho, x.W_proc_ms, nan_policy="omit")[0]:.3f}  Spearman(rho, dt_p95) = {stats.spearmanr(x.rho, x.dt_p95, nan_policy="omit")[0]:.3f}  n={len(x)}')
P('  NOTE: stranded bytes include partially received in-flight units (~n*S/2), so they rise with B in every regime; they are not a clean backlog signal.')
P('  predicted client-bound threshold B* ~ mu: AC4.1 %.0f Mbps, RAC4 staged %.0f Mbps, native OD %.0f Mbps (lower bounds: N0 also loads the CPU with 200 Mbps of network I/O) [INFERRED]' % (MU['prefix'] * 8, MU['staged'] * 8, MU['native'] * 8))

# ------------------------------------------------------------------ S6 per-unit decode cost (b3)
P('\n== S6 per-sub-block decode latency c(S)=c0+c1*S (b3, H20, 4 sub-block sizes) ==')
b3 = T[T.batch == 'b3'].copy(); b3['S'] = b3.arm.map({'ac4': 4096, 'ac4-s2048': 2048, 'ac4-s8192': 8192, 'ac4-s16384': 16384})
A = np.vstack([np.ones(len(b3)), b3.S]).T; cf = np.linalg.lstsq(A, b3.ac_decode_ms_per_sub, rcond=None)[0]
bs = []
for _ in range(2000):
    i = rng.integers(0, len(b3), len(b3)); bs.append(np.linalg.lstsq(A[i], b3.ac_decode_ms_per_sub.values[i], rcond=None)[0])
bs = np.array(bs); P(f' c0 = {cf[0]:.2f} ms [FITTED; 95% CI {np.percentile(bs[:, 0], [2.5, 97.5]).round(2)}], c1 = {cf[1] * 1e3:.3f} us/splat [CI {np.percentile(bs[:, 1] * 1e3, [2.5, 97.5]).round(3)}]')
P(' per-S medians (ms):', b3.groupby('S').ac_decode_ms_per_sub.median().round(2).to_dict(), '; fixed share at 4096 = %.2f' % (cf[0] / (cf[0] + cf[1] * 4096)))
nat = C[(C.cls == 'native') & C.parse_ms.notna() & (C.chunk > 0) & (C.R > 0)]
P(f' native whole-chunk parse (65,536 splats) median {nat.parse_ms.median():.1f} ms = {nat.parse_ms.median() / 65.536:.2f} us/splat; RAC4 4096 sub-block: {(cf[0] + cf[1] * 4096) / 4.096:.2f} us/splat (decode latency, includes worker messaging; not throughput: workers run in parallel)')
P(' NOTE: decode_ms is a latency (post->result) and may include worker queueing; c0 is therefore an upper bound on the pure fixed cost. Main-thread upload/LoD-mask cost per commit is NOT decomposed (unknown).')

# ------------------------------------------------------------------ S7 start-up chain
P('\n== S7 serial start-up chain: time of first child-chunk request (header -> root -> exposure) ==')
def hdrb(row):
    a = 'fine16k' if row.asset == 'fine16k' else ('native' if row.asset == 'native' else 'rac4'); return AS[f'{row.scene}/{a}']
def chain0(row):
    h = hdrb(row); R = row.R; B = row.Bk * 1e3  # bytes/ms
    hb = h['header_bytes']; c0b = h['chunk_bytes_c0']; head_stream = row.cls == 'prefix' and row.arm != 'ac4-nohead'
    if head_stream:   # one request: header + root prefix; first sub-block committed as soon as it lands
        return 2 * R + (hb + c0b / 16) / B
    t = 2 * R + 65536 / B
    if hb > 65536: t += R + (hb - 65536) / B           # second header request (fine16k)
    root_needed = c0b / 16 if row.cls == 'prefix' else c0b   # whole root unless prefix commit
    return t + R + (hb + root_needed - max(65536, hb)) / B
m7 = T[CONST & T.t_first_child_req.notna()].copy(); m7['chain0'] = m7.apply(chain0, axis=1)
grp = m7.arm.map(lambda a: 'native' if a in NATIVE else ('head' if (cls(a) == 'prefix' and a != 'ac4-nohead') else 'nohead'))
m7['grp'] = grp; cfit = (m7.t_first_child_req - m7.chain0)[m7.batch == 'u1b'].groupby(m7.grp[m7.batch == 'u1b']).median()
cfit['nohead'] = cfit.get('nohead', np.nan) if 'nohead' in cfit else (m7.t_first_child_req - m7.chain0)[(m7.batch == 'u1b') & (m7.arm == 'rac4-od-noenh')].median()
P(' client exposure cost c_start [FITTED on u1b]:', cfit.round(1).to_dict())
m7['pred'] = m7.chain0 + m7.grp.map(cfit); te = m7.batch != 'u1b'; e = (m7.t_first_child_req - m7.pred)[te]
P(f' test trials {te.sum()}: median|err| {e.abs().median():.0f} ms, median err {e.median():.0f} ms, Spearman {stats.spearmanr(m7.pred[te], m7.t_first_child_req[te])[0]:.3f}')
P(m7[te].groupby(['net', 'arm'])[['pred', 't_first_child_req']].median().round(0).to_string())
P(' LoD nodes exposable after s serial stages (ASSET_DEPTH, exact from the LoD tree):')
for sc in AD:
    nn, ff = AD[sc]['native']['nodes_by_stage'], AD[sc]['fine16k']['nodes_by_stage']
    P(f'   {sc:9s} native {nn[:6]}  fine16k {ff[:6]}  ratio {[round(a / b, 2) for a, b in zip(nn[:6], ff[:6])]}')

# ------------------------------------------------------------------ S8 outcome-level model: drawable-splat curve
P('\n== S8 outcome proxy: N(t) = r_s (t - t0)+,  r_s = min(U B / beta, mu_s),  t0 = start-up chain + W_intra + W_proc ==')
W_proc_G = T[(T.batch == 'u1b')].groupby('cls').W_proc_ms.median().to_dict()
W_proc_G['fine16k'] = float(T[(T.batch == 'b2') & (T.arm == 'od16k-ns')].W_proc_ms.median())
P(' W_proc constant per class [FITTED on u1b/b2 H20]:', {k: round(v, 1) for k, v in W_proc_G.items()})
MUS['fine16k'] = MUS['native'] * float(T[(T.batch == 'nets') & (T.net == 'N0') & (T.arm == 'od16k-ns')].goodput_mbps_10.median() / T[(T.batch == 'nets') & (T.net == 'N0') & (T.arm == 'od')].goodput_mbps_10.median())
P(' mu_s (Msplat/s) [MEASURED N0 commits; fine16k INFERRED = native x N0 goodput ratio]:', {k: round(v, 3) for k, v in MUS.items()})
def predA(row, cap=True, delay=True, util=True, beta_on=True):
    k = row.cls; mus = MUS[k] * 1e6 / 1e3 if cap else 1e9   # splats/ms
    if row.net == 'N0' or not (row.mbps_cfg > 0):
        rs = mus; t0 = W_proc_G[k] * 0 + 300.0   # unshaped: client bound; start ~ warm-up (INFERRED)
    else:
        Bb = row.Bk * 1e3; S = row.req_bytes_med if np.isfinite(row.req_bytes_med) else 1.1e6
        nu = row.n_newsock_10 / max(1, row.n_req_10); ab = row.n_abort_10 / max(1, row.n_req_10 - row.n_abort_10)
        U = mva(3, S / Bb, (row.R * (1 + nu) + HMAP[k]) * (1 + ab)) if util else 1.0
        rs = min(U * Bb / (row.beta if beta_on else 18.0), mus)
        unit = S / 16 if k == 'prefix' else S
        if row.arm.startswith('ac4-s'): unit = S * int(row.arm[5:]) / 65536
        n_b = row.n_body_mean if np.isfinite(row.n_body_mean) else 2.5
        t0 = chain0(row) + {'native': cfit['native'], 'fine16k': cfit['native'], 'staged': cfit['nohead'], 'prefix': cfit['head'] if row.arm != 'ac4-nohead' else cfit['nohead']}[k] + unit * n_b / (2 * Bb) + W_proc_G[k]
        if not delay: t0 = 300.0
    a, b = 500.0, 10000.0
    A = rs * (max(0, b - t0) ** 2 - max(0, a - t0) ** 2) / 2 / 1e3   # splat*s
    return pd.Series({'rs_pred': rs * 1e3, 't0_pred': t0, 'A_pred': A})
T = T.join(T.apply(predA, axis=1))
ABL = {'no client cap (mu=inf)': dict(cap=False), 'no delay terms (t0 const)': dict(delay=False), 'no per-request overhead (U=1)': dict(util=False), 'no bytes/splat term': dict(beta_on=False)}
for nm, kw in ABL.items(): T['A_' + nm] = T.apply(lambda r_: predA(r_, **kw)['A_pred'], axis=1)
CONTRASTS = [('od16k-ns', 'od', 'transfer unit 65k->16k'), ('ac4', 'ac4-noprefix', 'commit unit 65k->4k'),
             ('ac4-s2048', 'ac4', 'decode+commit 4k->2k'), ('ac4-s8192', 'ac4', 'decode+commit 4k->8k'), ('ac4-s16384', 'ac4', 'decode+commit 4k->16k'),
             ('rac4-od-noenh', 'od', 'asset+decode unit (RAC4 staged)'), ('rac4-od', 'od', 'asset+decode unit (RAC4 staged)'), ('ac4', 'rac4-od-noenh', 'commit+scheduler'),
             ('ac4', 'rac4-od', 'commit+scheduler'), ('ac4', 'od', 'full system')]
cells = []
for a, b, fam in CONTRASTS:
    for (batch, net), X in T[T.arm.isin([a, b])].groupby(['batch', 'net']):
        A_ = X[X.arm == a].set_index('pair'); B_ = X[X.arm == b].set_index('pair'); k = A_.index.intersection(B_.index)
        if len(k) < 3: continue
        D = pd.DataFrame({'dpsnr': A_.loc[k, 'auc_psnr'] - B_.loc[k, 'auc_psnr'], 'dlogA_meas': np.log(A_.loc[k, 'drawn_area_Ms'] / B_.loc[k, 'drawn_area_Ms']),
                          'dlogA_pred': np.log(A_.loc[k, 'A_pred'].clip(lower=1) / B_.loc[k, 'A_pred'].clip(lower=1)), 'cond': A_.loc[k, 'scene'] + '/' + A_.loc[k, 'trace']})
        for nm in ABL: D['abl_' + nm] = np.log(A_.loc[k, 'A_' + nm].clip(lower=1) / B_.loc[k, 'A_' + nm].clip(lower=1))
        cm = D.groupby('cond')[[c_ for c_ in D.columns if c_ != 'cond']].median()
        cells.append(dict(contrast=f'{a} - {b}', family=fam, batch=batch, net=net, n_cond=len(cm), n_pairs=len(k), dpsnr_med=cm.dpsnr.median(), dpsnr_pos=int((cm.dpsnr > 0).sum()),
                          dlogA_meas=cm.dlogA_meas.median(), dlogA_pred=cm.dlogA_pred.median(), **{'abl_' + nm: cm['abl_' + nm].median() for nm in ABL}))
CE = pd.DataFrame(cells); CE.to_csv(f'{G}/CELL_PREDICTIONS.csv', index=False)
P(CE[[c_ for c_ in CE.columns if not c_.startswith('abl_')]].round(3).to_string())
sg = np.sign(CE.dlogA_pred) == np.sign(CE.dpsnr_med); big = CE.dpsnr_med.abs() > 0.3
P(f' cells {len(CE)}: Spearman(dlogA_pred, dPSNR) = {stats.spearmanr(CE.dlogA_pred, CE.dpsnr_med)[0]:.3f}; Spearman(dlogA_pred, dlogA_meas) = {stats.spearmanr(CE.dlogA_pred, CE.dlogA_meas)[0]:.3f}; Spearman(dlogA_meas, dPSNR) = {stats.spearmanr(CE.dlogA_meas, CE.dpsnr_med)[0]:.3f}')
P(f' sign agreement pred vs dPSNR: {sg.sum()}/{len(CE)} all cells; {(sg & big).sum()}/{big.sum()} cells with |dPSNR|>0.3 dB')
unit = CE.family.str.contains('unit') & ~CE.family.str.startswith('full')
P(f' unit-refinement cells only (transfer/commit/decode/asset, n={unit.sum()}): Spearman {stats.spearmanr(CE.dlogA_pred[unit], CE.dpsnr_med[unit])[0]:.3f}; sign {(sg & unit).sum()}/{unit.sum()}')
fu = CE.family.str.startswith('full')
P(f' full-system cells (AC4.1-OD, n={fu.sum()}): Spearman {stats.spearmanr(CE.dlogA_pred[fu], CE.dpsnr_med[fu])[0]:.3f}; sign {(sg & fu).sum()}/{fu.sum()}')
P(' term ablation of the outcome model (same cells):')
for nm in ABL:
    v = CE['abl_' + nm]; P(f'   {nm:32s} Spearman {stats.spearmanr(v, CE.dpsnr_med)[0]:.3f}  sign {(np.sign(v) == np.sign(CE.dpsnr_med)).sum()}/{len(CE)}')
P(' sign misses:'); P(CE[~sg][['contrast', 'batch', 'net', 'dpsnr_med', 'dlogA_pred', 'dlogA_meas']].round(3).to_string())
T[['batch', 'id', 'arm', 'cls', 'net', 'scene', 'beta', 'rs_pred', 't0_pred', 'A_pred', 'drawn_area_Ms', 'auc_psnr']].to_csv(f'{G}/MODEL_PREDICTIONS.csv', index=False)

# ------------------------------------------------------------------ S9 crossover predictions for refining a unit
P('\n== S9 closed-form crossover: refining the commit/decode unit from S_c to S_m pays iff n(S_c - S_m)/(2B) > dW_proc ==')
u = T[(T.batch == 'u1b')]
dWp = u[u.arm == 'rac4-od-noenh'].W_proc_ms.median() - u[u.arm == 'od'].W_proc_ms.median()
Sc = u[u.arm == 'od'].unit_bytes_med.median(); Sm = u[u.arm == 'rac4-od-noenh'].unit_bytes_med.median(); nb = u[u.arm == 'od'].n_body_mean.median()
P(f' (a) RAC4-staged vs native (unit 1.14 MB vs 1.37 MB: decode unit differs, commit unit similar): dW_proc(H20) = {dWp:.0f} ms [MEASURED]')
dWa = u[u.arm == 'ac4'].W_proc_ms.median() - u[u.arm == 'od'].W_proc_ms.median(); Sa = u[u.arm == 'ac4'].unit_bytes_med.median()
Bstar = nb * (Sc - Sa) / 1e3 / (2 * dWa) * 8
P(f' (b) sub-block commit (AC4.1) vs native chunk commit: S_c={Sc / 1e6:.2f} MB, S_m={Sa / 1e3:.0f} kB, n={nb:.2f}, dW_proc(H20)={dWa:.0f} ms [MEASURED]')
P(f'     => predicted delay crossover B* = n(S_c-S_m)/(2 dW_proc) = {Bstar:.0f} Mbps (if dW_proc stayed at its H20 value) [PRED]')
P(' measured byte-to-commit delay decomposition (arm minus OD; trial medians) and paired dPSNR (condition median):')
for a_ in ('ac4', 'rac4-od-noenh', 'rac4-od'):
    for batch, net in (('b4', 'H5'), ('u1b', 'H20'), ('iv', 'IVM'), ('bw', 'B30'), ('bw', 'B50'), ('bw', 'B80'), ('u3', 'WANS'), ('u0', 'N0')):
        x = T[(T.batch == batch) & (T.net == net)]; wa = x[x.arm == a_][['W_intra_ms', 'W_proc_ms']].median(); wo = x[x.arm == 'od'][['W_intra_ms', 'W_proc_ms']].median()
        cc = CE[(CE.contrast == f'{a_} - od') & (CE.batch == batch) & (CE.net == net)]
        if wa.isna().all() or not len(cc): continue
        pred_i = (x[x.arm == a_].unit_bytes_med.median() * x[x.arm == a_].n_body_mean.median() - x[x.arm == 'od'].unit_bytes_med.median() * x[x.arm == 'od'].n_body_mean.median()) / 1e3 / (2 * x.Bk.median()) if net != 'N0' else 0.0
        P(f'   {a_:14s} {net:5s} dW_intra meas {wa.W_intra_ms - wo.W_intra_ms:+6.0f} (pred {pred_i:+6.0f})  dW_proc {wa.W_proc_ms - wo.W_proc_ms:+6.0f}  total {wa.sum() - wo.sum():+6.0f} ms   dPSNR {cc.dpsnr_med.iloc[0]:+.2f} dB')
open(f'{G}/MODEL_RESULTS.txt', 'w').write('\n'.join(OUT) + '\n')

# ------------------------------------------------------------------ figure
import matplotlib; matplotlib.use('pdf'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.size': 7.5, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#52514e', 'axes.labelcolor': '#0b0b0b',
                     'xtick.color': '#52514e', 'ytick.color': '#52514e', 'axes.grid': True, 'grid.color': '#e4e3df', 'grid.linewidth': 0.5, 'pdf.fonttype': 42})
C1, C2, C3, NEU = '#2a78d6', '#eb6834', '#1baf7a', '#7a7974'
fig, ax = plt.subplots(2, 2, figsize=(7.0, 5.0), constrained_layout=True); ax = ax.ravel()
a = ax[0]; s2 = S2
for k, col, mk, lab in (('native', C2, 'o', 'chunk commit (native)'), ('staged', C3, 's', 'chunk commit (RAC4)'), ('prefix', C1, '^', 'sub-block commit')):
    x = s2[s2.arm.map(cls) == k]; a.scatter(x.Wi_pred, x.W_intra_ms, s=8, c=col, marker=mk, lw=0.3, edgecolors='white', label=lab)
a.plot([3, 5000], [3, 5000], color=NEU, lw=1, ls='--'); a.set_xscale('log'); a.set_yscale('log'); a.set_xlabel('predicted $nS_m/2B$ (ms)'); a.set_ylabel('measured $W_{intra}$ (ms)')
a.set_title('(a) granularity wait (fluid PS check)', fontsize=7.5, loc='left'); a.legend(frameon=False, fontsize=6, loc='lower right', handletextpad=0.2)
a = ax[1]; ch = CH[CH.batch != 'u1b'].sample(min(4000, (CH.batch != 'u1b').sum()), random_state=1)
for k, col, mk, lab in (('first', C1, '^', 'first sub-block'), ('native', C2, 'o', 'whole chunk, native'), ('staged', C3, 's', 'whole chunk, RAC4')):
    x = ch[ch.model.str.contains(k)]; a.scatter(x.Lp, x.L, s=4, c=col, marker=mk, lw=0, alpha=0.5, label=lab)
a.plot([50, 20000], [50, 20000], color=NEU, lw=1, ls='--'); a.set_xscale('log'); a.set_yscale('log'); a.set_xlabel('predicted $R(1+\\nu)+S/b+c$ (ms)'); a.set_ylabel('measured request$\\to$commit (ms)')
a.set_title('(b) per-chunk latency (held-out)', fontsize=7.5, loc='left'); a.legend(frameon=False, fontsize=6, loc='upper left', handletextpad=0.2, markerscale=2)
a = ax[2]
for arm, col, mk in (('od', C2, 'o'), ('od16k-ns', C3, 's'), ('ac4', C1, '^')):
    x = m[m.arm == arm].groupby(['batch', 'net'])[['U_pred', 'util_3_10']].median(); a.scatter(x.U_pred, x.util_3_10.clip(upper=1.0), s=14, c=col, marker=mk, lw=0.4, edgecolors='white', label=arm)
a.plot([0.5, 1], [0.5, 1], color=NEU, lw=1, ls='--'); a.set_xlim(0.55, 1.02); a.set_ylim(0.55, 1.02); a.set_xlabel('predicted utilisation (MVA)'); a.set_ylabel('measured utilisation 3-10 s')
a.set_title('(c) per-request overhead', fontsize=7.5, loc='left'); a.legend(frameon=False, fontsize=6, loc='upper left', handletextpad=0.2)
a = ax[3]
fam = CE.family.map(lambda f: 'transfer' if f.startswith('transfer') else ('commit/decode unit' if ('unit' in f and 'asset' not in f) or f.startswith('decode') else ('asset+decode' if 'asset' in f else 'scheduler / full')))
for f_, col, mk in (('transfer', C3, 's'), ('commit/decode unit', C1, '^'), ('asset+decode', C2, 'o'), ('scheduler / full', NEU, 'D')):
    x = CE[fam == f_]; a.scatter(x.dlogA_pred, x.dpsnr_med, s=14, c=col, marker=mk, lw=0.4, edgecolors='white', label=f_)
a.axhline(0, color=NEU, lw=0.6); a.axvline(0, color=NEU, lw=0.6); a.set_xlabel('predicted $\\Delta\\log A$ (drawable-splat area, 0.5-10 s)'); a.set_ylabel('measured $\\Delta$ time-avg PSNR (dB)')
a.set_title('(d) outcome: contrast x network cells', fontsize=7.5, loc='left'); a.legend(frameon=False, fontsize=6, loc='lower right', handletextpad=0.2)
fig.savefig(f'{G}/model_vs_measured.pdf')
print('figure written')
