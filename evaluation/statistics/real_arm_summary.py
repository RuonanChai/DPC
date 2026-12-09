"""Per real-network batch x arm: medians of valid trials (descriptive; cross-batch differences are NOT paired and are confounded by time-of-day)."""
import csv,collections,numpy as np
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
R=[r for r in csv.DictReader(open(E+'metrics/REAL_NETWORK_TRIALS.csv')) if r['valid']=='True' and r['run'] in('rn4','rn5','rne','rlc','rll','rn3b') and r['arm']!='sgss-adapt']
M=['auc_psnr','psnr_2000','psnr_5000','psnr_10000','ssim_5000','lpips_5000','FV_measure_ms','Q5','Q10','E2E_Q10','goodput_mbps_0_10s','tcp_rtt_p50','ttfb_p50','n_req','n_connections','dt_p50','dt_p95','dt_p99','idle_gap_frac_10s']
g=collections.defaultdict(list); [g[(r['run'],r['net'],r['arm'])].append(r) for r in R]
out=[]
for (run,net,arm),v in sorted(g.items()):
    o=dict(campaign=run,network=net,interface='enP2p1s0' if 'ETH' in net else 'wlP1p1s0',throttled='yes (CDP 20 Mbps +100 ms)' if run in('rlc','rll') else 'no',arm=arm,n=len(v))
    for m in M:
        x=[float(r[m]) for r in v if r.get(m) not in('',None,'nan')]
        o[m]=round(float(np.median(x)),3) if x else 'UNAVAILABLE'
    o['cpu_ticks']='UNAVAILABLE (not logged by real-network runner)'; o['js_heap']='UNAVAILABLE (not logged by real-network runner)'
    out.append(o)
with open(E+'REAL_NETWORK_ARM_SUMMARY.csv','w',newline='') as f: w=csv.DictWriter(f,list(out[0])); w.writeheader(); w.writerows(out)
for o in out:
    if o['arm'] in('od','ac4','rac4-od','rac4-od-noenh'): print(o['campaign'],o['network'],o['arm'].ljust(13),'n',o['n'],'AUC',o['auc_psnr'],'FV',o['FV_measure_ms'],'goodput',o['goodput_mbps_0_10s'],'rtt',o['tcp_rtt_p50'],'conn',o['n_connections'],'dt95',o['dt_p95'])
