"""Create a runnable working copy of this repository.
The scripts keep the absolute paths of the machine on which the experiments ran (they are covered by the preregistered hashes).
This copies the repository to <workdir> and rewrites those paths to locations inside <workdir>.
usage: python3 repro/localize.py <workdir> [--assets <dir with the four .rad files>]"""
import os, re, shutil, sys
SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.abspath(sys.argv[1]); ASSETS = os.path.abspath(sys.argv[sys.argv.index('--assets') + 1]) if '--assets' in sys.argv else os.path.join(W, 'assets', 'native')
if os.path.exists(W): sys.exit(f'{W} exists; choose a new directory')
shutil.copytree(SRC, W, ignore=shutil.ignore_patterns('.git', 'node_modules'))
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
# The repository groups some files differently from the research directory; scripts still name the original locations.
RENAME = [('TMM_EVIDENCE_REBUILD_20261130', 'supplementary/evidence_rebuild'),
          ('TMM_R14_FINAL_CORRECTIONS_20261201', 'supplementary/r14_corrections'),
          ('TMM_R15_AUTHOR_MERGE_20261202', 'supplementary/r15_merge'),
          ('TMM_R16_EDITORIAL_20261202', 'supplementary/r16'), ('TMM_OOI_BYTES_20261208', 'supplementary/equal_bytes')]
LEDGERS = ('MASTER_ALL_TRIALS', 'EXPERIMENT_TERMINAL_STATE', 'ABSOLUTE_DELTA_ALL_BASELINES', 'ABLATION', 'CONDITION_LEVEL_RESULTS',
           'REAL_NETWORK_ARM_SUMMARY', 'REAL_NETWORK_PAIRS', 'FIGURE_LAYOUT_AUDIT', 'FINAL_CLAIM_EVIDENCE_MATRIX')  # now in results/
LEDGER_RE = re.compile(r'''(['"\s]/?|%s/)(%s)\.csv''' % (re.escape(W), '|'.join(LEDGERS)))
QUEUE_RE = re.compile(r'''(['"\s=]|^)(\./)?(queue_\w+\.jsonl|run_(?:bg|cpu|gt|opt|eth)\w*\.sh)''', re.M)  # campaigns/ and queues/ only
n = 0
for root, _, files in os.walk(W):
    if 'node_modules' in root: continue
    for f in files:
        if not f.endswith(('.py', '.mjs', '.js', '.sh', '.json', '.html')) or 'vendor' in root: continue
        p = os.path.join(root, f); s = open(p, encoding='utf-8').read(); t = s
        for a, b in MAP: t = t.replace(a, b)
        for a, b in RENAME: t = t.replace(a, b)
        t = LEDGER_RE.sub(lambda m: f'{m.group(1)}results/{m.group(2)}.csv', t)
        rel = os.path.relpath(p, W).replace(os.sep, '/')
        if rel.startswith(('campaigns/', 'queues/')):
            t = QUEUE_RE.sub(lambda m: m.group(1) + ('queues/' if m.group(3).startswith('queue_') else 'campaigns/') + m.group(3), t)
        if t != s: open(p, 'w', encoding='utf-8').write(t); n += 1
os.makedirs(f'{W}/logs', exist_ok=True)
# Node dependencies are not copied: link the clone's node_modules (installed by `npm ci`) and the location from which the
# main-host runners serve three.js (external/work/spark-main/node_modules), as scripts/setup_node_deps.mjs does in the clone.
nm = os.path.join(SRC, 'node_modules')
if os.path.isdir(os.path.join(nm, 'playwright')) and os.path.isdir(os.path.join(nm, 'three')):
    os.symlink(nm, os.path.join(W, 'node_modules'), target_is_directory=True)
    os.symlink(os.path.join('..', '..', '..', 'node_modules'), os.path.join(W, 'external', 'work', 'spark-main', 'node_modules'), target_is_directory=True)
    node_note = f'node_modules linked to {nm}'
else:
    node_note = f'node_modules not installed in {SRC}: run `npm ci && node scripts/setup_node_deps.mjs` in {W} before any browser run'
print(f'working copy {W}: rewrote paths in {n} files; assets expected in {ASSETS}; {node_note}')
