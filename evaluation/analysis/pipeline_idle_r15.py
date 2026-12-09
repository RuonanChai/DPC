"""R15 re-aggregation of the pager's pipeline-idle integrals (read-only on runs/*/R.json; writes only to this directory).

Instrumentation (fork/spark.rank-native.module.js, driveFetchers(), instrumentation_version e3_fair_v1), at every drive call
with dt = time since the previous drive call and the state evaluated at the current call (right-endpoint rule):
  observed_wall_time_ms              += dt
  fetcher_occupancy_time_ms          += active * dt
  unused_slot_integral_ms            += (nf - active)/nf * dt          (nf = numFetchers = 3)
  fully_idle_eligible_time_ms        += dt  if active == 0 and pendingVisible == 0
  partial_idle_opportunity_time_ms   += dt  if pendingVisible == 0 and 0 < active < numFetchers   (EXCLUDES fully idle)
  foreground_block_duration_ms       += dt  if pendingVisible > 0 and lookaheadInFlight > 0
Each key is created lazily (x = (x ?? 0) + dt), so a missing key in a record that carries instrumentation_version means the
integral is zero. The R12 aggregation (TMM_EVIDENCE_REBUILD_20261130/analysis/pipeline_idle.py) treated a missing key as
missing and dropped the run from that median. This script (i) treats missing keys as 0 when the record carries the
instrumentation, (ii) keeps the R12 run selection (arms od/strict, DONE.json without error) and the R12 denominator
(frame-log span F[-1][0]-F[0][0]), (iii) also reports the sum fully idle + partial idle (= time a partial-idle gate
condition 'no demand waiting and a free slot' holds), per-run medians, and the observed_wall_time denominator as a check.
"""
import json, glob, os, csv, collections, numpy as np
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
OUT = E + 'TMM_R15_AUTHOR_MERGE_20261202/analysis/er_r15/'
KEYS = ('fully_idle_eligible_time_ms', 'partial_idle_opportunity_time_ms', 'unused_slot_integral_ms', 'fetcher_occupancy_time_ms', 'foreground_block_duration_ms')
rows = []
for batch in ('u1', 'u1b', 'b2', 'iv', 'b4', 'bw', 'u0', 'opt'):
    for f in sorted(glob.glob(f'{E}runs/{batch}/*/R.json')):
        d = json.load(open(os.path.dirname(f) + '/DONE.json'))
        if d['arm'] not in ('od', 'strict') or d.get('error'): continue
        R = json.load(open(f)); s = R.get('sdl') or {}
        if not any(k in s for k in KEYS): continue
        F = R.get('frames') or []
        span = (F[-1][0] - F[0][0]) if len(F) > 1 else np.nan
        row = dict(batch=batch, arm=d['arm'], net=d['net'], scene=d['scene'], trace=d['trace'], rep=d['rep'], valid=d.get('valid', ''),
                   instr=s.get('instrumentation_version', ''), session_ms=span, obs_ms=s.get('observed_wall_time_ms', np.nan),
                   max_active=s.get('max_active_fetchers', ''), drive_calls=s.get('drive_calls', ''))
        for k in KEYS:
            row[k + '_present'] = k in s
            row[k] = float(s[k]) if k in s else (0.0 if row['instr'] else np.nan)
        rows.append(row)
with open(OUT + 'pipeline_idle_runs_r15.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
groups = collections.defaultdict(list)
for r in rows: groups[(r['batch'], r['arm'], r['net'])].append(r)
summ = []
for key in sorted(groups):
    S = groups[key]
    def fr(r, k, den='session_ms'): return r[k] / r[den]
    def med(fn, sub=S): v = [fn(r) for r in sub]; v = [x for x in v if np.isfinite(x)]; return float(np.median(v)) if v else np.nan
    full = med(lambda r: fr(r, 'fully_idle_eligible_time_ms')); part = med(lambda r: fr(r, 'partial_idle_opportunity_time_ms'))
    gate = med(lambda r: fr(r, 'fully_idle_eligible_time_ms') + fr(r, 'partial_idle_opportunity_time_ms'))
    old_full = med(lambda r: fr(r, 'fully_idle_eligible_time_ms'), [r for r in S if r['fully_idle_eligible_time_ms_present']])
    old_part = med(lambda r: fr(r, 'partial_idle_opportunity_time_ms'), [r for r in S if r['partial_idle_opportunity_time_ms_present']])
    old_fg = med(lambda r: fr(r, 'foreground_block_duration_ms'), [r for r in S if r['foreground_block_duration_ms_present']])
    summ.append(dict(batch=key[0], arm=key[1], net=key[2], runs=len(S),
                     n_missing_full=sum(not r['fully_idle_eligible_time_ms_present'] for r in S),
                     n_missing_partial=sum(not r['partial_idle_opportunity_time_ms_present'] for r in S),
                     n_missing_fg=sum(not r['foreground_block_duration_ms_present'] for r in S),
                     instr_versions='|'.join(sorted({r['instr'] for r in S})),
                     full_r12=round(old_full, 4), full_r15=round(full, 4), partial_r12=round(old_part, 4), partial_r15=round(part, 4),
                     full_plus_partial=round(gate, 4),
                     occupancy=round(med(lambda r: fr(r, 'fetcher_occupancy_time_ms')), 3),
                     unused_frac=round(med(lambda r: fr(r, 'unused_slot_integral_ms')), 4),
                     fg_r12=round(old_fg, 4), fg_r15=round(med(lambda r: fr(r, 'foreground_block_duration_ms')), 4),
                     obs_over_span=round(med(lambda r: r['obs_ms'] / r['session_ms']), 4),
                     full_obsden=round(med(lambda r: fr(r, 'fully_idle_eligible_time_ms', 'obs_ms')), 4),
                     partial_obsden=round(med(lambda r: fr(r, 'partial_idle_opportunity_time_ms', 'obs_ms')), 4),
                     occupancy_obsden=round(med(lambda r: fr(r, 'fetcher_occupancy_time_ms', 'obs_ms')), 3),
                     runs_full_gt_partial=sum(r['fully_idle_eligible_time_ms'] > r['partial_idle_opportunity_time_ms'] for r in S),
                     max_active_values='|'.join(str(x) for x in sorted({r['max_active'] for r in S}, key=str)),
                     session_s_med=round(med(lambda r: r['session_ms']) / 1000, 2)))
with open(OUT + 'pipeline_idle_summary_r15.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, summ[0].keys()); w.writeheader(); w.writerows(summ)
for s in summ: print(s)
