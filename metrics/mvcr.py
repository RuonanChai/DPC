import numpy as np
def _union(iv):
    iv=sorted(iv); n=0; cur=-1
    for a,b in iv:
        a=max(a,cur) if cur>=0 else a
        if b>a: n+=b-a
        cur=max(cur,b)
    return n
def coverage_steps(up,evict,E,counts):
    """up: [chunk,off,count,t_upload,t_gpu]; evict: [t,chunk]. Returns sorted step list [(t,c)] with c right-continuous."""
    ev=[(u[4],0,u) for u in up if u[0] in E]+[(e[0],1,e) for e in evict if e[1] in E]; ev.sort(key=lambda z:(z[0],z[1])); R={c:[] for c in E}; frac={c:0. for c in E}; steps=[(-np.inf,0.)]; s=0.
    for t,k,x in ev:
        c=x[1] if k else x[0]
        if k: 
            R[c]=[]; new=0.
        else:
            n=counts.get(c,65536); R[c].append((x[1],min(x[1]+x[2],n))); new=min(1.,_union(R[c])/n)
        s+=new-frac[c]; frac[c]=new; steps.append((t,s/len(E)))
    return steps
def zoh_mean(steps,t0,w=2000.):
    if w<=0: raise ValueError('window')
    t=np.array([x[0] for x in steps]); v=np.array([x[1] for x in steps]); i=np.searchsorted(t,t0,'right')-1; cur=v[i]; area=0.; p=t0
    for tt,vv in zip(t[i+1:],v[i+1:]):
        if tt>=t0+w: break
        area+=cur*(tt-p); p=tt; cur=vv
    return float((area+cur*(t0+w-p))/w)
def mvcr(R,E,ts=3000.,w=2000.,counts=None):
    """returns dict with status; never returns a number when a gate fails"""
    o=dict(settle_ms=ts,window_ms=w,n_eligible=len(E) if E else 0)
    if not E: return dict(o,status='INVALID(empty denominator)',MVCR=None)
    F=R['frames']; T=np.array([f[0] for f in F])
    if T[-1]<ts+w: return dict(o,status='CENSORED(window not covered)',MVCR=None)
    m=(T>=ts)&(T<=ts+w); 
    if m.sum()<2 or np.diff(np.concatenate([[ts],T[m],[ts+w]])).max()>250: return dict(o,status='INVALID(frame gap>250ms)',MVCR=None)
    if len(F[0])>=14:
        P=np.array([f[11:14] for f in F],float); mm=(T>=ts+20)&(T<=ts+w); dev=np.abs(P[mm]-P[mm][0]).max(); i=np.searchsorted(T,ts-200); mov=np.linalg.norm(P[np.searchsorted(T,ts-50)]-P[i])
        o.update(hold_max_dev=float(dev),motion_before=float(mov))
        if dev>1e-9 or mov<1e-6: return dict(o,status='INVALID(settle gate)',MVCR=None)
    else: return dict(o,status='INVALID(no pose log)',MVCR=None)
    st=coverage_steps(R['O']['up'],R['O']['evict'],set(E),counts or {}); c=[x[1] for x in st]
    if min(c)<-1e-12 or max(c)>1+1e-9: return dict(o,status='INVALID(c out of [0,1])',MVCR=None)
    z=lambda x: st[max(i for i in range(len(st)) if st[i][0]<=x)][1]
    return dict(o,status='OK',MVCR=zoh_mean(st,ts,w),c_at_settle=z(ts),c_at_end=z(ts+w),n_steps=len(st)-1)
