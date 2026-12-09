"""Recompute headline numbers of the paper from the published trial tables, with the original analysis scripts.
usage: python3 repro/recompute_numbers.py <workdir created by scripts/make_workdir.py>"""
import json, os, re, subprocess, sys
W = os.path.abspath(sys.argv[1])
# (batch, base arm, test arm, paper value: median [95% CI] of time-averaged PSNR gain, dB, paper location)
EXPECT = [('u1b', 'od', 'ac4', (2.66, 2.29, 3.08), 'Abstract, Table I: DPC vs OD'),
          ('u1b', 'rac4-od-noenh', 'ac4', (1.77, 1.25, 2.07), 'Abstract, Table I: DPC vs PD-OD (preregistered)'),
          ('u1b', 'od', 'rac4-od-noenh', (1.07, 0.75, 1.47), 'V-B: PD-OD vs OD'),
          ('u1b', 'rac4-od', 'rac4-od-noenh', (0.21, 0.08, 0.37), 'V-B: cost of enhancement fetching (preregistered)'),
          ('opt', 'od-opt', 'ac4', (2.25, 2.06, 3.57), 'Abstract, V-B: DPC vs OD-Opt'),
          ('opt', 'od', 'od-opt', (0.27, -0.35, 0.59), 'V-B: OD-Opt vs OD'),
          ('opt', 'rac4-od-noenh', 'ac4', (1.67, 1.02, 2.08), 'V-B: same-asset increment, OPT campaign')]
# Held-out intervals and the [3,10] s window were reported from analysis/window_sensitivity.py (same estimator, its own bootstrap draw)
WIN = [('u1b', 'ac4-od', '[3,10] s', (1.72, 1.39, 1.92), 'Table I: [3,10] s window, DPC vs OD'),
       ('iv', 'ac4-od', '[0.5,10] s', (3.06, 2.60, 3.46), 'V-D: held-out, DPC vs OD'),
       ('iv', 'ac4-od', '[3,10] s', (1.77, None, None), 'V-D: held-out, first three seconds excluded'),
       ('iv', 'ac4-rac4-od', '[0.5,10] s', (2.19, 1.77, 2.67), 'V-D: held-out, DPC vs PD-OD+E')]
PY = os.environ.get('PYTHON_STATS', 'python3')  # window_sensitivity.py needs numpy >= 2.0 (np.trapezoid)
ok = True; rep = []
for b, base, test, (m, lo, hi), where in EXPECT:
    out = subprocess.run(['python3', 'analysis/pairs.py', b, base, test], cwd=W, capture_output=True, text=True, check=True).stdout
    g = re.search(r'^auc_psnr\s.*cross-cond median\s+(-?[\d.]+) CI\[(-?[\d.]+),(-?[\d.]+)\]', out, re.M)
    got = tuple(round(float(x), 2) for x in g.groups()); good = all(abs(a - e) <= 0.005 + 1e-9 for a, e in zip(got, (m, lo, hi)))
    ok &= good; rep.append(f"{'OK  ' if good else 'DIFF'} {b:4s} {test} - {base}: {got[0]:+.2f} [{got[1]:.2f}, {got[2]:.2f}]  paper {m:+.2f} [{lo:.2f}, {hi:.2f}]  ({where})")
import csv
subprocess.run([PY, 'analysis/window_sensitivity.py'], cwd=W, capture_output=True, text=True, check=True)
WS = {(r['batch'], r['contrast'], r['window']): r for r in csv.DictReader(open(os.path.join(W, 'results/WINDOW_SENSITIVITY.csv')))}
for b, c, win, exp, where in WIN:
    r = WS[(b, c, win)]; got = (round(float(r['median']), 2), round(float(r['ci_lo']), 2), round(float(r['ci_hi']), 2))
    good = all(e is None or abs(a - e) <= 0.005 + 1e-9 for a, e in zip(got, exp)); ok &= good
    rep.append(f"{'OK  ' if good else 'DIFF'} {b:4s} {c} {win}: {got[0]:+.2f} [{got[1]:.2f}, {got[2]:.2f}]  paper {exp[0]:+.2f}" + (f" [{exp[1]:.2f}, {exp[2]:.2f}]" if exp[1] is not None else '') + f"  ({where}; analysis/window_sensitivity.py)")
ref = json.load(open(os.path.join(W, 'results/laptop/TABLE_II_RECHECK.json')))
subprocess.run(['python3', 'analysis/laptop/lap_recheck.py'], cwd=W, capture_output=True, text=True, check=True)
new = json.load(open(os.path.join(W, 'results/laptop/TABLE_II_RECHECK.json')))
same = new == ref; ok &= same
rep.append(f"{'OK  ' if same else 'DIFF'} Table II: {len(new)} entries recomputed by analysis/laptop/lap_recheck.py, identical to the published TABLE_II_RECHECK.json: {same}")
print('\n'.join(rep)); sys.exit(0 if ok else 1)
