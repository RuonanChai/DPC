"""Descriptive heterogeneity of the gain of DPC over Spark-OD across conditions (no new trials).
Batches: u1b (16 main conditions, 150 ms / 20 Mb/s) and iv (24 held-out conditions). Condition = (scene, trace, net).
Outcome: condition median of paired differences in time-averaged PSNR (results/PAIRS_<batch>_od_vs_ac4.csv, d_auc_psnr).
Covariates (condition medians over the OD or DPC trials, from audits/G_model/TRIAL_MEASURES.csv and the trial tables):
  od_stranded_frac_2000  share of received payload in chunks whose last byte has not arrived, at 2 s, under OD
  od_first_child_s       time of the first child-chunk request under OD
  d_first_child_s        DPC minus OD, first child request
  d_first_visible_s      DPC minus OD, first visible frame (fv_ms, scored table)
  n_chunks               chunks in the scene's asset (audits/G_model/ASSET_STRUCT.json)
Reports the range of the gain, per-scene and per-trajectory medians, and Spearman rank correlations with their two-sided
permutation p-values (10,000 permutations, seed 20261201). All covariates are reported, whatever their sign or strength.
Output: results/HETEROGENEITY.csv (per condition) and results/HETEROGENEITY_SUMMARY.txt."""
import csv, json, collections, statistics as st, random
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
TM = list(csv.DictReader(open(E + 'audits/G_model/TRIAL_MEASURES.csv')))
AS = json.load(open(E + 'audits/G_model/ASSET_STRUCT.json'))
def nch(scene):
    v = AS.get(scene) or next((x for k, x in AS.items() if scene in k), None)
    if isinstance(v, dict):
        for k in ('n_chunks', 'chunks', 'nchunks'):
            if k in v: return v[k] if isinstance(v[k], (int, float)) else len(v[k])
    return float('nan')
def f(x):
    try: return float(x)
    except Exception: return float('nan')
def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[o[j + 1]] == v[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2
        i = j + 1
    return r
def spearman(x, y):
    p = [(a, b) for a, b in zip(x, y) if a == a and b == b]
    if len(p) < 5: return float('nan'), float('nan'), len(p)
    rx, ry = rank([a for a, _ in p]), rank([b for _, b in p])
    def corr(a, b):
        ma, mb = st.mean(a), st.mean(b); num = sum((u - ma) * (w - mb) for u, w in zip(a, b))
        den = (sum((u - ma) ** 2 for u in a) * sum((w - mb) ** 2 for w in b)) ** 0.5
        return num / den if den else float('nan')
    r0 = corr(rx, ry); rng = random.Random(20261201); cnt = 0
    for _ in range(10000):
        sh = ry[:]; rng.shuffle(sh); cnt += abs(corr(rx, sh)) >= abs(r0) - 1e-12
    return r0, (cnt + 1) / 10001, len(p)
out, lines = [], []
for batch in ('u1b', 'iv'):
    G = collections.defaultdict(list)
    for r in csv.DictReader(open(f'{E}results/PAIRS_{batch}_od_vs_ac4.csv')): G[(r['scene'], r['trace'], r['net'])].append((f(r['d_auc_psnr']), f(r.get('d_fv_ms', 'nan'))))
    M = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in TM:
        if r['batch'] == batch and r['arm'] in ('od', 'ac4'): M[(r['scene'], r['trace'], r['net'])][r['arm']].append(r)
    for k, v in sorted(G.items()):
        od, ac = M[k]['od'], M[k]['ac4']
        med = lambda rows, c: st.median([f(x[c]) for x in rows if f(x[c]) == f(x[c])]) if any(f(x[c]) == f(x[c]) for x in rows) else float('nan')
        row = dict(batch=batch, scene=k[0], trace=k[1], net=k[2], gain_db=round(st.median([a for a, _ in v]), 3),
                   od_stranded_frac_2000=round(med(od, 'stranded_frac_2000'), 3), od_first_child_s=round(med(od, 't_first_child_req') / 1000, 3),
                   d_first_child_s=round((med(ac, 't_first_child_req') - med(od, 't_first_child_req')) / 1000, 3),
                   d_first_visible_s=round(st.median([b for _, b in v if b == b]) / 1000, 3) if any(b == b for _, b in v) else float('nan'),
                   n_chunks=nch(k[0]))
        out.append(row)
    R = [x for x in out if x['batch'] == batch]; g = [x['gain_db'] for x in R]
    lines.append(f'== {batch}: {len(R)} conditions; gain range {min(g):.2f} to {max(g):.2f} dB, median {st.median(g):.2f}')
    for key in ('scene', 'trace'):
        D = collections.defaultdict(list)
        for x in R: D[x[key]].append(x['gain_db'])
        lines.append(f'   by {key}: ' + ', '.join(f'{a} {st.median(b):.2f} (n={len(b)})' for a, b in sorted(D.items())))
    for c in ('od_stranded_frac_2000', 'od_first_child_s', 'd_first_child_s', 'd_first_visible_s', 'n_chunks'):
        r0, p, n = spearman([x[c] for x in R], g)
        lines.append(f'   Spearman gain vs {c:22s} rho {r0:+.2f}  p {p:.3f}  n {n}')
with open(E + 'results/HETEROGENEITY.csv', 'w', newline='') as fo:
    w = csv.DictWriter(fo, list(out[0])); w.writeheader(); w.writerows(out)
open(E + 'results/HETEROGENEITY_SUMMARY.txt', 'w').write('\n'.join(lines) + '\n'); print('\n'.join(lines))
