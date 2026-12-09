"""parent weights from the native LoD tree (asset only): W[c] = [[p, n_children_of_nodes_in_p_that_lie_in_c], ...] for p!=c, plus internal count under key 'self'. Node-level, exact."""
import sys,json; sys.path.insert(0,'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/analysis'); from radlib import *
for s in A:
    f,m,b=header(A[s]); n=len(m['chunks']); W=[{} for _ in range(n)]; selfc=[0]*n; tot=[0]*n
    for ci in range(n):
        cm,o=chunk(chunk_raw(f,m,b,ci)); N=cm['count']; tot[ci]=N; cc=np.frombuffer(o['child_count'][1],'<u2').astype(np.int64); cs=np.frombuffer(o['child_start'][1],'<u4').astype(np.int64); k=cc>0; a=cs[k]; e=a+cc[k]
        for x,y in zip(a,e):  # children [x,y) as splat ids; chunks of 65536
            z=x>>16
            while z*65536<y:
                lo=max(x,z*65536); hi=min(y,(z+1)*65536)
                if hi>lo: W[z][ci]=W[z].get(ci,0)+int(hi-lo)
                z+=1
    out=[[[p,c] for p,c in sorted(w.items())] for w in W]; json.dump(dict(total=tot,parents=out),open(f'/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/assets/sidecar/pweights_{s}.json','w')); print(s,n,'covered fraction (non-root splats with a parent chunk): chunk 1..5',[round(sum(c for _,c in out[i])/tot[i],3) for i in range(1,6)],flush=True)
