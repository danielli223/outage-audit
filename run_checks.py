"""Read-only, reproducible checks for the aggregate outage report study."""
from pathlib import Path
from hashlib import sha256
import sys,subprocess,os,tempfile,shutil
home=Path(__file__).resolve().parent
base=home/'outage-replay'
sampled=home/'outage-verifier'
extra=base/'cycle-2/evidence'
paired=base/'revision/paired-repair'
def run(folder,args,expected=None):
    env=os.environ.copy()
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):env[k]='1'
    p=subprocess.run(['nice','-n','15',sys.executable,'-B',*map(str,args)],check=True,cwd=folder,env=env,stdout=subprocess.PIPE,text=True,timeout=300)
    if expected:assert p.stdout==(folder/expected).read_text(),expected
    print('Matched',args[0],expected if expected else (p.stdout.strip().splitlines() or ['ok'])[-1],flush=True)
def check():
    assert __debug__ and sys.version_info>=(3,11)
    files=(home/'SHA256SUMS').read_text().splitlines()
    for row in files:
        h,p=row.split('  ',1)
        assert sha256((home/p).read_bytes()).hexdigest()==h,p
    print('Verified',len(files),'files.',flush=True)
    run(sampled,['verify.py','--paced'],'expected.txt')
    run(paired/'exact',['verify.py','fit-03'],'exact.csv')
    run(paired/'exact',['clock.py','pairs.json.gz','fit-03'],'elapsed.csv')
    run(paired/'exact',['coverage.py'],'coverage.txt')
    run(paired/'exact',['audit.py'],'audit.txt')
    run(base/'revision/exact-originality',['visible.py'],'visible-01.txt')
    run(paired/'transfer',['audit_tables.py'])
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        run(tmp,[base/'revision/repair-7/continuous.py'])
        assert (tmp/'continuous.csv').read_bytes()==(base/'revision/repair-7/continuous.csv').read_bytes()
        run(extra,['check_ticks.py',tmp,tmp])
        shutil.copytree(extra/'tables-01',tmp/'tables-01')
        run(extra,['tabulate_checks.py',tmp/'tables-01'])
        assert (tmp/'strata.csv').read_bytes()==(extra/'strata.csv').read_bytes()
        run(extra,['halving.py',tmp,tmp/'half'])
        assert (tmp/'half/half.csv').read_bytes()==(extra/'half-01/half.csv').read_bytes()
        run(extra,['dated.py',tmp,tmp/'dated'])
        for name in ['dated.csv','summary.csv']:
            assert (tmp/'dated'/name).read_bytes()==(extra/'dated-01'/name).read_bytes()
        run(extra,['check_linkage.py'])
        run(extra,['six_exact.py','check','six-exact-01'],'six-exact-01.log')
        run(extra,['pair_transfer.py','check','pair25-01'],'pair25-01.log')
        run(extra,['treated-offline.py','check','treated-inputs-01','treated-01'],'treated-offline-01.log')
        run(extra,['correction.py',tmp/'correction'],'correction-01.log')
        for name in ['detail.csv','summary.csv']:
            assert (tmp/'correction'/name).read_bytes()==(extra/'correction-01'/name).read_bytes()
        run(extra,['elapsed_v2.py','check','elapsed-01'],'elapsed-01.log')
        run(extra,['release_v2.py',tmp/'release2'],'release-02.log')
        for name in ['margin.csv','recurrence.csv','suppression.csv','suppression-detail.csv']:
            assert (tmp/'release2'/name).read_bytes()==(extra/'release-02'/name).read_bytes()
        run(extra,['losses.py',tmp/'losses.csv'])
        assert (tmp/'losses.csv').read_bytes()==(extra/'losses-01.csv').read_bytes()
        run(extra,['prior_scores.py',tmp/'cmp'],'comparisons-03.log')
        run(extra,['elapsed_singles.py',tmp/'cmp'],'age-limits-02.log')
        for name in ['scores.csv','boundary.csv','age-limits.csv']:
            assert (tmp/'cmp'/name).read_bytes()==(extra/'comparisons-03'/name).read_bytes()
        run(extra,['dated_single.py',tmp,tmp/'dated2'])
        for name in ['dated.csv','summary.csv']:
            new=(tmp/'dated2'/name).read_bytes()
            assert new==(extra/'dated-02'/name).read_bytes()
            prev=(tmp/'dated'/name).read_bytes()
            assert [v for v in new.splitlines() if b',twelve,' not in v]==prev.splitlines()
    print('Matched sampled and continuous certificates, annual summaries, exploratory order constraints, single-age witnesses, transfer and treated-input optimization, median correction, daily prices, dated queries, identifier variants, source multiplicity checks, shifted objectives, withheld cells, loss tables, strata, prior offsets, operator quotas, adjacent cohorts and elapsed single-age witnesses. No raw source acquisition or operational validation.',flush=True)
if __name__=='__main__':check()
