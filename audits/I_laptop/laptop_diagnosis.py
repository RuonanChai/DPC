#!/usr/bin/env python3
"""Laptop (RTX 4070 Laptop GPU, Windows, ANGLE D3D11) Spark-OD bytes-to-pixels diagnosis, OFFLINE.

Inputs : _catalog_spark_od_laptop.csv (build_catalog.py), per-trial cdp_network_audit.csv,
         per_trial_runs/<trial>/summary/experiment_summary.json (raw page-clock probe),
         optional per_trial_runs/<trial>/trace/u0/chrome_trace.json (Chrome trace, often truncated),
         local RAD headers (assets/native/*.rad), the probe's chunk-index manifest CSV.
Outputs: LAPTOP_DIAGNOSIS.csv (one row per trial).

Clock conventions
  t0 = requestWillBeSent of the first .rad Range request of the trial (CDP monotonic ms). All *_ms are relative to t0.
  Page-probe clock (performance.now()-session_t0) is mapped to the CDP clock with an offset estimated by matching
  the probe's per-range request time (demand_trace.needed_time) with CDP requestWillBeSent of the same range.

Byte-arrival approximations (CDP has no per-packet byte log; Network.dataReceived was not stored)
  body interval of a request = [h, e], e = loadingFinished (network-service time, verified equal to trace finishTime).
  h variants:  trace = ResourceReceiveResponse timing.requestTime + receiveHeadersEnd (network-side headers time);
               late  = min(responseReceived, loadingFinished)  (CDP responseReceived is dispatched on the renderer main
                       thread and can be late, so this is the LATEST possible first byte);
               early = requestWillBeSent (EARLIEST possible first byte; = request outstanding).
  bytes of a request = encodedDataLength, assumed to arrive linearly over [h, e].
"""
import csv, json, os, re, struct, sys, statistics as st, subprocess, collections
import numpy as np

ROOT = '/home/ruonanchai/research/DLS'
OUT = os.path.dirname(os.path.abspath(__file__))
ASSETS = f'{ROOT}/DLS_V5/ATLAS_20261125/assets/native'
MANIFEST_CSV = (f'{ROOT}/spark-main/paper_materials/ready_single_user_v1/runs/spark-3scenario-local-edge-cos/'
                'per_trial_runs/local_disk__spark_od__spark-3scenario-local-edge-cos__t2/cdp_network_audit.csv')
SLOT = 10.0
GAP_MIN = 20.0
WIN_END = 10000.0


# ---------------------------------------------------------------- assets
def rad_chunks(path):
    b = open(path, 'rb').read(4 << 20)
    assert b[:4] == b'RAD0'
    L = struct.unpack('<I', b[4:8])[0]
    H = json.loads(b[8:8 + L])
    start = (8 + L + 7) // 8 * 8
    return [(start + c['offset'], start + c['offset'] + c['bytes'] - 1) for c in H['chunks']]

CHUNKS = {}
for f in os.listdir(ASSETS):
    if f.endswith('.rad'):
        ch = rad_chunks(os.path.join(ASSETS, f))
        CHUNKS[f] = dict(list=ch, by_start={a: (i, b) for i, (a, b) in enumerate(ch)},
                         med_bytes=float(np.median([b - a + 1 for a, b in ch])))

def load_manifest(path=MANIFEST_CSV):
    lines = open(path, encoding='utf-8-sig').read().strip().splitlines()
    h = lines[0].split(',')
    iu, ir, ist = h.index('url'), h.index('range_header'), h.index('status')
    seen, out = set(), []
    for l in lines[1:]:
        c = l.split(',')
        if '.rad' in c[iu] and c[ist] == '206' and c[ir] and c[ir] not in seen:
            seen.add(c[ir]); out.append(c[ir])
    out.sort(key=lambda r: int(r.split('=')[1].split('-')[0]))
    return {r: k for k, r in enumerate(out)}
