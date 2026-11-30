"""Network metrics from the browser's CDP log (cdp.json), aligned to the page clock through Resource Timing (R.res).
cdp.json events: ["req", id, t_ms, range, cache_control] / ["resp", id, t_ms, status, fromDiskCache, connectionId] /
["fin", id, t_ms, encodedDataLength] / ["fail", id, t_ms, errorText, canceled]; t_ms is CDP MonotonicTime*1000.
R.res = [[startTime - t0, responseEnd - t0], ...] for .rad resources in issue order (page clock, ms after t0).
Browser received bytes = encodedDataLength at loadingFinished (includes HTTP headers); it is NOT the server-side sent byte count of net.json."""
import json, numpy as np
def align(cdp, R):
    req = sorted([e for e in cdp if e[0] == 'req'], key=lambda e: e[2]); res = sorted(R.get('res') or [], key=lambda x: x[0])
    n = min(len(req), len(res), 8)
    if n == 0: return None
    return float(np.median([req[i][2] - res[i][0] for i in range(n)]))   # cdp_ms - page_ms_after_t0
def metrics(d):
    R = json.load(open(d + '/R.json')); cdp = json.load(open(d + '/cdp.json')) if __import__('os').path.exists(d + '/cdp.json') else []
    off = align(cdp, R); out = dict(cdp_events=len(cdp), cdp_aligned=off is not None)
    if off is None: return out
    t = lambda x: x - off
    Q = {}
    for e in cdp:
        q = Q.setdefault(e[1], {})
        if e[0] == 'req': q.update(t_req=t(e[2]), range=e[3])
        elif e[0] == 'resp': q.update(t_resp=t(e[2]), status=e[3], disk=e[4], conn=e[5])
        elif e[0] == 'fin': q.update(t_fin=t(e[2]), bytes=e[3])
        elif e[0] == 'fail': q.update(t_fail=t(e[2]), fail=e[3], canceled=e[4])
    L = [q for q in Q.values() if 't_req' in q]; fin = [q for q in L if 't_fin' in q]
    out.update(n_req=len(L), n_fin=len(fin), n_fail=sum('t_fail' in q for q in L), n_206=sum(q.get('status') == 206 for q in L), from_disk_cache=sum(bool(q.get('disk')) for q in L),
               n_connections=len({q.get('conn') for q in L if q.get('conn') is not None}),
               rx_mb_10s=sum(q['bytes'] for q in fin if q['t_fin'] <= 10000) / 1e6, rx_mb_5s=sum(q['bytes'] for q in fin if q['t_fin'] <= 5000) / 1e6,
               ttfb_p50=float(np.median([q['t_resp'] - q['t_req'] for q in L if 't_resp' in q])) if any('t_resp' in q for q in L) else np.nan)
    out['goodput_mbps_0_10s'] = out['rx_mb_10s'] * 8 / 10.0
    srt = sorted(L, key=lambda q: q['t_req'])
    out['t_first_req'] = srt[0]['t_req'] if srt else np.nan
    # first child request: first request issued after the root chunk request (second .rad body request after header/root) completed
    if len(srt) >= 3 and 't_fin' in srt[1]: out['t_first_child_req'] = next((q['t_req'] for q in srt[2:] if q['t_req'] > srt[1]['t_fin'] - 1), np.nan)
    else: out['t_first_child_req'] = np.nan
    return out
