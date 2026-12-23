"""Exploratory refinement. Only the stated threshold counts enter clock()."""
from limits import preflight,guard
from decode import histories
import csv,json,sys
from pathlib import Path
import numpy as np
from bounds import lag,extreme
from windows import trailing

def clock(x,J,k,a6,a12,a3=None):
    b=a6-a12
    l=extreme(a12[::-1],4*k+1,True)[::-1]
    if a3 is not None:
        l=np.maximum(l,a6-lag(extreme(a3-a6,k+1),2*k))
        l[J+8*k:]=x[J+8*k:]
    u0=np.minimum(extreme(a6,2*k+1),a12+extreme(b,2*k+1))
    u=np.minimum(u0,extreme(x,2*k+1)-lag(b,-4*k))
    assert np.all((0<=l)&(l<=u)&(u<=x))
    return l,u,u0

def check(x,r,k,a,row):
    J=366*24*k
    l,u,u0=clock(x,J,k,a[6],a[12],a[3])
    l2,u2,_=clock(x,J,k,a[6],a[12])
    assert np.array_equal(u,u2) and np.all(l>=l2)
    assert row['bounds']['lag3']==[int(l.sum()),int(u0.sum())]
    T=row['T']
    P=row['P']
    assert int(x.sum())==T and int(l.sum())<=P<=int(u.sum())
    winmin=np.lib.stride_tricks.sliding_window_view(np.pad(x,(2*k,0)),2*k+1).min(axis=1)
    future=np.r_[(a[6]-a[12])[4*k:],np.zeros(4*k,dtype=np.int64)]
    assert np.array_equal(u,np.minimum(u0,winmin-future))
    # The joint calculation uses starts, ends and the individual adjacent-window constraints.
    m=np.minimum(np.r_[np.int64(0),x[:-1]],x)
    pairs={'two':(l2,u),'three':(l,u)}
    for name,ell,cap in [('flag',np.where(m==r,m,0),m-(m>r)),('exact',r,r)]:
        ends=np.r_[x[:-1]-ell[1:],x[-1]]
        starts=x-ell
        joint_l=np.maximum(l,x-trailing(starts,8*k))
        joint_u=np.minimum.reduce([u,extreme(cap,8*k),
                   lag(a[12],-4*k)+trailing(ends[::-1],4*k)[::-1],
                   a[12]+lag(trailing(starts,4*k),8*k)])
        pairs[name]=(joint_l,joint_u)
    out=dict(key=row['key'],minutes=row['minutes'],T=T,P=P,continuous_reject=int(row['continuous_reject']))
    for name,(L,U) in pairs.items():
        assert (L<=U).all() and int(L.sum())<=P<=int(U.sum())
        out[name+'_L']=int(L.sum())
        out[name+'_U']=int(U.sum())
    return out

def summarize(rows,ref):
    total=sum(r['T'] for r in rows)
    def d(T,L,U):
        return 'R' if 10*L>T else 'A' if 10*U<=T else '?'
    out={}
    for name in ['two','three','flag','exact']:
        measures=[]
        for r in rows:
            T=r['T']
            L,U=r[name+'_L'],r[name+'_U']
            refrow=ref[r['key'],r['minutes']]
            label=d(T,L,U)
            assert label=='?' or (label=='A')==(10*r['P']<=T)
            exact=d(T,*refrow['bounds']['exact'])
            old=d(T,*refrow['bounds']['tight'])
            severe=100*refrow['bounds']['exact'][0]<=8*T and 100*refrow['bounds']['exact'][1]>12*T
            measures.append((label,T,r['continuous_reject'],exact,old,severe,U-L,r['key']))
        known=[z for z in measures if z[0]!='?']
        exposure=sum(z[1] for z in known)
        out[name]=dict(T=total,n=len(measures),settled=len(known),accept=sum(z[0]=='A' for z in known),
            reject=sum(z[0]=='R' for z in known),settled_T=exposure,pct_T=round(100*exposure/total,6),
            continuous_FA=sum(z[0]=='A' and z[2] for z in known),continuous_FR=sum(z[0]=='R' and not z[2] for z in known),
            vs_exact_gain=sum(z[3]=='?' for z in known),vs_exact_loss=sum(z[3]!='?' and z[0]=='?' for z in measures),
            vs_tight_gain=sum(z[4]=='?' for z in known),vs_tight_loss=sum(z[4]!='?' and z[0]=='?' for z in measures),
            severe_resolved=sum(z[5] for z in known),width=sum(z[6] for z in measures),
            unknown=[z[7] for z in measures if z[0]=='?'])
    return out

def main(root,dest):
    preflight()
    rows={(r['key'],r['minutes']):r for r in map(json.loads,(root/'screen.jsonl').open())}
    tests=[]
    for key,m,(x,r,a) in histories(root):
        tests.append(check(x,r,60//m,a,rows[key,m]))
        guard()
    assert len(tests)==len(rows)==472
    with dest.open('x') as f:
        w=csv.DictWriter(f,fieldnames=list(tests[0]))
        w.writeheader()
        w.writerows(tests)
    print(json.dumps({m:summarize([r for r in tests if r['minutes']==m],rows) for m in (15,30)},indent=2))
    print(guard(),file=sys.stderr)
if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
