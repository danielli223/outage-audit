"""Small exact untrained controls, including invisible and non-grid-aligned runs."""
from models import *
from itertools import combinations, product
from functools import lru_cache
from random import Random


def brute(x,carry,b,mode):
    """Explicit uniform assignments of unit survivors, restricting tie sets by age."""
    @lru_cache(None)
    def go(j,ages):
        if j==len(x):return Fraction(0)
        options=list(combinations(ages,carry[j]))
        if mode!='exchangeable':
            target=(max if mode=='old' else min)(sum(a>1 for a in z) for z in options)
            options=[z for z in options if sum(a>1 for a in z)==target]
        def term(z):
            new=tuple(sorted(tuple(a+1 for a in z)+(1,)*(x[j]-len(z))))
            return sum(a>b for a in new)+go(j+1,new)
        return sum(map(term,options))/len(options)
    return go(0,())


assert expectation(np.array([1,2,1]),np.array([0,1,1]),2)==.5
count=0
for x in product(range(3),repeat=4):
    m=(0,)+tuple(map(min,x,x[1:]))
    for carry in product(*(range(t+1) for t in m)):
        for b in (2,3):
            X,R=np.array(x),np.array(carry)
            est=[expectation(X,R,b),age_policy(R,X,b,True),age_policy(R,X,b,False)]
            for val,mode in zip(est,['exchangeable','old','new']):
                assert abs(float(brute(x,carry,b,mode))-val)<1e-13
                count+=1
    guard(16<<20)
print('Expected counts by enumeration',count,guard())
random=Random(81)
cases=0
for i in range(90):
    a=[(random.randrange(0,122),random.randrange(1,190),random.randrange(1,6)) for j in range(5)]
    # Tuples denote first time, duration, weight in eighths of one tick.
    X=np.array([sum(w for s,d,w in a if s<=8*t<s+d) for t in range(44)],dtype=np.int64)
    R=np.array([sum(w for s,d,w in a if s<=8*(t-1)<8*t<s+d) for t in range(44)],dtype=np.int64)
    for b in (2,4,8,16,32):
        C=sum(d*w for s,d,w in a)
        E=sum(max(0,d-8*b)*w for s,d,w in a)
        for lo,hi in alternatives(X,R,16,b).values():
            L,U,Lp,Um,contrast,short=envelopes(X,lo,hi,b)
            assert 8*Lp<=E<=8*Um and 10*E-C<=8*contrast
            if short: assert 10*E<=C
            cases+=1
    if i%10==0:guard(16<<20)
print('Random weighted continuous tests',cases)
for h in (4,2):
    x=np.ones(20*h,dtype=np.int64)
    x[7*h:10*h]=0
    r=np.minimum(x,np.r_[np.int64(0),x[:-1]])
    _,_,Lp,Um,_,_=envelopes(x,r,r,8*h)
    assert Lp==2*h-1 and Um==2*h+1
    print('17-hour control',h,'ticks/hour',Lp,Um,17*h,label(Lp,Um,17*h))
assert 10*4>36 and 10*4<=36+10/2
print('Hidden-run control reverses continuous decision. Checks passed',guard())
