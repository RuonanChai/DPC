"""Trial-level summary for GPU-timing batches (PREREG_GPU_TIME). usage: python gt_summarize.py <runs/batch> <out.csv>
Per-trial percentiles first; frames are never pooled across trials. Window W10 = (0, 10000] ms after t0; 'all' = whole run after t0."""
import json, glob, os, sys, csv, collections
import numpy as np

def pct(a, q):
    a = np.asarray(a, float)
    return float(np.percentile(a, q)) if a.size else float('nan')

def group(k):
    ty, th = k.split('|', 1)
    if ty == 'renderer':
        return {'chrome': 'renderer_main', 'DedicatedWorker': 'renderer_workers', 'Compositor': 'renderer_compositor'}.get(th, 'renderer_other')
    if ty == 'gpu-process':
        return {'chrome': 'gpu_main', 'VizCompositorTh': 'gpu_viz_compositor'}.get(th, 'gpu_other')
    if ty == 'browser':
        return 'browser'
    if 'network' in ty:
        return 'network_service'
    return 'other'

GROUPS = ['renderer_main', 'renderer_workers', 'renderer_compositor', 'renderer_other', 'gpu_main', 'gpu_viz_compositor', 'gpu_other', 'browser', 'network_service', 'other']

def summarize(d):
    D = json.load(open(d + '/DONE.json'))
    row = dict(id=D['id'], arm=D['arm'], scene=D['scene'], trace=D['trace'], net=D['net'], rep=D['rep'], pair=D.get('pair'),
               instr=int(bool(D['cfg'].get('instr'))), gpu_every=D['cfg'].get('gpu_every'), module_sha=D['module_sha'][:16], harness_error=D['error'] is not None)
    if not os.path.exists(d + '/R.json'):
        row.update(exec_valid=0, invalid_reason='no R.json'); return row
    R = json.load(open(d + '/R.json')); G = R.get('G') or {}; F = R['frames']
    el = np.array([f[0] for f in F]); dt = np.array([f[1] for f in F]); act = np.array([f[3] for f in F]); drawn = np.array([f[2] for f in F]); rcpu = np.array([f[7] for f in F])
    w = (el > 0) & (el <= 10000)
    fv = next((f[0] for f in F if f[3] > 0), None)
    at = lambda t: float(act[el <= t][-1]) if (el <= t).any() else float('nan')
    row.update(n_frames=len(F), frames_w10=int(w.sum()), fv_ms=fv, dur_ms=float(el[-1]) if len(el) else None,
               frame_p50=pct(dt[w], 50), frame_p95=pct(dt[w], 95), frame_p99=pct(dt[w], 99), frame_p95_all=pct(dt[el > 0], 95),
               active_med_w10=pct(act[w], 50), active_2s=at(2000), active_5s=at(5000), active_10s=at(10000), drawn_med_w10=pct(drawn[w], 50),
               render_cpu_p50=pct(rcpu[w], 50), render_cpu_p95=pct(rcpu[w], 95))
    # GPU timer
    ctx_after = [c for c in G.get('ctx', []) if c[1] is not None and c[1] >= 0]
    glerr_after = [e for e in G.get('glerr', []) if e[0] > 0]
    if G.get('ext') and row['instr']:
        fr = np.array(G['frames']) if G.get('frames') else np.zeros((0, 7))
        tf = fr[(fr[:, 5] == 0) & (fr[:, 0] > 0)] if len(fr) else fr
        tw = tf[(tf[:, 0] <= 10000)] if len(tf) else tf
        alone = fr[fr[:, 5] == 1] if len(fr) else fr
        timed = G['frames_timed']; unread = G.get('unread_at_end', 0)
        row.update(gpu_frames_timed=timed, gpu_frames_read=int(len(fr) - len(alone)), gpu_valid_ratio=(len(fr) - len(alone)) / max(1, timed - unread),
                   gpu_disjoint_dropped=G['disjoint_frames_dropped'], gpu_incomplete=G['incomplete'], gpu_frames_skipped=G['frames_skipped'], gpu_maxq=G['maxq'],
                   gpu_draw_distinct=int(len(set(tw[:, 1]))) if len(tw) else 0, gpu_ctx_loss_after_t0=len([c for c in ctx_after if c[0] == 'lost']), gpu_glerr_after_t0=len(glerr_after), gpu_exc=len(G.get('exc', [])),
                   gpu_draw_p50=pct(tw[:, 1], 50), gpu_draw_p95=pct(tw[:, 1], 95), gpu_draw_p99=pct(tw[:, 1], 99),
                   gpu_u3_frame_p95=pct(tw[:, 2], 95), gpu_u3_frame_p99=pct(tw[:, 2], 99), gpu_u3_sum_w10=float(tw[:, 2].sum()) if len(tw) else 0, gpu_u2_sum_w10=float(tw[:, 3].sum()) if len(tw) else 0,
                   gpu_total_p50=pct(tw[:, 1] + tw[:, 2] + tw[:, 3], 50), gpu_total_p95=pct(tw[:, 1] + tw[:, 2] + tw[:, 3], 95), gpu_total_p99=pct(tw[:, 1] + tw[:, 2] + tw[:, 3], 99),
                   gpu_draw_sum_w10=float(tw[:, 1].sum()) if len(tw) else 0, gpu_standalone_upload_sum=float(alone[:, 2].sum() + alone[:, 3].sum()) if len(alone) else 0,
                   gpu_frames_w10=int(len(tw)))
        # GPU draw per million active splats (auxiliary; per-frame ratio, frames with >=100k active)
        if len(tw):
            idx = np.searchsorted(el, tw[:, 0]); idx = np.clip(idx, 0, len(el) - 1); a = act[idx]; m = a >= 1e5
            row.update(gpu_draw_per_Msplat_p50=pct(tw[m, 1] / (a[m] / 1e6), 50), gpu_draw_per_Msplat_p95=pct(tw[m, 1] / (a[m] / 1e6), 95))
        up = [u for u in G.get('up', []) if u[0] > 0]
        upw = [u for u in up if u[0] <= 10000]
        for tag, U in (('w10', upw), ('all', up)):
            row[f'up_calls_{tag}'] = len(U); row[f'up_calls_3d_{tag}'] = sum(1 for u in U if u[1] == 'u3')
            row[f'up_bytes_MB_{tag}'] = sum(u[2] for u in U) / 1e6; row[f'up_bytes_3d_MB_{tag}'] = sum(u[2] for u in U if u[1] == 'u3') / 1e6
            row[f'up_cpu_ms_{tag}'] = sum(u[3] for u in U); row[f'up_cpu_3d_ms_{tag}'] = sum(u[3] for u in U if u[1] == 'u3')
        row['up_cpu_call_p95_w10'] = pct([u[3] for u in upw], 95)
    # CPU side
    lt = R['O'].get('long', []); ltw = [x for x in lt if 0 < x[0] <= 10000]
    row.update(longtask_n_w10=len(ltw), longtask_ms_w10=sum(x[1] for x in ltw), longtask_max_w10=max([x[1] for x in ltw], default=0), longtask_ms_all=sum(x[1] for x in lt if x[0] > 0))
    mem = [m[1] for m in R['O'].get('mem', [])]; row['heap_peak_MB'] = max(mem) / 2**20 if mem else float('nan')
    srt = np.array([f[14] if len(f) > 14 else 0 for f in F]); row['sorting_frac_w10'] = float(srt[w].mean()) if w.any() else float('nan')
    st = np.diff(np.r_[0, srt[w].astype(int)]); row['sort_cycles_w10'] = int((st == 1).sum())
    ev = R['O'].get('ev', []); ps = {}; dec = []
    for e in ev:
        if e[0] == 'parse_start': ps[e[2]] = e[1]
        elif e[0] == 'parse_complete' and e[2] in ps: dec.append(e[1] - ps.pop(e[2]))
    row['decode_wall_ms_native_events'] = sum(dec) if dec else None; row['decode_wall_ms_ac'] = (R.get('ac') or {}).get('decode_ms')
    th = D.get('threads') or {}
    if th.get('t0') and th.get('end'):
        t0, t1 = th['t0']['ticks'], th['end']['ticks']; wall = (th['end']['ts'] - th['t0']['ts']) / 1000
        agg = collections.Counter()
        for k in set(t0) | set(t1):
            agg[group(k)] += (t1.get(k, 0) - t0.get(k, 0)) * 10
        for g in GROUPS:
            row[f'cpu_ms_{g}'] = agg[g]
        row['cpu_ms_total'] = sum(agg.values()); row['cpu_wall_s'] = wall; row['cpu_util_cores'] = row['cpu_ms_total'] / 1000 / wall if wall else float('nan')
    # network
    n = json.load(open(d + '/net.json')); tw0 = R['t0_wall']; L = n['log']
    row['requests_all'] = len(L); row['requests_w10'] = sum(1 for r in L if r['t_req'] - tw0 <= 10000)
    row['bytes_MB_all'] = sum(r.get('sent') or 0 for r in L) / 1e6
    row['bytes_MB_w10'] = sum(b[2] for b in n['bytes'] if b[0] - tw0 <= 10000) / 1e6
    reasons = []
    if D['error']: reasons.append('harness_error')
    if fv is None: reasons.append('no_first_visible')
    if R.get('errs'): reasons.append('page_errors')
    row['exec_valid'] = int(not reasons)
    if row['instr'] and G.get('ext'):
        tr = []
        if row['gpu_valid_ratio'] < 0.9: tr.append('valid_ratio<0.9')
        if row['gpu_disjoint_dropped'] > 0.05 * max(1, row['gpu_frames_timed']): tr.append('disjoint>5%')
        if row['gpu_glerr_after_t0']: tr.append('gl_error_after_t0')
        if row['gpu_ctx_loss_after_t0']: tr.append('context_lost_after_t0')
        if not row['gpu_draw_p50'] > 0 or row['gpu_draw_distinct'] < 20: tr.append('degenerate_timer')
        row['timing_valid'] = int(not tr); reasons += tr
    row['invalid_reason'] = ';'.join(reasons)
    return row

if __name__ == '__main__':
    B, out = sys.argv[1], sys.argv[2]
    rows = [summarize(os.path.dirname(f)) for f in sorted(glob.glob(B + '/*/DONE.json'))]
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(out, 'w', newline='') as fh:
        wr = csv.DictWriter(fh, keys); wr.writeheader(); [wr.writerow(r) for r in rows]
    print(len(rows), 'rows ->', out)
