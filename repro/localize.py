"""Create a runnable working copy of this repository.
The scripts keep the absolute paths of the machine on which the experiments ran (they are covered by the preregistered hashes).
This copies the repository to <workdir> and rewrites those paths to locations inside <workdir>.
usage: python3 repro/localize.py <workdir> [--assets <dir with the four .rad files>]"""
import os, shutil, sys
SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.abspath(sys.argv[1]); ASSETS = os.path.abspath(sys.argv[sys.argv.index('--assets') + 1]) if '--assets' in sys.argv else os.path.join(W, 'assets', 'native')
if os.path.exists(W): sys.exit(f'{W} exists; choose a new directory')
shutil.copytree(SRC, W, ignore=shutil.ignore_patterns('.git'))
R = '/home/ruonanchai/research/DLS'
MAP = [  # longest first
    (f'{R}/spark-main/paper_materials/', ASSETS + '/'), (f'{R}/spark-main/examples/streaming-lod/', ASSETS + '/'),
    (f'{R}/spark-main/dist/spark.module.js', f'{W}/vendor/spark/dist/spark.module.js'),
    (f'{R}/DLS_V5/ATLAS_20261125', W), (f'{R}/DLS_V4/AUTO_20261125/work', f'{W}/external/work'),
    (f'{R}/DLS_V4/AUTO_20261125/logs', f'{W}/logs'), (f'{R}/PHYSICAL_EXECUTOR.lock', f'{W}/PHYSICAL_EXECUTOR.lock'),
    ('../../../DLS_V4/AUTO_20261125/work/', '../external/work/'),
]
n = 0
for root, _, files in os.walk(W):
    for f in files:
        if not f.endswith(('.py', '.mjs', '.js', '.sh', '.json', '.html')) or 'vendor' in root: continue
        p = os.path.join(root, f); s = open(p, encoding='utf-8').read(); t = s
        for a, b in MAP: t = t.replace(a, b)
        if t != s: open(p, 'w', encoding='utf-8').write(t); n += 1
os.makedirs(f'{W}/logs', exist_ok=True)
print(f'working copy {W}: rewrote paths in {n} files; assets expected in {ASSETS}')
