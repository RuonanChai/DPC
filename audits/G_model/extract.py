"""G_model per-trial / per-chunk measurement extractor (offline; reads DONE.json, net.json, R.json only; never cap_*.rgba).
Outputs
  audits/G_model/TRIAL_MEASURES.csv  one row per valid trial
  audits/G_model/CHUNK_MEASURES.csv  one row per (trial, chunk) committed or requested in [0,10] s
Time base: ms since the trial's measurement t0. Server log times (net.json, epoch ms) are converted with R.t0_wall;
client times (R.O.*, frames) are already t0-relative; AC module times (R.ac.chunks.*) are performance.now() and are
converted with R.t0. Server and browser run on the same host (loopback) so the two clocks share an epoch; the residual
offset is measured per AC trial as clk_first_lag_ms = median(client first byte - server first byte).
Definitions (all MEASURED from logs unless marked APPROX):
  unit            = smallest independently committed range: native chunk (od/od-ns/od16k-ns/strict) or RAC4 sub-block (AC arms).
  t_arr(unit)     = server time at which the unit's last byte was sent (non-aborted requests only).
  t_commit(unit)  = client upload-complete time of the unit (R.O.up[3]); needs R.O.up (batches u1b,bw,iv,u0,u3,b4).
  W_intra         = byte-weighted mean of t_arr(unit) - t_send(byte)  (waiting for the rest of the unit; granularity wait)
  W_proc          = byte-weighted mean of t_commit(unit) - t_arr(unit) (client decode/upload/queue wait)
  sub-block byte range inside a RAC4 chunk = proportional to its splat range (APPROX: sub-blocks assumed equal-size).
  stranded_mb_T   = bytes received by T (excluding header-only bytes, aborted bodies, enhancement bytes) not yet in a committed unit.
Run: nice -n 19 python3 audits/G_model/extract.py"""
import json, os, csv, sys, glob, multiprocessing as mp, numpy as np
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125'; sys.path.insert(0, E + '/analysis')
from radlib import header
BATCHES = ['u1b', 'bw', 'nets', 'main', 'b2', 'iv', 'u0', 'u3', 'abl2', 'b3', 'b4', 'abl']
FN = {'coit': 'coit-40m-sh1-lod.rad', 'cozy': 'cozy-spaceship_2-lod.rad', 'hobbiton': 'tijerin_w6_hobbiton-lod.rad', 'poland': 'poland-lod.rad'}
NATIVE = ('native', 'fine16k')
_H = {}
def hdr(asset, scene):
    k = (asset, scene)
    if k not in _H:
        f, m, b = header(f'{E}/assets/{asset}/{FN[scene]}')
        off = np.array([c['offset'] for c in m['chunks']], np.int64) + b; by = np.array([c['bytes'] for c in m['chunks']], np.int64)
        _H[k] = (b, off, by)
    return _H[k]

def med(x):
    x = [v for v in x if v is not None and np.isfinite(v)]; return float(np.median(x)) if x else np.nan

class Req:
    def __init__(self, x, tw, ev):
        self.id = x['id']; self.s = x['start']; self.len = x['len']; self.ab = x['aborted']; self.new = x['new_socket']
        self.t_req = x['t_req'] - tw; self.first = None if x['first'] is None else x['first'] - tw; self.end = None if x['end'] is None else x['end'] - tw
        ev = sorted(ev); self.t = np.array([e[0] for e in ev]) - tw if ev else np.zeros(0); self.cum = np.cumsum([e[1] for e in ev]) if ev else np.zeros(0)
        self.sent = int(self.cum[-1]) if len(self.cum) else 0
    def piece(self, a, b):
        """(last-byte time, byte-weighted mean send time, nbytes) for file range [a,b) ∩ this request, None if not delivered."""
        p0 = max(a, self.s) - self.s; p1 = min(b, self.s + self.len) - self.s
        if p1 <= p0: return None
        if self.sent < p1: return 'missing'
        i = int(np.searchsorted(self.cum, p1)); prev = np.concatenate([[0], self.cum[:-1]])
        ov = np.clip(np.minimum(self.cum, p1) - np.maximum(prev, p0), 0, None)
        return float(self.t[i]), float((ov * self.t).sum() / ov.sum()), int(p1 - p0)