# label range written by the probe -> Spark chunk index (probe used ranges[chunkIdx] of this sorted list)
# The probe maps Spark's chunk index k to ranges[k] of a sorted CDP manifest (VRC_RAD_MANIFEST_CSV, or a fallback).
# Logs show two families: the global fallback (coit, used through Oct-27/28) and per-asset W3 ASSET_SMOKE manifests
# (Oct-28 W3 onward, Nov campaigns). The right one per trial is chosen by the decode-after-last-byte test below.
SMOKE = f'{ROOT}/tmm_physical_campaigns_20261028/W3_GENERALITY/ASSET_SMOKE'
MANIFESTS = {'fallback_global_coit': load_manifest()}
for _sc in ('coit', 'cozy', 'hobbiton', 'poland'):
    if os.path.exists(f'{SMOKE}/{_sc}/cdp_network_audit.csv'):
        MANIFESTS[f'asset_smoke_{_sc}'] = load_manifest(f'{SMOKE}/{_sc}/cdp_network_audit.csv')


def rng(r):
    m = re.match(r'bytes=(\d+)-(\d+)', r or '')
    return (int(m.group(1)), int(m.group(2))) if m else None


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def pct(a, p):
    a = [x for x in a if x is not None and np.isfinite(x)]
    return float(np.percentile(a, p)) if a else float('nan')


# ---------------------------------------------------------------- dataset labels (path/network as recorded in notes)
def dataset_info(jpath, delivery):
    p = jpath
    rules = [
        ('experiments/maylike_slow_q5_20261027/wifi_burst_n5', 'MQ5_wifi_burst_n5', 'Wi-Fi 5 GHz 802.11ax (<home-wifi-ssid>; 00_plan/NETWORK_SNAPSHOT.json)'),
        ('experiments/maylike_slow_q5_20261027/02_clean_wifi_repro', 'MQ5_clean_wifi_n10', 'Wi-Fi (<home-wifi-ssid>; dir name + NETWORK_SNAPSHOT)'),
        ('experiments/maylike_slow_q5_20261027/04_ethernet_cdp_n8/formal_n8', 'MQ5_ethernet_formal_n8', 'Ethernet (dir name/PLAN)'),
        ('experiments/maylike_slow_q5_20261027/04_ethernet_cdp_n8', 'MQ5_ethernet_canary', 'Ethernet (dir name)'),
        ('experiments/maylike_slow_q5_20261027/05_hobbiton_wifi_n8', 'MQ5_hobbiton_wifi_n8', 'Wi-Fi (dir name)'),
        ('experiments/maylike_slow_q5_20261027/08_maylike_early3wide_probe', 'MQ5_early3_probe', 'Ethernet (08 PLAN.md)'),
        ('experiments_mirror_20261027/DLS_MMSYS_REVIEW_20261025/gate_n5_wifi', 'MMSYS_gate_n5_wifi', 'Wi-Fi <home-wifi-ssid> (NETWORK_PROVENANCE.csv)'),
        ('experiments_mirror_20261027/DLS_MMSYS_REVIEW_20261025/gate_n5', 'MMSYS_gate_n5', 'wired Ethernet (NETWORK_PROVENANCE.csv)'),
        ('experiments_mirror_20261027', 'MIRROR_canary', 'unrecorded'),
        ('tmm_physical_campaigns_20261028', 'TMM_PHYS_' + (p.split('/')[1] if len(p.split('/')) > 1 else ''), 'Ethernet native (campaign notes: native_ethernet)'),
        ('DLS_TMM_WORLD_RECOVERY_20261116', 'WORLD_REC_1116', 'Ethernet, Realtek GbE @100 Mb/s link (AUDIT/CANARY_NETWORK_ROWS.csv)'),
        ('DLS_TMM_FINAL_ABLATION_RECOVERY_20261117', 'FINAL_ABL_1117', 'Ethernet, Realtek GbE @100 Mb/s link (EVAL_RECORD.json)'),
        ('DLS_ADAPTIVE_AUTONOMOUS_20261118', 'ADAPTIVE_1118', 'Ethernet assumed (CONFIG/NETWORK_PATH_MATRIX R1/R2/R3; NIC not in attempt files)'),
        ('spark-main/', 'MAY_ready_single_user_v1', 'May-2026 campaign; path per delivery (' + str(delivery) + '); NIC not recorded per trial'),
    ]
    for pre, name, path in rules:
        if p.startswith(pre):
            return name, path
    return 'other', 'unrecorded'


