"""Shared helpers for the laptop (second-client) analysis. Read-only on inputs."""
import json, os, glob, csv, collections, hashlib, numpy as np
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
H = E + 'laptop_handoff/'
WORK = H + 'work/'            # extracted + normalized root (runs/<batch>/<trial>)
OUT = E + 'results/laptop/'
FROZEN = {'od': '5e273c4ef22fea45e91b289d1afd989b25ed61efee96623c0be7f0ea32fd4515', 'ac4': 'd61af34e', 'rac4-od-noenh': 'd61af34e', 'od-opt': 'f3bbbe3a'}
def sha(f):
    h = hashlib.sha256()
    with open(f, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def trial_dirs(root):
    return sorted(os.path.dirname(p) for p in glob.glob(root + 'runs/*/*/DONE.json'))
def cond_summary(vals_by_cond, minc=6):
    """vals_by_cond: {cond: [pair values]} -> condition medians, overall median, range, favorable count; CI only if >= minc conditions"""
    cm = {k: float(np.median(v)) for k, v in vals_by_cond.items() if len(v)}
    xs = np.array(list(cm.values()))
    out = dict(n_cond=len(xs), median=float(np.median(xs)) if len(xs) else np.nan, lo=float(xs.min()) if len(xs) else np.nan, hi=float(xs.max()) if len(xs) else np.nan,
               favorable=f'{int((xs > 0).sum())}/{len(xs)}', per_condition=cm, ci=None)
    if len(xs) >= minc:
        rng = np.random.default_rng(20261125); V = [np.array(v) for v in vals_by_cond.values()]; bt = []
        for _ in range(4000):
            pick = rng.integers(len(V), size=len(V)); bt.append(np.median([np.median(rng.choice(V[i], size=len(V[i]))) for i in pick]))
        out['ci'] = [float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))]
    return out
