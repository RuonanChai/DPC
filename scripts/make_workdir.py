"""Create a runnable working directory from this repository.

The experiment and analysis scripts were written for the layout of the research directory on the measurement host and
keep its absolute paths (many of them are pinned by SHA-256 in the preregistrations, so they are published unchanged).
This script copies every file listed in scripts/layout.tsv to its original location under <workdir>, rewrites the
absolute paths of the original machine to <workdir>, and links the Node dependencies installed by `npm ci`.
Runs on Linux, macOS or WSL (POSIX paths).

usage: python3 scripts/make_workdir.py <new workdir> [--assets <dir with the four .rad scenes>]"""
import os, shutil, sys

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.abspath(sys.argv[1])
ASSETS = os.path.abspath(sys.argv[sys.argv.index('--assets') + 1]) if '--assets' in sys.argv else os.path.join(W, 'assets', 'native')
if os.path.exists(W): sys.exit(f'{W} exists; choose a new directory')

n_files = 0
for line in open(os.path.join(SRC, 'scripts', 'layout.tsv'), encoding='utf-8'):
    if line.startswith('#') or not line.strip(): continue
    pub, orig = line.rstrip('\n').split('\t')
    dst = os.path.join(W, orig); os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(os.path.join(SRC, pub), dst); n_files += 1

R = '/home/ruonanchai/research/DLS'
MAP = [  # longest first
    (f'{R}/spark-main/paper_materials/', ASSETS + '/'), (f'{R}/spark-main/examples/streaming-lod/', ASSETS + '/'),
    (f'{R}/spark-main/dist/spark.module.js', f'{W}/vendor/spark/dist/spark.module.js'),
    (f'{R}/DLS_V4/AUTO_20261125/venv/bin/python', os.environ.get('PYTHON_STATS', 'python3')),
    (f'{R}/DLS_V5/LAPTOP_BUNDLE_20261127', f'{W}/portable'), (f'{R}/DLS_V5/ATLAS_20261125', W),
    (f'{R}/DLS_V4/AUTO_20261125/work', f'{W}/external/work'),
    (f'{R}/DLS_V4/AUTO_20261125/logs', f'{W}/logs'), (f'{R}/PHYSICAL_EXECUTOR.lock', f'{W}/PHYSICAL_EXECUTOR.lock'),
    ('../../../DLS_V4/AUTO_20261125/work/', '../external/work/'),
]
n = 0
for root, _, files in os.walk(W):
    for f in files:
        if not f.endswith(('.py', '.mjs', '.js', '.sh', '.json', '.html')) or root.startswith(os.path.join(W, 'vendor')): continue
        p = os.path.join(root, f); s = open(p, encoding='utf-8').read(); t = s
        for a, b in MAP: t = t.replace(a, b)
        if t != s: open(p, 'w', encoding='utf-8').write(t); n += 1
for d in ('logs', 'runs'): os.makedirs(os.path.join(W, d), exist_ok=True)

# Node dependencies: the runners load Playwright from the working directory and serve three.js from
# external/work/spark-main/node_modules/three/build.
nm = os.path.join(SRC, 'node_modules')
if os.path.isdir(os.path.join(nm, 'playwright')) and os.path.isdir(os.path.join(nm, 'three')):
    os.symlink(nm, os.path.join(W, 'node_modules'), target_is_directory=True)
    os.makedirs(os.path.join(W, 'external', 'work', 'spark-main'), exist_ok=True)
    os.symlink(os.path.join('..', '..', '..', 'node_modules'), os.path.join(W, 'external', 'work', 'spark-main', 'node_modules'), target_is_directory=True)
    note = f'node_modules linked to {nm}'
else:
    note = 'Node dependencies missing: run `npm ci` in the repository first (needed for browser runs only)'
print(f'working directory {W}: {n_files} files, paths rewritten in {n}; scenes expected in {ASSETS}; {note}')
