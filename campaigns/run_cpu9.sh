#!/bin/bash
cd /home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125; P=evidence_packet_20261126
mkdir -p $P; find runs -maxdepth 3 -name DONE.json -printf '%p\n' | sort > $P/RAW_LOG_INDEX.txt
python3 - <<'PY'
import json,hashlib,glob,os,datetime
E='/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'; h=lambda f:hashlib.sha256(open(E+f,'rb').read()).hexdigest()
m=json.load(open(E+'DLS_REPRODUCIBILITY_MANIFEST.json'))
extra=['harness/run_v6.mjs','harness/run_real_v5.mjs','harness/nets_v5.json','harness/lock_run.mjs','metrics/absolute_delta.py','metrics/dependency_block.py','metrics/rn3_pairs.py','figures/make_figures.py','analysis/chunk_parent_weights.py','analysis/chunk_bounds.py','analysis/repack_rac1.py','analysis/repack_rac4.py','analysis/radlib.py','fork/ac4_core.js','fork/build_ac41.py','fork/build_sgss.py','fork/build_rank.py']
m['files'].update({f:h(f) for f in extra if os.path.exists(E+f)}); m['prereg']={os.path.basename(p):h(os.path.relpath(p,E)) for p in sorted(glob.glob(E+'prereg/*'))}; m['figures']={os.path.basename(p):h(os.path.relpath(p,E)) for p in sorted(glob.glob(E+'figures/*.pdf'))}; m['updated']=datetime.datetime.now().astimezone().isoformat()
json.dump(m,open(E+'DLS_REPRODUCIBILITY_MANIFEST.json','w'),indent=1)
PY
tar czf $P/evidence_packet_20261126.tgz --exclude='*.rgba' --exclude='*.rad' *.md *.csv *.json prereg figures harness analysis metrics/*.py metrics/*.csv metrics/*.json metrics/*.out professors realnet/*.py realnet/*.sh realnet/*.out realnet/*.txt fork/*.py fork/*.js results/*.txt results/*_TRIALS.csv $P/RAW_LOG_INDEX.txt 2>/dev/null
ls -la $P | tail -3; echo "rc $?" > runs/cpu9.status
