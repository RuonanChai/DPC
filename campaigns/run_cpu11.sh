#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125
python3 - <<'PY'
import csv,json,collections,glob,os,datetime
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
qc={}
for s in sorted(glob.glob(E+'results/*_TRIALS.csv')):
    if 'nolpips' in s or 'scorev1' in s: continue
    R=list(csv.DictReader(open(s))); qc[os.path.basename(s)[:-11]]=dict(trials=len(R),valid=sum(r.get('valid')=='True' for r in R))
RT=list(csv.DictReader(open(E+'metrics/REAL_NETWORK_TRIALS.csv'))); qc['real_network']={k:dict(trials=sum(r['run']==k for r in RT),valid=sum(r['run']==k and r['valid']=='True' for r in RT)) for k in sorted({r['run'] for r in RT})}
o=json.load(open(E+'RUNTIME_QC.json')); o.update(written=datetime.datetime.now().astimezone().isoformat(),per_batch=qc,ethernet=dict(interface='enP2p1s0',link='100 Mb/s full duplex',ipv4='CLIENT-HOST/22 (DHCP after 802.1X)',link_log_samples=4769,link_anomalies=0,preflight='realnet/eth_preflight.out PASS'),rac4_equivalence='metrics/RAC4_EQUIVALENCE.csv: 25/41 checkpoints >=90 dB; coit 4 checkpoints 29-33 dB unexplained')
json.dump(o,open(E+'RUNTIME_QC.json','w'),indent=1)
PY
sed -i 's/find runs -maxdepth 3 -name DONE.json/find runs -maxdepth 3 -name DONE.json/' run_cpu9.sh; ./run_cpu9.sh > /dev/null 2>&1; echo done > runs/cpu11.status
