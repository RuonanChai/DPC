"""Chunk dependency map from the native LoD tree (asset only): parents[c] = chunks p != c that contain a node whose child range overlaps chunk c."""
import sys,json; sys.path.insert(0,'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/analysis'); from radlib import *
for s in A:
    f,m,b=header(A[s]); n=len(m['chunks']); P=[set() for _ in range(n)]
    for ci in range(n):
        cm,o=chunk(chunk_raw(f,m,b,ci)); cc=np.frombuffer(o['child_count'][1],'<u2').astype(np.int64); cs=np.frombuffer(o['child_start'][1],'<u4').astype(np.int64); k=cc>0; a=(cs[k]>>16); e=((cs[k]+cc[k]-1)>>16)
        for x,y in {(int(i),int(j)) for i,j in zip(a,e)}:
            for z in range(x,min(y,n-1)+1):
                if z!=ci: P[z].add(ci)
    out=[sorted(x) for x in P]; json.dump(out,open(f'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/assets/sidecar/parents_{s}.json','w')); print(s,n,'no-parent chunks',sum(not x for x in out),'max parents',max(len(x) for x in out),'parents of 1,2,6,13,31,32,79',[out[i][:4] for i in (1,2,6,13,31,32,79) if i<n],flush=True)
