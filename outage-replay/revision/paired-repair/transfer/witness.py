"""Retest the specific singleton and complete-input constructions on treated keys."""
from collections import Counter
import numpy as np
from screen import _profile

def check(key,m,x,r,J,vis,T,P,pair):
    _,s,e,w=vis
    k=60//m
    n=len(x)
    orig=Counter()
    for i,j,c in zip(s.tolist(),e.tolist(),w.tolist()):
        orig[i,j]+=c
    def series(rows):
        triples=[(i,j,v) for (i,j),v in rows.items() if v]
        assert triples and all(0<=i<j<=n and i<=J and v>0 for i,j,v in triples)
        a,b,c=np.array(triples,dtype=np.int64).T
        return lambda g:_profile(n,a,b,c,g)
    A=series(orig)
    assert np.array_equal(A(0),x) and np.array_equal(A(1),r)
    answers=[]
    def log(name,candidate,ages):
        reason='present'
        value=None
        if candidate is not None:
            B=series(candidate)
            assert np.array_equal(B(0),x)
            for g in ages:assert np.array_equal(B(g),A(g))
            value=int(B(8*k).sum())
            flip=(10*value>T)!=(10*P>T)
        else:
            reason='original swap runs missing'
            flip=False
        answers.append(dict(probe=name,T=T,P=P,alternate=value,flips=int(flip),pair=pair,reason=reason))
    if key=='K0103' and m==15:
        changed=orig.copy()
        for i,j,a,b in ((796,805,35,30),(21347,21352,30,42)):
            if not(changed[i,i+a]>0 and changed[j,j+b]>0):
                changed=None
                break
            changed[i,i+a]-=1
            changed[j,j+b]-=1
            changed[i,j+b]+=1
            changed[j,i+a]+=1
        log('all_and_carries',changed,[1,k,3*k,6*k,12*k,24*k,48*k])
    if key=='K0153':
        for age in (1,3,6):
            g=age*k
            z=A(g)
            stack=[]
            alt=Counter()
            for j in np.flatnonzero(np.diff(np.r_[0,z,0])).tolist():
                now=int(z[j]) if j<n else 0
                old=int(z[j-1]) if j else 0
                if now>old:stack.append([j-g,now-old])
                while old>now:
                    start,count=stack.pop()
                    use=min(old-now,count)
                    alt[start,j]+=use
                    if use<count:stack.append([start,count-use])
                    old-=use
            assert not stack
            spare=x-series(alt)(0) if alt else x.copy()
            assert np.all(spare>=0)
            for j in np.flatnonzero(spare[:J]).tolist():alt[j,j+1]+=int(spare[j])
            for j in range(J,n):
                val=int(spare[j])-(int(spare[j+1]) if j+1<n else 0)
                assert val>=0
                if val:alt[J,j+1]+=val
            log('age'+str(age),alt,[g])
    if key=='K0048':
        assert not x[J:].any()
        alt=Counter()
        for (i,j),c in orig.items():
            if j-i>12*k:alt[i,j]+=c
            else:
                for t in range(i,j):alt[t,t+1]+=c
        log('age12_24_48',alt,[12*k,24*k,48*k])
    return answers