def profile_of(rec):
    pr = rec['network_profile']
    if pr and pr not in ('None', ''):
        return pr
    m = re.search(r'__(No-Throttle|WAN-[A-Z]|LAN-like|Real-GCS|Bandwidth-Only-\d+|Latency-Only-\d+)__', rec['trial_id'] + '__')
    return m.group(1) if m else 'native(no CDP profile recorded)'


# ---------------------------------------------------------------- trace
def trace_timing(path):
    """Return {requestId: (h_ms, e_ms)} for .rad requests from a Chrome trace (network-side times, CDP clock)."""
    if not os.path.exists(path):
        return None
    try:
        out = subprocess.run(['grep', '-F', '-h', '-e', '"ResourceSendRequest"', '-e', '"ResourceReceiveResponse"',
                              '-e', '"ResourceFinish"', path], capture_output=True, text=True, timeout=600).stdout
    except Exception:
        return None
    rad, h, e = set(), {}, {}
    for line in out.splitlines():
        line = line.strip().rstrip(',')
        try:
            ev = json.loads(line)
        except Exception:
            continue
        d = ev.get('args', {}).get('data', {})
        rid = d.get('requestId')
        n = ev.get('name')
        if n == 'ResourceSendRequest' and '.rad' in d.get('url', ''):
            rad.add(rid)
        elif n == 'ResourceReceiveResponse':
            t = d.get('timing') or {}
            if t.get('requestTime') and t.get('receiveHeadersEnd', -1) >= 0:
                h[rid] = t['requestTime'] * 1000 + t['receiveHeadersEnd']
        elif n == 'ResourceFinish' and d.get('finishTime'):
            e[rid] = d['finishTime'] * 1000
    return {r: (h.get(r), e.get(r)) for r in rad}


# ---------------------------------------------------------------- interval helpers
def union(iv):
    iv = sorted((a, b) for a, b in iv if a is not None and b is not None and b > a)
    out = []
    for a, b in iv:
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def gaps_in(iv, lo, hi):
    u = [(max(a, lo), min(b, hi)) for a, b in union(iv) if b > lo and a < hi]
    g, cur = [], lo
    for a, b in u:
        if a > cur:
            g.append(a - cur)
        cur = max(cur, b)
    if hi > cur:
        g.append(hi - cur)
    return g


def idle_slots(iv, lo, hi):
    n = int(round((hi - lo) / SLOT))
    busy = np.zeros(n, bool)
    for a, b in union(iv):
        i0 = int(np.floor((max(a, lo) - lo) / SLOT)); i1 = int(np.ceil((min(b, hi) - lo) / SLOT))
        if i1 > i0 and i0 < n and i1 > 0:
            busy[max(0, i0):min(n, i1)] = True
    return float(1 - busy.mean())


def recv_by(reqs, D, hk):
    tot = done = 0.0
    for q in reqs:
        n, h, e = q['n'], q[hk], q['e']
        if n <= 0 or e is None or h is None:
            continue
        if e <= D:
            tot += n; done += n
        elif h < D:
            tot += n * (D - h) / max(e - h, 1e-6)
    return tot, done


