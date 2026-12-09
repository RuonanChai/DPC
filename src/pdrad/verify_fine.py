"""Check fine16k: walking the tree from the root through both files gives identical splats (sampled BFS) and pointers valid."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from radlib import *
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../assets/fine16k/')
for s in sys.argv[1:]:
    f,m,b=header(A[s]); g,n,c=header(R+os.path.basename(A[s])); C1={};C2={}
    def get(C,f,m,b,ci):
        if ci not in C:
            cm,o=chunk(chunk_raw(f,m,b,ci)); N=cm['count']; q=np.frombuffer(o['center'][1],np.uint8).reshape(4,3,N); X=np.frombuffer(q.transpose(2,1,0).tobytes(),'<f4').reshape(N,3)
            C[ci]=(X,np.frombuffer(o['child_count'][1],'<u2'),np.frombuffer(o['child_start'][1],'<u4'),np.frombuffer(o['orientation'][1],np.uint8).reshape(N,3),np.cumsum(np.frombuffer(o['rgb'][1],np.uint8).reshape(3,N).astype(np.uint64),1).astype(np.uint8).T)
        return C[ci]
    rng=np.random.default_rng(3); fr=[(0,0)]; bad=0; cnt=0
    for step in range(6000):
        if not fr: break
        i=rng.integers(len(fr)) if step>40 else 0
        a,d=fr.pop(i); P=get(C1,f,m,b,a>>16); Q=get(C2,g,n,c,d>>16); x,y=a&65535,d&65535; cnt+=1
        if not (np.array_equal(P[0][x],Q[0][y]) and P[1][x]==Q[1][y] and np.array_equal(P[3][x],Q[3][y]) and np.array_equal(P[4][x],Q[4][y])): bad+=1; continue
        k=int(P[1][x])
        for j in range(k): fr.append((int(P[2][x])+j,int(Q[2][y])+j))
        if len(C1)>24: C1.clear()
        if len(C2)>48: C2.clear()
    print(s,'nodes compared',cnt,'bad',bad)
