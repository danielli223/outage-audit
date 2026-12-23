"""Generate exact endpoint candidates. No interval or solver status is accepted on trust."""
from joint import cases,peel,intervals,build,solve,components,combine,histories,age,guard,np,scipy
import json,sys,gzip
from pathlib import Path
def go():
    dest=Path(sys.argv[1])
    dest.mkdir(exist_ok=False)
    known=cases()
    assert len(known)==18
    print('Python',sys.version.split()[0],'NumPy',np.__version__,'SciPy',scipy.__version__)
    for k,m,(x,r,a) in histories(age/'run-01',only=known):
        key=k+'_'+str(m)
        g=360//m;J=366*1440//m
        fixed,cap,mid=peel(x,a,g,J)
        I,E=intervals(cap,mid,g,J)
        guard(180<<20)
        if max(b-a for a,b in components(I,E,g))>18000:
            print('capacity limit',key,len(I),flush=True)
            continue
        row={}
        for field,sign,off in [('L',1,0),('U',-1,0),('L_shift',1,1),('U_shift',-1,-1)]:
            lag=120//m+off
            parts=[]
            for a0,b0 in components(I,E,g):
                i,j=I[a0:b0],E[a0:b0]
                mat=build(i,j,cap,mid,g,J)
                parts.append(solve(i,j,cap,mid,g,J,mat,sign,lag))
                del mat
                guard(120<<20)
            sol=combine(parts,cap,mid,g,J)
            if 'opt' in sol:
                sol['total']=sol['opt']+sum((e-s-g-lag)*c for s,e,c in fixed)
                assert (sol['total']-int(known[key][field]))*sign>=0
            row[field]=sol
            guard(120<<20)
        with gzip.open(dest/(key+'.json.gz'),'xt') as f:
            json.dump(row,f,separators=(',',':'))
        print(key,len(I),*[str(known[key][f])+'->'+str(v.get('total',v.get('failure'))) for f,v in row.items()],guard(),flush=True)
if __name__=='__main__':go()