def unit_arrival(reqs, a, b):
    """Unit [a,b): last byte time and byte-weighted mean send time, using the earliest-complete non-aborted coverage."""
    pcs = []; covered = 0
    for r in reqs:
        if r.ab: continue
        p = r.piece(a, b)
        if p is None or p == 'missing': continue
        pcs.append(p)
    if not pcs: return None
    n = sum(p[2] for p in pcs)
    if n < (b - a) * 0.999: return None
    return max(p[0] for p in pcs), sum(p[1] * p[2] for p in pcs) / n

def trial(d):
    try:
        D = json.load(open(d + '/DONE.json'))
        if D.get('error') or D['cfg']['mode'] != 'trial': return None
        r = json.load(open(d + '/R.json')); n = json.load(open(d + '/net.json'))
    except Exception:
        return None
    tw = r['t0_wall']; t0 = r['t0']; scene = D['scene']; asset = D['asset_dir']; native = asset in NATIVE
    base, OFF, BY = hdr(asset, scene); nch = len(OFF)
    byid = {}
    for t, i, k in n['bytes']: byid.setdefault(i, []).append((t, k))
    reqs = sorted([Req(x, tw, byid.get(x['id'], [])) for x in n['log']], key=lambda q: q.t_req)
    np_ = D.get('net_profile') or {}; R_ms = np_.get('rtt_ms', 0) or 0; Bm = np_.get('mbps', 0) or 0
    f = dict(batch=os.path.basename(os.path.dirname(d)), id=D['id'], arm=D['arm'], scene=scene, trace=D['trace'], net=D['net'], rep=D['rep'], pair=D['pair'],
             asset=asset, rtt_cfg_ms=R_ms, mbps_cfg=Bm, has_trace_bw=int('trace' in np_))
    # ---------- network ----------
    W = 10000.0
    allb = np.array([(t - tw, k, i) for t, i, k in n['bytes']]) if n['bytes'] else np.zeros((0, 3))
    ab_ids = {q.id for q in reqs if q.ab}; hdr_ids = {q.id for q in reqs if q.s == 0}
    def chunk_of(off):
        c = int(np.searchsorted(OFF, off, side='right') - 1); return c
    enh_ids = set()
    if not native:
        for q in reqs:
            c = chunk_of(q.s)
            if 0 <= c < nch and q.s >= OFF[c] + BY[c]: enh_ids.add(q.id)
    inW = allb[:, 0] <= W if len(allb) else np.zeros(0, bool)
    f['rx_mb_10'] = allb[inW, 1].sum() / 1e6
    f['aborted_mb_10'] = allb[inW & np.isin(allb[:, 2], list(ab_ids)), 1].sum() / 1e6 if ab_ids else 0.0
    f['enh_mb_10'] = allb[inW & np.isin(allb[:, 2], list(enh_ids)), 1].sum() / 1e6 if enh_ids else 0.0
    tfb = allb[:, 0].min() if len(allb) else np.nan
    f['t_first_byte'] = tfb; f['goodput_mbps_10'] = f['rx_mb_10'] * 8e3 / (W - tfb) if len(allb) else np.nan
    f['util_10'] = f['goodput_mbps_10'] / Bm if Bm else np.nan
    k3 = (allb[:, 0] > 3000) & inW if len(allb) else np.zeros(0, bool)
    f['goodput_mbps_3_10'] = allb[k3, 1].sum() / 1e6 * 8e3 / 7000 if len(allb) else np.nan; f['util_3_10'] = f['goodput_mbps_3_10'] / Bm if Bm else np.nan
    bins = np.zeros(1000);
    if len(allb):
        j = (allb[inW, 0] // 10).astype(int); j = j[(j >= 0) & (j < 1000)]; np.add.at(bins, j, 1)
    b0 = int(max(0, tfb // 10)) if np.isfinite(tfb) else 0; f['busy_frac_10'] = float((bins[b0:] > 0).mean()) if b0 < 1000 else np.nan
    f['busy_frac_0_2'] = float((bins[b0:200] > 0).mean()) if b0 < 200 else np.nan
    grid = np.arange(300, W, 10.0)
    nb = np.zeros(len(grid)); no = np.zeros(len(grid))
    for q in reqs:
        e = q.end if q.end is not None else 1e18
        if q.first is not None: nb += (grid >= q.first) & (grid < e)
        no += (grid >= q.t_req) & (grid < e)
    f['n_body_mean'] = float(nb[nb > 0].mean()) if (nb > 0).any() else np.nan  # bodies while link busy
    g3 = grid >= 3000; f['n_body_3_10'] = float(nb[g3 & (nb > 0)].mean()) if (g3 & (nb > 0)).any() else np.nan; f['n_out_3_10'] = float(no[g3].mean())
    f['n_out_mean'] = float(no.mean()); f['n_rtt_phase_mean'] = float((no - nb).mean()); f['slots_free_mean'] = float((3 - no).clip(0).mean())
    R10 = [q for q in reqs if q.t_req <= W]
    f['n_req_10'] = len(R10); f['n_abort_10'] = sum(q.ab for q in R10); f['n_newsock_10'] = sum(q.new for q in R10)
    ok = [q for q in R10 if not q.ab and q.first is not None]
    f['ttfb_reuse_med'] = med([q.first - q.t_req for q in ok if not q.new]); f['ttfb_new_med'] = med([q.first - q.t_req for q in ok if q.new])
    body = [q for q in ok if q.s != 0 and q.id not in enh_ids and q.end is not None]
    f['req_bytes_med'] = med([q.len for q in body]); f['reqs_per_mb'] = f['n_req_10'] / max(1e-9, f['rx_mb_10'])
    f['flow_rate_med_kBms'] = med([q.len / max(1.0, q.end - q.first) / 1e3 for q in body if q.len >= 100000])
    # ---------- client: units, commit times ----------
    O = r.get('O') or {}; ac = r.get('ac') or {}; up = O.get('up') or []
    units = {}  # (chunk, off_splats) -> [n_splats, t_commit]
    for e in up:
        c, o, ns, tc = int(e[0]), int(e[1]), int(e[2]), e[3]
        if c < 0: continue
        if (c, o) not in units: units[(c, o)] = [ns, tc]
    f['unit_commit_source'] = 'O.up' if units else ''
    if not units and native and O.get('ev'):  # APPROX fallback (b2): native chunk commit = first upload_complete after its fetch_response (parse done)
        evs = O['ev']; upc = sorted(e[1] for e in evs if e[0] == 'upload_complete')
        for e in evs:
            if e[0] == 'fetch_response' and e[2] is not None and (int(e[2]), 0) not in units:
                j = int(np.searchsorted(upc, e[1])); tc = upc[j] if j < len(upc) else None
                if tc is not None: units[(int(e[2]), 0)] = [e[4] or 65536, tc]
        if units: f['unit_commit_source'] = 'ev_fallback'
    f['has_unit_commits'] = int(bool(units))
    nspl = {}
    for (c, o), (ns, tc) in units.items(): nspl[c] = max(nspl.get(c, 0), o + ns)
    f['commits_10'] = sum(1 for v in units.values() if v[1] <= W) if units else (np.nan)
    if not units and ac: f['commits_total_ac'] = ac.get('commits')
    if ac:
        f['ac_subs'] = ac.get('subs'); f['ac_commits'] = ac.get('commits'); f['ac_decode_ms_total'] = ac.get('decode_ms'); f['ac_mask_ms'] = ac.get('mask_ms'); f['ac_flushes'] = ac.get('flushes')
        f['ac_decode_ms_per_sub'] = ac['decode_ms'] / ac['subs'] if ac.get('subs') else np.nan
        f['ac_first_commit_ms'] = ac['first_commit_ms'] - t0 if ac.get('first_commit_ms') else np.nan
    ev = O.get('ev') or []
    ps = {}; pc = {}
    for e in ev:
        if e[0] == 'parse_start' and e[2] is not None: ps.setdefault(e[2], e[1])
        if e[0] == 'parse_complete' and e[2] is not None: pc.setdefault(e[2], e[1])
    par = [pc[c] - ps[c] for c in pc if c in ps and pc[c] <= W]
    f['native_parse_ms_med'] = med(par) if par else np.nan; f['native_parse_ms_sum_10'] = float(sum(par)) if par else np.nan
    # ---------- per-unit byte arrival and decomposition ----------
    rows = []; Wi = []; Wp = []; wts = []
    def unit_range(c, o, ns):
        lo = OFF[c]; L = BY[c]
        if native or staged: return lo, lo + L
        Nc = 65536 if c < nch - 1 else max(nspl.get(c, 65536), 1)
        return lo + int(L * o / Nc), lo + int(L * (o + ns) / Nc)
    committed = []  # (t_commit, bytes)
    # commit unit: arms with prefix commit OFF stage all sub-blocks of a chunk and commit them together -> unit = chunk
    staged = (not native) and (f['arm'] in ('rac4-od', 'rac4-od-noenh', 'ac4-noprefix') or 'noprefix' in f['arm'])
    f['commit_unit'] = 'chunk' if (native or staged) else 'subblock'
    if staged and units:
        g = {}
        for (c, o), (ns, tc) in units.items():
            x = g.setdefault(c, [0, 0, -1]); x[0] = 0; x[1] += ns; x[2] = max(x[2], tc)
        units_c = {(c, 0): [v[1], v[2]] for c, v in g.items()}; nspl_c = {c: v[1] for c, v in g.items()}
    else:
        units_c = units; nspl_c = nspl
    for (c, o), (ns, tc) in units_c.items():
        if c >= nch: continue
        a, b = unit_range(c, o, ns); ua = unit_arrival(reqs, a, b)
        committed.append((tc, b - a))
        if ua is None or tc > W: continue
        ta, tm = ua; Wi.append(ta - tm); Wp.append(tc - ta); wts.append(b - a)
    if wts:
        w = np.array(wts, float); f['W_intra_ms'] = float(np.dot(Wi, w) / w.sum()); f['W_proc_ms'] = float(np.dot(Wp, w) / w.sum())
        f['W_proc_unit_med'] = med(Wp); f['W_proc_unit_p90'] = float(np.percentile(Wp, 90)); f['n_units_dec'] = len(wts); f['unit_bytes_med'] = med(wts)
    for T in (1000, 2000, 5000):
        if units:
            rx = allb[(allb[:, 0] <= T) & ~np.isin(allb[:, 2], list(ab_ids | enh_ids)), 1].sum() if len(allb) else 0
            com = sum(bb for tc, bb in committed if tc <= T)
            f[f'stranded_mb_{T}'] = max(0.0, (rx - base - com) / 1e6) if rx else 0.0; f[f'stranded_frac_{T}'] = f[f'stranded_mb_{T}'] * 1e6 / rx if rx else np.nan
            f[f'committed_mb_{T}'] = com / 1e6; f[f'committed_msplats_{T}'] = sum(v[0] for v in units.values() if v[1] <= T) / 1e6
    # ---------- per-chunk timing ----------
    chunk_req = {}
    for q in reqs:
        if q.ab or q.id in enh_ids: continue
        c = chunk_of(q.s + q.len - 1)
        if 0 <= c < nch and q.s + q.len >= OFF[c] + BY[c] * (0.999 if native else 0.999): chunk_req.setdefault(c, q)  # request that delivers the chunk's (base) last byte
    acc = (ac.get('chunks') or {}) if ac else {}
    cfirst = {}; clast = {}
    for (c, o), (ns, tc) in units.items(): cfirst[c] = min(cfirst.get(c, 1e18), tc); clast[c] = max(clast.get(c, -1), tc)
    for c in sorted(set(chunk_req) | set(int(k) for k in acc)):
        q = chunk_req.get(c); x = acc.get(str(c), {})
        row = dict(id=f['id'], batch=f['batch'], arm=f['arm'], scene=scene, net=f['net'], rtt_cfg_ms=R_ms, mbps_cfg=Bm, chunk=c, chunk_bytes=int(BY[c]) if c < nch else np.nan)
        if q is not None:
            row.update(t_req=q.t_req, ttfb=(q.first - q.t_req) if q.first is not None else np.nan, new_socket=int(q.new), req_bytes=q.len,
                       t_last_byte=q.end, xfer_ms=(q.end - q.first) if q.first is not None else np.nan)
            g = (grid >= q.first) & (grid < q.end) if q.first is not None else np.zeros(len(grid), bool)
            row['n_body_during'] = float(nb[g].mean()) if g.any() else np.nan
        if x:
            row.update(ac_t_req=x['t_req'] - t0, ac_t_first=x['t_first'] - t0 if x.get('t_first') else np.nan, ac_t_last=x['t_last'] - t0 if x.get('t_last') else np.nan,
                       t_first_commit=x['t_first_commit'] - t0 if x.get('t_first_commit') else np.nan, t_last_commit=x['t_last_commit'] - t0 if x.get('t_last_commit') else np.nan, n_subs=x.get('subs'))
        elif c in cfirst:
            row.update(t_first_commit=cfirst[c], t_last_commit=clast[c])
        if c in ps and c in pc: row['parse_ms'] = pc[c] - ps[c]; row['t_parse_done'] = pc[c]
        rows.append(row)
    # chunk-level summaries (non-root chunks requested in window)
    def lat(k):
        return [rw[k] - rw['t_req'] for rw in rows if rw.get('t_req') is not None and rw['chunk'] != 0 and rw.get(k) is not None and np.isfinite(rw.get(k, np.nan)) and rw[k] <= W]
    f['L_first_commit_med'] = med(lat('t_first_commit')); f['L_last_commit_med'] = med(lat('t_last_commit'))
    f['tail_commit_med'] = med([rw['t_last_commit'] - rw['t_last_byte'] for rw in rows if rw.get('t_last_byte') is not None and np.isfinite(rw.get('t_last_commit', np.nan)) and rw['chunk'] != 0])
    if ac:
        f['clk_first_lag_ms'] = med([rw['ac_t_first'] - (rw['t_req'] + rw['ttfb']) for rw in rows if rw.get('ac_t_first') is not None and rw.get('ttfb') is not None and rw['chunk'] != 0])
    # start-up chain
    hq = [q for q in reqs if q.s == 0]; f['t_hdr_end'] = hq[0].end if hq else np.nan
    r0 = [rw for rw in rows if rw['chunk'] == 0]
    if r0:
        r0 = r0[0]; f['t_root_last_byte'] = r0.get('t_last_byte', np.nan); f['t_root_first_commit'] = r0.get('t_first_commit', np.nan); f['t_root_last_commit'] = r0.get('t_last_commit', np.nan)
    kids = [q.t_req for q in reqs if chunk_of(q.s) >= 1 and q.id not in enh_ids]; f['t_first_child_req'] = min(kids) if kids else np.nan
    # ---------- drawn splats ----------
    fr = r['frames']; tt = np.array([x[0] for x in fr]); dr = np.array([x[2] for x in fr], float)
    for T in (1000, 2000, 5000, 10000):
        k = tt <= T; f[f'drawn_{T}'] = float(dr[k][-1]) if k.any() else 0.0
    g2 = np.arange(500, 10000, 10.0); idx = np.searchsorted(tt, g2, side='right') - 1; dd = np.where(idx >= 0, dr[np.clip(idx, 0, None)], 0)
    f['drawn_area_Ms'] = float(dd.sum() * 0.010 / 1e6)  # Msplat*s over [0.5,10] s
    nz = np.nonzero(dr > 0)[0]; f['fv_frame_ms'] = float(tt[nz[0]]) if len(nz) else np.nan
    return f, rows

def main():
    dirs = [d for b in BATCHES for d in sorted(glob.glob(f'{E}/runs/{b}/*')) if os.path.exists(d + '/DONE.json')]
    with mp.Pool(6) as p: out = [x for x in p.imap(trial, dirs, chunksize=4) if x]
    T = {(r['run'], r['id']): r for r in csv.DictReader(open(f'{E}/TRIALS.csv'))}
    keep = ['valid', 'auc_psnr', 'auc_psnr_5', 'psnr_1000', 'psnr_2000', 'psnr_5000', 'psnr_10000', 'FV_measure_ms', 'VIS_AT_5S', 'dt_p50', 'dt_p95', 'dt_p99', 'q5', 'q10', 'mb_10s']
    trials = []; chunks = []
    for f, rows in out:
        t = T.get((f['batch'], f['id']))
        if t is None: continue
        for k in keep: f[k] = t.get(k)
        trials.append(f); chunks.extend(rows)
    for name, R in (('TRIAL_MEASURES.csv', trials), ('CHUNK_MEASURES.csv', chunks)):
        keys = []; [keys.append(k) for r in R for k in r if k not in keys]
        with open(f'{E}/audits/G_model/{name}', 'w', newline='') as fo:
            w = csv.DictWriter(fo, keys); w.writeheader()
            for r in R: w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    print('trials', len(trials), 'chunk rows', len(chunks))

if __name__ == '__main__':
    if len(sys.argv) > 1:
        f, rows = trial(sys.argv[1]); print(json.dumps(f, indent=0, default=float)); print(rows[:4])
    else: main()
