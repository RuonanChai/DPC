"""Stage 1: verify and normalize the laptop hand-off (read-only on the hand-off; writes laptop_handoff/work and results/laptop).
Checks: file SHA-256 vs any manifest, ZIP integrity, extraction, trial discovery, campaign ledger vs frozen queues, module SHA per trial,
prereg SHA, asset SHA (SETUP_CHECK.json), environment (platform, GPU string, Chrome), QC observation coverage and violations."""
import os, sys, json, glob, csv, zipfile, collections, re, shutil
sys.path.insert(0, os.path.dirname(__file__)); from lap_common import *
B = '/home/ruonanchai/research/DLS/DLS_V5/LAPTOP_BUNDLE_20261127/'
os.makedirs(OUT, exist_ok=True); os.makedirs(WORK + 'extract', exist_ok=True); os.makedirs(WORK + 'runs', exist_ok=True); os.makedirs(WORK + 'results', exist_ok=True)
A = dict(files=[], zips=[], manifest_check=[], issues=[])
files = sorted(p for p in glob.glob(H + '**', recursive=True) if os.path.isfile(p) and '/work/' not in p)
for p in files: A['files'].append(dict(path=os.path.relpath(p, H), bytes=os.path.getsize(p), sha256=sha(p)))
# manifests: any line "<sha256>  <name>" or "<name> <size> <sha256>"
man = {}
for p in files:
    if re.search(r'(sha256|SHA256|MANIFEST|HANDOFF_READY|READY_FOR_ANALYSIS)', os.path.basename(p)) and os.path.getsize(p) < 2e6:
        for line in open(p, errors='replace'):
            m = re.findall(r'\b[0-9a-f]{64}\b', line); n = re.findall(r'[\w.\-()]+\.(?:zip|json|csv|md|txt|tar|gz)', line)
            if m and n: man[os.path.basename(n[0])] = m[0]
for f in A['files']:
    b = os.path.basename(f['path'])
    if b in man: A['manifest_check'].append(dict(file=b, expected=man[b], actual=f['sha256'], ok=man[b] == f['sha256']))
for p in files:
    if p.endswith('.zip'):
        try:
            z = zipfile.ZipFile(p); bad = z.testzip(); dst = WORK + 'extract/' + os.path.basename(p)[:-4] + '/'
            if bad is None and not os.path.exists(dst + '.done'):
                z.extractall(dst); open(dst + '.done', 'w').write('ok')
            A['zips'].append(dict(zip=os.path.basename(p), entries=len(z.namelist()), testzip_ok=bad is None))
        except Exception as e: A['zips'].append(dict(zip=os.path.basename(p), error=str(e))); A['issues'].append(f'zip {p}: {e}')
# trial discovery across extracted trees and raw folders; frames (.rgba) may come from a separate zip -> merge by trial id
cands = collections.defaultdict(list)
for root in [WORK + 'extract/', H]:
    for dj in glob.glob(root + '**/DONE.json', recursive=True):
        if '/work/runs/' in dj: continue
        d = os.path.dirname(dj); cands[(os.path.basename(os.path.dirname(d)), os.path.basename(d))].append(d)
rgba = collections.defaultdict(list)
for f in glob.glob(WORK + 'extract/**/*.rgba', recursive=True): rgba[(os.path.basename(os.path.dirname(os.path.dirname(f))), os.path.basename(os.path.dirname(f)))].append(f)
for (batch, tid), ds in cands.items():
    dst = WORK + f'runs/{batch}/{tid}'
    if os.path.exists(dst): continue
    os.makedirs(dst); src = ds[0]
    for f in os.listdir(src): os.symlink(os.path.join(src, f), os.path.join(dst, f))
    for f in rgba.get((batch, tid), []):
        if not os.path.exists(os.path.join(dst, os.path.basename(f))): os.symlink(f, os.path.join(dst, os.path.basename(f)))
# ledger vs frozen queues
P = json.load(open(B + 'prereg/PREREG_LAPTOP.json')); exp = {}
for q, batch in (('queue_lrefs.jsonl', 'refs'), ('queue_lcanary.jsonl', 'lcanary'), ('queue_lmain.jsonl', 'lmain'), ('queue_lcos.jsonl', 'lcos')):
    for l in open(B + 'queues/' + q): t = json.loads(l); exp[(batch, t['id'])] = t
