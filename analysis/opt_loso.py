"""Per-scene gain of DPC over the optimized on-demand baseline and leave-one-scene-out medians (batch opt, auc_psnr)."""
import csv, collections, numpy as np, json
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
T = [r for r in csv.DictReader(open(E + 'results/opt_TRIALS.csv')) if r['valid'] == 'True']
P = collections.defaultdict(dict)
for r in T: P[(r['scene'], r['trace'])][r['arm']] = float(r['auc_psnr'])
d = {k: v['ac4'] - v['od-opt'] for k, v in P.items()}
scenes = sorted({k[0] for k in d}); out = {'per_scene_median': {}, 'loso_median': {}}
for s in scenes:
    out['per_scene_median'][s] = round(float(np.median([v for k, v in d.items() if k[0] == s])), 3)
    out['loso_median'][s] = round(float(np.median([v for k, v in d.items() if k[0] != s])), 3)
out['all'] = round(float(np.median(list(d.values()))), 3)
print(json.dumps(out, indent=1)); json.dump(out, open(E + 'results/OPT_LOSO.json', 'w'), indent=1)
