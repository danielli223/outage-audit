"""Recreate the central counts, matched movements and joint result from raw outputs."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse,csv,json,hashlib,itertools


def sha(p):
    with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def read(folder,name):
    p=folder/(name+'.csv')
    files=[p] if p.exists() else sorted((folder/name).glob('*.csv'))
    if not files:raise FileNotFoundError(name)
    for q in files:
        with q.open(encoding='utf-8') as f:
            yield from csv.DictReader(f)


def label(T,l,u):
    if T<=0:return None
    return 'reject' if l*100>10*T else 'accept' if u*100<=10*T else 'abstain'


def check(folder,output):
    assert __debug__
    done=json.loads((folder/'complete.json').read_text())
    for f,r in done['files'].items():assert sha(folder/f)==r['sha256']
    meta=json.loads((output/'checksums.json').read_text())
    assert not meta['partial_summaries'] and meta['source_run']==sha(folder/'complete.json')
    for f,h in meta['files'].items():assert sha(output/f)==h,f
    variants=defaultdict(list)
    with (folder/'records.jsonl').open() as stream:
        for line in stream:
            row=json.loads(line)
            variants[row['variant']].append(row)
    base=variants['base']
    for op in sorted({r['op'] for r in base}):
        variants['without_'+op]=[r for r in base if r['op']!=op]
    counts={};joint={};exposure={};links={}
    for name,rows in variants.items():
        tall=Counter();matrix=defaultdict(Counter);ops=defaultdict(set)
        for r in rows:
            t=r['T']
            if not t:continue
            out={'N':True}
            for m in ('stock','flag','exact'):
                a,b,_=r['bounds'][m]['8']
                out[m]=label(t,a,b)!='abstain'
            out['gain']=out['flag'] and not out['stock']
            out['unresolved']=not out['exact']
            L,U,_=r['bounds']['exact']['8']
            out['severe']=(25*L<=2*t and 25*U>3*t)
            out['paired_accept']=r['P']['8']*10<=t
            out['paired_reject']=not out['paired_accept']
            out['new_reject']=out['gain'] and out['paired_reject']
            out['new_accept']=out['gain'] and out['paired_accept']
            assert not (out['stock'] and not out['flag'])
            assert not (out['flag'] and not out['exact'])
            assert not (out['severe'] and out['exact'])
            a,b,_=r['bounds']['stock']['8']
            lo=r['local']['lower']['demand'];hi=r['local']['upper']['demand']
            out['demand']=out['gain'] and label(t,a+lo,b-hi)!='abstain'
            fl,fu,fb=r['bounds']['flag']['8']
            out['removed']=out['gain'] and label(t,fl-lo,fu+hi)!='abstain'
            if out['gain']:
                _,eu,eb=r['bounds']['exact']['8']
                direction='reject' if out['paired_reject'] else 'accept'
                key=(direction,str(out['demand']),label(t,fb,fu),label(t,eb,eu))
                assert label(t,fl,fu)==direction
                local=r['local']['lower' if direction=='reject' else 'upper']
                matrix[key].update(keys=1,cell_T=t,W=U-L,local_W=local['width'],
                                   W_ge4=int(25*(U-L)>=t),local_W_ge4=int(25*local['width']>=t))
                ops[key].add(r['op'])
            for metric,hit in out.items():
                if hit:
                    tall[metric]+=1
                    tall[metric+'_T']+=t
            tall['T']+=t
        for key in matrix:matrix[key]['cell_ops']=len(ops[key])
        counts[name]=tall
        joint[name]=matrix
        exposure[name]=(tall['N'],tall['T'])
    verified=Counter()
    seen=set()
    for r in read(output,'sampled-criteria'):
        name=r['variant']
        assert name not in seen
        seen.add(name)
        for metric in ('N','T','paired_accept','paired_reject','stock','flag','gain','new_reject','new_accept',
                       'unresolved','severe','demand','removed'):
            for k in [metric]+([metric+'_T'] if metric+'_T' in r else []):
                assert int(r[k])==counts[name][k],(name,k,r[k],counts[name][k])
                verified['key_and_exposure_counts']+=1
        assert int(r['certificate_errors'])==0
    assert seen==set(variants),(seen^set(variants))
    seen=set()
    for r in read(output,'sampled-joint'):
        name=r['variant']
        key=tuple(r[k] for k in ('direction','demand_suffices','flag_block','exact_block'))
        assert (name,key) not in seen
        seen.add((name,key))
        for k in ('keys','cell_T','cell_ops','W','local_W','W_ge4','local_W_ge4'):
            assert int(r[k] or 0)==joint[name][key][k],(name,key,k)
            verified['joint_entries']+=1
    for name in variants:
        for key in itertools.product(('accept','reject'),('True','False'),
                                     ('accept','reject','abstain'),('accept','reject','abstain')):
            assert (name,key) in seen,(name,key)
    for r in read(output,'sampled-coverage'):
        assert int(r['N'])==sum(int(r[x]) for x in ('accept','reject','abstain'))
        assert int(r['T'])==sum(int(r[x+'_T']) for x in ('accept','reject','abstain'))
        assert not (int(r['false_accept']) or int(r['false_reject']))
        verified['coverage_rows']+=1
        if r['hours']=='8' and r['p']=='10' and r['variant'] in variants:
            assert (int(r['N']),int(r['T']))==exposure[r['variant']],r['variant']
            if r['variant'] in ('base','relaxed'):links[r['variant'],r['method']]=int(r['settled'])
    for r in read(output,'cost-frontier'):
        assert int(r['settled'])==links[r['variant'],r['field']]
        verified['frontier_links']+=1
    for r in read(output,'benefit-transfer'):
        if r['group']=='new_flag' and r['direction']=='all':
            assert int(r['right'])+int(r['wrong'])==counts[r['variant']]['gain']
            verified['grid_links']+=1
    print('PASS',len(variants),'populations including pooled targets and operator deletions')
    print('Reconciled',dict(verified),'across',len(meta['files']),'hash-verified outputs')
    return verified


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('output',type=Path)
    a=ap.parse_args()
    check(a.folder,a.output)