L = []
for (batch, tid), t in exp.items():
    d = WORK + f'runs/{batch}/{tid}'; row = dict(batch=batch, id=tid, arm=t['arm'], scene=t['scene'], trace=t['trace'], net=t['net'], rep=t.get('rep'), status='MISSING')
    if os.path.exists(d + '/DONE.json'):
        D = json.load(open(d + '/DONE.json')); row['status'] = 'ERROR' if D.get('error') else 'DONE'; row['error'] = (D.get('error') or '')[:200]
        row['module_sha'] = D.get('module_sha', ''); want = FROZEN[t['arm']]; row['module_ok'] = bool(row['module_sha']) and row['module_sha'].startswith(want)
        row['mod_sha_queue_ok'] = (t.get('mod_sha') in (None, row['module_sha']))
        row['platform'] = D.get('platform'); row['cos'] = D.get('cos'); row['throttle'] = json.dumps(D.get('throttle'))
        row['n_rgba'] = len(glob.glob(d + '/*.rgba'))
        try:
            R = json.load(open(d + '/R.json')); row['gpu'] = R.get('gpu'); row['n_frames'] = len(R.get('frames') or []); o = R.get('obs')
            row['qc_obs'] = 'present' if o else ('absent' if t.get('qc') else 'not_requested')
            if o: row.update(qc_checked=o.get('checked'), qc_violations=o.get('violations'), qc_errors=len(o.get('errors') or []), qc_idx_samples=len(o.get('idx') or []))
        except Exception as e: row['r_json_error'] = str(e)[:120]
    L.append(row)
extra = sorted(k for k in cands if k not in exp)
with open(OUT + 'LAPTOP_TRIAL_LEDGER.csv', 'w', newline='') as f:
    keys = sorted({k for r in L for k in r}); w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(L)
A['ledger'] = {b: dict(collections.Counter(r['status'] for r in L if r['batch'] == b)) for b in ('refs', 'lcanary', 'lmain', 'lcos')}
A['extra_trial_dirs'] = [f'{b}/{t}' for b, t in extra]
A['module_mismatch'] = [r['id'] for r in L if r['status'] == 'DONE' and not r.get('module_ok')]
A['qc'] = dict(requested=sum(1 for (b, t), q in exp.items() if q.get('qc')), present=sum(r.get('qc_obs') == 'present' for r in L), absent=[r['id'] for r in L if r.get('qc_obs') == 'absent'],
               violations=sum(r.get('qc_violations') or 0 for r in L), errors=sum(r.get('qc_errors') or 0 for r in L), checked=sum(r.get('qc_checked') or 0 for r in L))
A['gpu_strings'] = dict(collections.Counter(r.get('gpu') for r in L if r.get('gpu'))); A['platforms'] = dict(collections.Counter(r.get('platform') for r in L if r.get('platform')))
for p in glob.glob(WORK + 'extract/**/PREREG_LAPTOP.json', recursive=True) + glob.glob(H + '**/PREREG_LAPTOP.json', recursive=True):
    A.setdefault('prereg_copies', []).append(dict(path=os.path.relpath(p, E), sha256=sha(p), matches_thor=sha(p) == sha(B + 'prereg/PREREG_LAPTOP.json')))
for p in glob.glob(WORK + 'extract/**/SETUP_CHECK.json', recursive=True): A.setdefault('setup_checks', []).append(json.load(open(p)))
for p in glob.glob(WORK + 'extract/**/STATUS.md', recursive=True): A.setdefault('status_md', []).append(os.path.relpath(p, E))
json.dump(A, open(OUT + 'LAPTOP_INGEST_AUDIT.json', 'w'), indent=1, default=str)
print(json.dumps({k: A[k] for k in ('ledger', 'module_mismatch', 'qc', 'gpu_strings', 'platforms', 'extra_trial_dirs')}, indent=1, default=str)); print('zips', A['zips']); print('manifest', A['manifest_check'])
