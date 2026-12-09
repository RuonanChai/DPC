import json,csv,sys,glob,collections
T={r['id']:r for r in csv.DictReader(open(f'results/{sys.argv[1]}_TRIALS.csv'))}; agg=collections.defaultdict(list)
for id,row in T.items():
    if 'random_walk' not in id or 'cozy' not in id: continue
    r=json.load(open(f'runs/{sys.argv[1]}/{id}/R.json')); fr=r['frames']
    for cp in (2000,3000,4000,5000,6500,8000,10000):
        c=r['caps'].get(str(cp)); 
        if not c: continue
        # last sort that has COMPLETED before the captured frame: sorting flag true => current one incomplete, use previous start
        starts=[]; 
        for f in fr:
            if f[0]<=c['rs'] and f[9] is not None and (not starts or starts[-1]!=f[9]): starts.append(f[9])
        done=starts[-2] if c['sorting'] and len(starts)>1 else (starts[-1] if starts else None)
        flips=[f for f in fr if cp-100<=f[0]<=cp]; 
        agg[(row['arm'],float(row[f'psnr_{cp}'])<27)].append((round(done-cp) if done else None,c['sorting'],[f[10] for f in flips],round(max(f[1] for f in flips)) if flips else None))
for k,v in sorted(agg.items()): print(k,len(v)); [print('    ',x) for x in v[:10]]
