"""How DPC and the same-asset control (PD-OD, arm rac4-od-noenh) organize commits, from the frozen raw logs of campaign u1b
(150 ms / 20 Mb/s, 32 pairs). Descriptive only; no new trials.
Per trial, within [t0, t0 + 10 s]:
  splats_per_upload_frame_p95 / max : splats uploaded per distinct upload timestamp (R.O.up[*][4]), i.e. per rendered frame that
                                      carries uploads; whole-chunk commit uploads a chunk's 16 sub-blocks in one frame
  subblocks_per_upload_batch_med    : sub-blocks per GPU upload batch (R.O.fences[*][2], one entry per uploaded unit)
  commit_span_ms_med                : per chunk, time between its first and last sub-block commit (R.O.up[*][3])
  tree_flushes                      : LoD-tree update batches released to the renderer (R.ac.mask_updates)
  dt_p95                            : frame-interval p95 from the scored trial table (whole session, as in Table I)
Output: results/SAME_ASSET_COMMIT.csv (per trial) and a printed condition-level summary (median over conditions of per-condition
medians, and the number of conditions where DPC is lower)."""
import csv, json, glob, os, collections, statistics as st
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
T = {r['id']: r for r in csv.DictReader(open(E + 'results/u1b_TRIALS.csv')) if r['valid'] == 'True'}
rows = []
for d in sorted(glob.glob(E + 'runs/u1b/*')):
    tid = os.path.basename(d)
    if tid not in T or T[tid]['arm'] not in ('ac4', 'rac4-od-noenh', 'od'): continue
    r = json.load(open(d + '/R.json')); t0 = r['t0']; up = [u for u in (r.get('O') or {}).get('up') or [] if t0 <= u[4] <= t0 + 10000]
    per_frame = collections.Counter(); chunk_t = collections.defaultdict(list)
    for c, off, ns, tc, tu in up:
        per_frame[round(tu, 1)] += ns; chunk_t[c].append(tc)
    v = sorted(per_frame.values()) or [0]
    p95 = v[min(len(v) - 1, int(round(0.95 * (len(v) - 1))))]
    spans = [max(x) - min(x) for x in chunk_t.values() if len(x) > 1]
    fb = [len(f[2]) for f in (r.get('O') or {}).get('fences') or [] if t0 <= f[0] <= t0 + 10000]
    rows.append(dict(id=tid, arm=T[tid]['arm'], scene=T[tid]['scene'], trace=T[tid]['trace'], pair=T[tid]['pair'], upload_frames=len(per_frame),
                     splats_per_upload_frame_p95=p95, splats_per_upload_frame_max=max(v), commit_span_ms_med=round(st.median(spans), 1) if spans else '',
                     tree_flushes=(r.get('ac') or {}).get('mask_updates', ''), subblocks_per_upload_batch_med=st.median(fb) if fb else '', dt_p95=T[tid]['dt_p95']))
with open(E + 'results/SAME_ASSET_COMMIT.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
def cond(arm, m):
    C = collections.defaultdict(list)
    for x in rows:
        if x['arm'] == arm and x[m] != '': C[(x['scene'], x['trace'])].append(float(x[m]))
    return {k: st.median(v) for k, v in C.items()}
for m in ('subblocks_per_upload_batch_med', 'splats_per_upload_frame_p95', 'splats_per_upload_frame_max', 'commit_span_ms_med', 'tree_flushes', 'upload_frames', 'dt_p95'):
    a, b, o = cond('ac4', m), cond('rac4-od-noenh', m), cond('od', m)
    ks = sorted(set(a) & set(b))
    print(f'{m:30s} DPC {st.median([a[k] for k in ks]):9.1f}  PD-OD {st.median([b[k] for k in ks]):9.1f}' + (f'  OD {st.median(list(o.values())):9.1f}' if o else '') +
          f'  DPC<PD-OD in {sum(a[k] < b[k] for k in ks)}/{len(ks)}')
