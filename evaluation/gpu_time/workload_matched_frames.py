"""Workload-matched frame interval (offline, existing formal batch bw + u1b + nets N0). For each trial, frames are binned by active splats
(0.25M bins); per trial and bin the p95 frame interval is computed (>=30 frames); then per (scene, net, rep, bin) arms are paired.
Descriptive: frames within a trial are not independent; the unit of summary is the trial-bin."""
import json, glob, os, collections, csv, sys
import numpy as np
OUT = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/gputime/WORKLOAD_MATCHED_FRAMES.csv'
rows = []; S = collections.defaultdict(dict)
for batch in ('bw', 'u1b'):
    for f in glob.glob(f'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/runs/{batch}/*/R.json'):
        d = json.load(open(os.path.dirname(f) + '/DONE.json'))
        if d['arm'] not in ('od', 'rac4-od-noenh', 'ac4') or d.get('error'): continue
        F = json.load(open(f))['frames']; a = np.array([x[3] for x in F if x[0] > 0]); dt = np.array([x[1] for x in F if x[0] > 0]); cap = np.array([x[8] for x in F if x[0] > 0])
        m = cap == 0; a, dt = a[m], dt[m]; b = (a // 250000).astype(int)
        for k in np.unique(b):
            s = dt[b == k]
            if len(s) >= 30: S[(batch, d['scene'], d['trace'], d['net'], d['rep'], int(k))][d['arm']] = (float(np.percentile(s, 95)), float(np.percentile(s, 50)), len(s))
for key, v in S.items():
    for x, y in (('ac4', 'od'), ('rac4-od-noenh', 'od'), ('ac4', 'rac4-od-noenh')):
        if x in v and y in v:
            rows.append(dict(batch=key[0], scene=key[1], trace=key[2], net=key[3], rep=key[4], active_bin_M=key[5] * 0.25, contrast=f'{x}-{y}', d_p95=v[x][0] - v[y][0], d_p50=v[x][1] - v[y][1], n_frames_a=v[x][2], n_frames_b=v[y][2]))
w = csv.DictWriter(open(OUT, 'w', newline=''), list(rows[0].keys())); w.writeheader(); [w.writerow(r) for r in rows]
for net in ('H20', 'B30', 'B50', 'B80'):
    for c in ('ac4-od', 'rac4-od-noenh-od', 'ac4-rac4-od-noenh'):
        R = [r for r in rows if r['net'] == net and r['contrast'] == c]
        if R:
            d = np.array([r['d_p95'] for r in R]); d5 = np.array([r['d_p50'] for r in R])
            print(net, c, 'trial-bins', len(R), 'matched d_p95 median %.2f IQR [%.2f, %.2f] | d_p50 %.2f' % (np.median(d), *np.percentile(d, [25, 75]), np.median(d5)))