# ---------------------------------------------------------------- per trial
def analyze(rec):
    R = dict(trial_id=rec['trial_id'], run_id=rec['run_id'])
    ds, path = dataset_info(rec['json'], rec['delivery'])
    R.update(dataset=ds, network_path=path, network_profile=profile_of(rec), delivery=rec['delivery'],
             date=(rec['timestamp'] or '')[:10], scene=rec['asset'].replace('-lod.rad', ''), trace=rec['trace'],
             status=rec['status'], cache_state=rec['cache_state'],
             role='reference' if '/reference/' in rec['json'] else 'trial', json=rec['json'], cdp_csv=rec['cdp'])
    cdp = os.path.join(ROOT, rec['cdp'])
    rows = [r for r in csv.DictReader(open(cdp, encoding='utf-8-sig')) if '.rad' in (r.get('url') or '') and rng(r.get('range_header'))]
    if not rows:
        R['usable'] = 'no_rad_rows'; return R
    t0 = min(fnum(r['requestWillBeSent']) for r in rows if fnum(r['requestWillBeSent']) is not None)
    asset = CHUNKS.get(rec['asset'])
    reqs = []
    for r in rows:
        a, b = rng(r['range_header'])
        s = fnum(r['requestWillBeSent']); rr = fnum(r['responseReceived']); e = fnum(r['loadingFinished'])
        failed = bool(r.get('loadingFailed'))
        cidx = None; aligned = None
        if a == 0:
            kind = 'header'
        else:
            kind = 'chunk'
            if asset:
                m = asset['by_start'].get(a)
                aligned = bool(m and m[1] == b)
                cidx = m[0] if aligned else None
        q = dict(rid=r['requestId'], range=r['range_header'], a=a, b=b, kind=kind, cidx=cidx, aligned=aligned,
                 s=s - t0, rr=None if rr is None else rr - t0, e=None if e is None else e - t0, failed=failed,
                 n=float(r['encodedDataLength'] or 0) if e is not None else 0.0,
                 disk=(r.get('fromDiskCache') == 'true'))
        q['h_late'] = None if q['e'] is None else (min(q['rr'], q['e']) if q['rr'] is not None else q['e'])
        q['h_early'] = q['s']
        reqs.append(q)
    reqs.sort(key=lambda q: q['s'])
    ch = [q for q in reqs if q['kind'] == 'chunk']
    R['n_rad_requests'] = len(reqs)
    R['n_failed_requests'] = sum(q['failed'] for q in reqs)
    R['n_unfinished_requests'] = sum(1 for q in reqs if q['e'] is None and not q['failed'])
    R['n_fromDiskCache_rows'] = sum(q['disk'] for q in reqs)
    R['range_alignment_frac'] = (sum(1 for q in ch if q['aligned']) / len(ch)) if ch and asset else float('nan')
    R['frac_rr_after_lf'] = float(np.mean([q['rr'] > q['e'] for q in reqs if q['rr'] is not None and q['e'] is not None]))
    # concurrency (outstanding chunk+header requests)
    ev = sorted([(q['s'], 1) for q in reqs] + [(q['e'] if q['e'] is not None else 1e12, -1) for q in reqs], key=lambda x: (x[0], x[1]))
    cur = mx = 0
    for _, d in ev:
        cur += d; mx = max(mx, cur)
    R['max_concurrent_requests'] = mx

    # ---- trace (network-side first byte)
    tdir = os.path.join(os.path.dirname(cdp), 'trace', 'u0', 'chrome_trace.json')
    tt = trace_timing(tdir)
    R['has_trace'] = bool(tt)
    cov = float('nan')
    if tt:
        diffs = []
        for q in reqs:
            v = tt.get(q['rid'])
            if v and v[1] is not None and q['e'] is not None:
                diffs.append(v[1] - t0 - q['e'])
        R['trace_vs_cdp_finish_med_ms'] = float(np.median(diffs)) if diffs else float('nan')
        ok_clock = diffs and abs(np.median(diffs)) < 2
        if ok_clock:
            for q in reqs:
                v = tt.get(q['rid'])
                q['h_trace'] = (v[0] - t0) if v and v[0] is not None else None
            # coverage = request time of the first .rad request the (truncated) trace does not time; before it all
            # requests have network-side headers times
            miss = [q['s'] for q in reqs if q['h_trace'] is None and not q['failed'] and q['e'] is not None]
            cov = min(miss) if miss else float('inf')
            for q in reqs:
                q['h_trace_raw'] = q['h_trace']
                if q['h_trace'] is None:
                    q['h_trace'] = q['h_late']  # fallback for requests issued after coverage (interval metrics only)
            lag = [q['rr'] - q['h_trace_raw'] for q in reqs if q['h_trace_raw'] is not None and q['rr'] is not None]
            R['cdp_rr_minus_trace_headers_p50_ms'] = pct(lag, 50); R['cdp_rr_minus_trace_headers_p95_ms'] = pct(lag, 95)
            R['trace_ttfb_p50_ms'] = pct([q['h_trace_raw'] - q['s'] for q in ch if q['h_trace_raw'] is not None], 50)
        else:
            R['has_trace'] = False
    R['trace_coverage_ms'] = cov
    for q in reqs:
        q.setdefault('h_trace', None); q.setdefault('h_trace_raw', None)

    # ---- page clock: raw probe snapshot
    es_path = os.path.join(os.path.dirname(cdp), 'summary', 'experiment_summary.json')
    parse_raw, upl_dur, dec_dur = [], [], []
    off = None
    if os.path.exists(es_path):
        E = json.load(open(es_path))
        R['chrome_version'] = (re.search(r'Chrome/([\d.]+)', str(E.get('chrome_version'))) or [None, None])[1]
        R['webgl_renderer'] = str(E.get('webgl_renderer'))[:80]
        P = E.get('proactive_snapshot') or {}
        first_s = {}
        for q in reqs:
            first_s.setdefault(q['range'], q['s'])
        d = [c.get('needed_time') - first_s[c['range_header']] for c in P.get('demand_trace', [])
             if c.get('needed_time') is not None and c.get('range_header') in first_s]
        if d:
            off = float(np.median(d)); R['clock_offset_ms'] = off
            R['clock_offset_iqr_ms'] = pct(d, 75) - pct(d, 25); R['clock_offset_n'] = len(d)
        for c in P.get('chunk_states', []):
            ps, pc = c.get('chunk_parse_start_time') or c.get('parse_start_time'), c.get('chunk_parse_complete_time') or c.get('parse_complete_time')
            if ps is not None and pc is not None and pc >= ps:
                dec_dur.append(pc - ps)
            us, uc = c.get('chunk_upload_start_time'), c.get('chunk_upload_complete_time')
            if us is not None and uc is not None and uc >= us:
                upl_dur.append(uc - us)
            if pc is not None and off is not None:
                parse_raw.append((c.get('range_header'), None if ps is None else ps - off, pc - off, None if uc is None else uc - off))
        R['probe_parse_call_count'] = E.get('parse_call_count'); R['probe_upload_call_count'] = E.get('upload_call_count')
        R['probe_parse_mean_ms'] = (E.get('parse_total_ms') / E['parse_call_count']) if E.get('parse_call_count') else float('nan')
        R['probe_parse_p95_ms'] = E.get('measure_parse_p95_ms') or E.get('parse_p95_ms')
        R['probe_upload_cpu_p50_ms'] = E.get('upload_cpu_time_p50_ms'); R['probe_upload_cpu_p95_ms'] = E.get('upload_cpu_time_p95_ms')
        R['first_visible_splat_ms_page'] = E.get('first_visible_splat_ms')
        if off is not None and E.get('first_visible_splat_ms') is not None:
            # first_visible_splat_ms is measured from navigation; first_rad_request_ms likewise
            fr = E.get('first_rad_request_ms')
            R['first_visible_after_first_request_ms'] = (E['first_visible_splat_ms'] - fr) if fr is not None else float('nan')
    # label -> Spark chunk index via each candidate manifest; keep the manifest whose mapping puts decode start after
    # the chunk's last byte (CDP loadingFinished) for the most chunks
    best = (-1, -1, None, {})
    for mname, mpos in MANIFESTS.items():
        pev = {}
        for lab, ps, pc, uc in parse_raw:
            k = mpos.get(lab)
            if k is not None and asset and k < len(asset['list']):
                pev[k] = dict(ps=ps, pc=pc, uc=uc)
        ok = tot = 0
        for q in ch:
            pe = pev.get(q['cidx'])
            if pe and pe['ps'] is not None and q['e'] is not None:
                tot += 1; ok += pe['ps'] >= q['e'] - 5
        key = (ok, tot)
        if key > best[:2]:
            best = (ok, tot, mname, pev)
    ok, tot, mname, parse_ev = best
    R['parse_manifest'] = mname
    R['parse_mapping_n'] = tot; R['parse_mapping_ok_frac'] = ok / tot if tot else float('nan')
    for q in ch:
        pe = parse_ev.get(q['cidx']) if R['parse_mapping_ok_frac'] == R['parse_mapping_ok_frac'] and R['parse_mapping_ok_frac'] >= 0.9 else None
        q['pc'] = pe['pc'] if pe else None
        q['uc'] = pe['uc'] if pe else None

    # ---- (a) start-up serialization
    def iv(hk, lo_only=False):
        out = []
        for q in reqs:
            h = q[hk]; e = q['e']
            if q['failed'] or e is None or h is None:
                continue
            out.append((h, e))
        return out
    out_iv = [(q['s'], q['e'] if q['e'] is not None else WIN_END) for q in reqs]  # outstanding (incl. failed until 10 s cap)
    R['a_idle_0_2s_lower_outstanding'] = idle_slots(out_iv, 0, 2000)
    R['a_idle_0_2s_upper_cdp'] = idle_slots(iv('h_late'), 0, 2000)
    R['a_idle_0_2s_trace'] = idle_slots(iv('h_trace'), 0, 2000) if R['has_trace'] and cov >= 2000 else float('nan')
    root = next((q for q in ch if not q['failed'] and q['e'] is not None and (q['cidx'] == 0 or (q['cidx'] is None and not asset))), None)
    if root is None:
        root = next((q for q in ch if not q['failed'] and q['e'] is not None), None)
    if root:
        R['root_req_ms'] = root['s']; R['root_done_ms'] = root['e']
        R['root_bytes'] = root['n']
        child = next((q for q in reqs if q['s'] > root['s'] + 1 and q['range'] != root['range'] and q['kind'] == 'chunk'), None)
        if child:
            R['first_child_req_ms'] = child['s']; R['a_root_done_to_first_child_req_ms'] = child['s'] - root['e']
            if root.get('pc') is not None:
                R['root_decoded_ms'] = root['pc']; R['root_decoded_to_first_child_req_ms'] = child['s'] - root['pc']
                if root.get('uc') is not None:
                    R['root_uploaded_ms_heuristic'] = root['uc']
    # ---- (b) stranded bytes
    for D in (2000, 5000):
        for hk, tag in (('h_late', 'lower'), ('h_early', 'upper'), ('h_trace', 'trace')):
            if tag == 'trace' and not (R['has_trace'] and cov >= D):
                R[f'b_stranded_frac_{D//1000}s_{tag}'] = float('nan'); continue
            tot, done = recv_by(reqs, D, hk)
            R[f'b_stranded_frac_{D//1000}s_{tag}'] = (tot - done) / tot if tot else float('nan')
            if tag == 'lower':
                R[f'b_received_MB_{D//1000}s_lower'] = tot / 1e6
        # decoded variant (drawable = last byte arrived AND decode completed), using the late-first-byte bound
        tot, _ = recv_by(reqs, D, 'h_late')
        done_req = [q for q in reqs if q['e'] is not None and q['e'] <= D and q['n'] > 0]
        chunk_done = [q for q in done_req if q['kind'] == 'chunk']
        have = [q for q in chunk_done if q.get('pc') is not None]
        if chunk_done and len(have) >= 0.9 * len(chunk_done):
            dec = sum(q['n'] for q in done_req if q['kind'] == 'header' or (q.get('pc') is not None and q['pc'] <= D))
            R[f'b_undecoded_frac_{D//1000}s_lower'] = (tot - dec) / tot if tot else float('nan')
        else:
            R[f'b_undecoded_frac_{D//1000}s_lower'] = float('nan')
        R[f'b_decode_coverage_{D//1000}s'] = (len(have) / len(chunk_done)) if chunk_done else float('nan')
    # ---- (c) idle gaps after start-up  (window [first child request, 10 s]; the root->child exposure gap is (a))
    if root and R.get('first_child_req_ms') is not None:
        lo = R['first_child_req_ms']
        g_f0 = [g for g in gaps_in(out_iv, lo, WIN_END) if g >= GAP_MIN]
        g_link = [g for g in gaps_in(iv('h_late'), lo, WIN_END) if g >= GAP_MIN]
        svc_obs = pct([q['e'] - q['s'] for q in ch if q['e'] is not None and not q['failed'] and q['s'] <= WIN_END], 50)
        R['c_svc_obs_whole_chunk_ms'] = svc_obs
        R['c_svc_isolated_est_ms'] = float('nan')
        for name, g in (('fetcher_idle', g_f0), ('link_gap_upper', g_link)):
            R[f'c_{name}_n'] = len(g); R[f'c_{name}_p50_ms'] = pct(g, 50); R[f'c_{name}_p95_ms'] = pct(g, 95)
            R[f'c_{name}_max_ms'] = max(g) if g else 0.0
            R[f'c_{name}_n_ge_svc'] = int(sum(x >= svc_obs for x in g)) if svc_obs == svc_obs else ''
            R[f'c_{name}_total_ms'] = float(sum(g))
    # ---- (d) whole-chunk wait vs decode/upload
    body_tr = [q['e'] - q['h_trace_raw'] for q in ch if q['h_trace_raw'] is not None and q['e'] is not None and not q['failed']]
    body_lo = [q['e'] - q['h_late'] for q in ch if q['h_late'] is not None and not q['failed'] and q['n'] > 0]
    body_hi = [q['e'] - q['s'] for q in ch if q['e'] is not None and not q['failed'] and q['n'] > 0]
    post = [q['pc'] - q['e'] for q in ch if q.get('pc') is not None and q['e'] is not None]
    R['d_n_chunks'] = len(body_hi)
    R['d_body_first_to_last_byte_p50_ms_trace'] = pct(body_tr, 50); R['d_body_trace_n'] = len(body_tr)
    R['d_body_first_to_last_byte_p50_ms_lower'] = pct(body_lo, 50)
    R['d_request_to_last_byte_p50_ms_upper'] = pct(body_hi, 50)
    R['d_body_p95_ms_lower'] = pct(body_lo, 95)
    R['d_decode_dur_p50_ms'] = pct(dec_dur, 50); R['d_decode_dur_p95_ms'] = pct(dec_dur, 95); R['d_decode_n'] = len(dec_dur)
    R['d_upload_dur_p50_ms_heuristic'] = pct(upl_dur, 50); R['d_upload_n'] = len(upl_dur)
    R['d_last_byte_to_decoded_p50_ms'] = pct(post, 50); R['d_last_byte_to_decoded_p95_ms'] = pct(post, 95); R['d_last_byte_to_decoded_n'] = len(post)
    R['median_chunk_bytes_asset'] = asset['med_bytes'] if asset else float('nan')
    R['median_chunk_encoded_bytes_trial'] = pct([q['n'] for q in ch if q['n'] > 0], 50)
    R['usable'] = 'yes' if (asset and R['range_alignment_frac'] >= 0.99 and root) else 'no'
    if not asset:
        R['usable'] = 'no_local_asset'
    elif R['range_alignment_frac'] < 0.99:
        R['usable'] = 'range_misaligned'
    return R


def main():
    cat = list(csv.DictReader(open(f'{OUT}/_catalog_spark_od_laptop.csv')))
    rows = []
    for i, rec in enumerate(cat):
        if not rec['cdp']:
            continue
        try:
            rows.append(analyze(rec))
        except Exception as ex:
            rows.append(dict(trial_id=rec['trial_id'], json=rec['json'], usable=f'error:{type(ex).__name__}:{ex}'[:200]))
        if i % 100 == 0:
            print(i, len(cat), file=sys.stderr)
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(f'{OUT}/LAPTOP_DIAGNOSIS.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    print('rows', len(rows), collections.Counter(r.get('usable') for r in rows))


if __name__ == '__main__':
    main()
