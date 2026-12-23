"""Independent direct sampled rows, including threshold-aligned starts and tails."""
from receiver import *
from evaluate import treatments
import pandas as pd
if __name__=='__main__':
    preflight()
    rng=np.random.default_rng(1200922)
    for m in (15,30):
        step=m*60000
        k=60//m
        for year in (2024,2025):
            row=[]
            J=(366 if year==2024 else 365)*24*k
            for window in (0,J-100):
                for i in range(50):
                    s=int(rng.integers(70))+window
                    e=s+int(rng.integers(1,100))
                    row.append((s*step+int(rng.choice([0,1,100])),e*step,int(rng.integers(1,20))))
            row.extend([(J*step-1,(J+10*k)*step,1),(1,2,500)])
            s,e,w=[np.array(v,dtype='i8') for v in zip(*row)]
            x,r,j,z,a,q,vis=grid(s,e,w,year,m)
            assert j==J
            t=np.arange(len(x))*step
            for age,reported in [(0,x),(6,z),(8,q),(12,a)]:
                truth=sum(c*((t>=p+3600000*age)&(t<f)) for p,f,c in row)
                assert np.array_equal(truth,reported)
            C=sum((f-p)*c for p,f,c in row)
            E=sum(max(0,f-p-28800000)*c for p,f,c in row)
            B=clocks(x,z,a,k*2,J,q,C,E,m)
            stress_=stress(x,z,a,k*2,J,q,vis,m)
            for age in (6,12):
                mass=sum(c for p,f,c in row if p%step==0 and f-p>3600000*age)
                assert mass==stress_['physical_'+str(age)+'_weight']
            for fam in ('physical','sampled'):
                for name in ('six','both'):
                    L,U=stress_[fam+'_'+name]
                    assert L<=int(q.sum())<=U
            aux,_=points(x,r,J,8*k,int(q.sum()))
            print(year,m,'synthetic age, exposure, carry, stress checks passed',guard())
    df=pd.DataFrame([(0,1,1,1),(0,1,1,1),(0,1,1,2),(0,3,1,1),(0,1,1,0),(0,1,1,0)],
                     columns=['s','e','w','order'])
    assert [len(g) for n,g in treatments(df,True)]==[6,6,2,5,3]
    print('synthetic filters passed',guard())
