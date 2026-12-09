"""Payload arrival gaps of Spark-OD (professors/IDLE_GAP_USABILITY.csv, produced by professors/offline_prof.py from the
per-request network logs of batches main and nets). A gap is the interval between successive payload arrivals of at least
20 ms between the first payload byte and 10 s; whole_chunk_service_ms is a computed estimate (RTT + median chunk / rate).
The plot shows, per run, the longest gap divided by that estimate. A gap is NOT fetcher idleness, an open strict gate or a
free request slot: all three requests may be outstanding and waiting for first bytes, and slot occupancy is not logged here.
Outputs: figures/er_arrival_gaps.pdf, data/arrival_gap_summary.csv.
"""
import sys, csv, collections, numpy as np
sys.path.insert(0, '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/TMM_EVIDENCE_REBUILD_20261130/analysis')
from erlib import *

SRC = E + 'professors/IDLE_GAP_USABILITY.csv'
G = list(csv.DictReader(open(SRC)))
NETS = [('H20', '150 ms, 20 Mb/s', '-', 'black'), ('H5', '150 ms, 5 Mb/s', '--', '#0072B2'), ('VAR', '60 ms, 5-30 Mb/s', '-.', '#009E73'),
        ('WANS', 'WAN-S profile', ':', '#D55E00')]  # loopback (N0) has no service-time estimate and is summarised in the text
summ = []
fig, ax = plt.subplots(1, 2, figsize=(FULL, 2.0), gridspec_kw=dict(wspace=0.3))
for net, lab, ls, col in NETS:
    S = [r for r in G if r['net'] == net and r['arm'] == 'od']
    ratio = [fnum(r['gap_max']) / fnum(r['whole_chunk_service_ms']) for r in S if not np.isnan(fnum(r['gap_max']))]
    if not ratio: continue
    ecdf(ax[0], ratio, color=col, ls=ls, lw=1.2, label=f'{lab} (n={len(ratio)})')
    summ.append(dict(net=net, arm='od', runs=len(S), runs_with_gap_ge_chunk_service=sum(int(r['gaps_ge_whole_chunk'] or 0) > 0 for r in S), runs_without_gaps=sum(1 for r in S if r['gaps_ge_whole_chunk'] in ('', None)),
                     median_run_gap_p50_ms=round(float(np.median([float(r['gap_p50']) for r in S if r['gap_p50'] != 'nan'])), 1),
                     median_run_gap_p95_ms=round(float(np.median([float(r['gap_p95']) for r in S if r['gap_p95'] != 'nan'])), 1),
                     whole_chunk_service_ms=round(float(np.nanmedian([fnum(r['whole_chunk_service_ms']) for r in S])), 1),
                     block85k_service_ms=round(float(np.nanmedian([fnum(r['block85k_service_ms']) for r in S])), 1),
                     median_link_idle_frac_0_10s=round(float(np.nanmedian([fnum(r['link_idle_frac_0_10s']) for r in S])), 3)))
ax[0].axvline(1, color='#666666', lw=0.7, ls=(0, (3, 2))); ax[0].set_xscale('log')
from matplotlib.ticker import FixedLocator, NullLocator
ax[0].xaxis.set_major_locator(FixedLocator([0.2, 0.3, 0.5, 1, 2])); ax[0].xaxis.set_minor_locator(NullLocator()); ax[0].set_xticklabels(['0.2', '0.3', '0.5', '1', '2'])
ax[0].set_xlabel('Longest payload arrival gap / estimated chunk service time'); ax[0].set_ylabel('Fraction of Spark-OD runs')
ax[0].legend(fontsize=7.0, loc='upper center', bbox_to_anchor=(0.5, -0.27), ncol=2, handlelength=1.6); ax[0].set_title('(a) Per run, Spark-OD', loc='left')
H = [r for r in G if r['net'] == 'H20']
for arm, col, mk in (('od', 'black', 'o'), ('strict', FAM['strict'][1], 's'), ('v3', '#777777', 'D')):
    S = [r for r in H if r['arm'] == arm]
    ax[1].plot([float(r['gap_p50']) for r in S], [float(r['gap_p95']) for r in S], ls='none', marker=mk, mfc='white', mec=col, ms=3.2, mew=0.7,
               label=f"{FAM[arm][0] if arm in FAM else 'v3 (historical)'} (n={len(S)})")
svc = float(np.median([float(r['whole_chunk_service_ms']) for r in H]))
ax[1].set_ylim(0, 690); ax[1].axhline(svc, color='#666666', lw=0.7, ls=(0, (3, 2))); ax[1].text(45, svc + 14, f'estimated whole-chunk service {svc:.0f} ms', fontsize=7.0)
ax[1].set_xlabel('Per-run median arrival gap (ms)'); ax[1].set_ylabel('Per-run p95 arrival gap (ms)')
ax[1].legend(fontsize=7.0, loc='lower right'); ax[1].set_title('(b) 150 ms, 20 Mb/s: all arms logged', loc='left')
save(fig, 'er_arrival_gaps', [SRC], __file__, 'per-run longest gap / per-run service estimate (ECDF); per-run p50 and p95 of gaps >= 20 ms in [first byte, 10 s]',
     note='H20 Spark-OD: 80 main + 12 nets runs = 92; strict and v3 are pre-DPC historical arms of the main batch')
with open(DATA + 'arrival_gap_summary.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, summ[0].keys()); w.writeheader(); w.writerows(summ)
for s in summ: print(s)
