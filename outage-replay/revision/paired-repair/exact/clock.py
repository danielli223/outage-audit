"""Construct and verify opposite elapsed outcomes for a single grid at a time."""
from verify import input_rows,root,age,histories,replay,guard,generate,here
from collections import Counter
from pathlib import Path
import csv,gzip,json,hashlib,sys

def timing(runs,m,D,long):
    # Seconds. Same construction as the earlier five positive checks.
    step=m*60
    J=366*1440//m
    b=480//m
    total=excess=0
    ceil=lambda u:(u+step-1)//step
    for i,j,w in runs:
        if long and j-i>=b:
            s=max(0,(i-1)*step+1)
            e=j*step-1
        else:
            s=max(0,i*step-1)
            e=(j-1)*step+1
        assert 0<=s<J*step and s<e and w>0
        assert ceil(s)==i and ceil(e)==j
        for h in (1,3,6,8,12,24,48):assert ceil(s+3600*h)==i+60*h//m
        total+=w*(e-s)
        excess+=w*max(0,e-s-28800)
    slack=D-total
    assert slack>=0
    # Add full invisible intervals evenly to all start-year gaps,
    # plus one shorter interval in the first gap as needed.
    full,part=divmod(slack,step-2)
    common,extra=divmod(full,J)
    for t in range(J):
        count=common+(t<extra)
        if count:
            s=t*step+1
            e=(t+1)*step-1
            assert 0<=s<e<J*step and ceil(s)==ceil(e) and 0<e-s<28800
            total+=count*(e-s)
    if part:
        assert 1<1+part<step and ceil(1)==ceil(1+part) and part<28800
        total+=part
    assert total==D
    return excess,slack

def unpack(src):
    if src.suffix=='.gz':
        with gzip.open(src,'rb') as f:data=f.read()
    else:data=src.read_bytes()
    assert hashlib.sha256(data).hexdigest()=='f2403625ab318356a411541fc860097fe73380d39bf25d562ec912ba355c1214'
    pairs=json.loads(data)
    assert set(pairs)==set(input_rows())
    assert sum(map(len,pairs.values()))==42378
    return pairs

def reference(pairs):
    by={}
    with gzip.open(root/'repair-6/cases.csv.gz','rt') as file:
        for r in csv.DictReader(file):
            key=r['key']+'_'+r['minutes']
            s=int(r['tick'])
            by.setdefault(key,[]).append([s,s+int(r['length']),int(r['weight'])])
    common=set(pairs)&set(by)
    assert len(common)==5
    for key in common:assert sorted(by[key])==pairs[key]
    with (age/'refined.csv').open() as f:
        truth={r['key']+'_'+r['minutes']:r for r in csv.DictReader(f)}
    return truth

def original():
    known=input_rows()
    for k,m,(x,r,a) in histories(age/'run-01',only=known):
        key=k+'_'+str(m)
        yield key,{},None,(x.tolist(),a[6].tolist(),a[12].tolist()),known[key]

def main(src,folder=None):
    pairs=unpack(src)
    truth=reference(pairs)
    writer=None
    seen=set()
    for key,board,sets,(x,z,w),row in (generate(folder) if folder else original()):
        m=int(row['m'])
        D=int(row['C_ms'])//1000
        assert D*1000==int(row['C_ms'])
        base=pairs[key]
        replay(base,x,z,w,360//m,366*1440//m)
        assert sum(x)==int(truth[key]['T'])
        assert sum(max(0,j-i-480//m)*v for i,j,v in base)==int(truth[key]['P'])
        short,u=timing(base,m,D,False)
        long,v=timing(base,m,D,True)
        out=dict(key=key,D=D,E_ms=int(row['E_ms']),short=short,long=long,
            filler_short=u,filler_long=v,original_opposite=int(10*short<=D<10*long))
        if sets:
            low,u=timing(sets['L_shift'],m,D,False)
            high,v=timing(sets['U_shift'],m,D,True)
            assert board['L_shift_exact']*m*60<=low<=high<=board['U_shift_exact']*m*60
            out.update(reassigned_short=low,reassigned_long=high,
                filler_low=u,filler_high=v,reassigned_opposite=int(10*low<=D<10*high),
                result='opposite' if 10*min(short,low)<=D<10*max(long,high) else board['shift_after'])
        if writer is None:
            writer=csv.DictWriter(sys.stdout,fieldnames=list(out),lineterminator='\n')
            writer.writeheader()
        writer.writerow(out)
        seen.add(key)
        guard(64<<20)
    assert seen==set(pairs)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
