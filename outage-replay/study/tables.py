"""Sampled decision tables for the frozen SysCon study. Call emit(panel, out)."""
from collections import defaultdict
from itertools import product
from pathlib import Path
import resource
import sys

from report_core import (Key, Writer, HOURS, LEVELS, ADJ, AGES, MASKS, CLASSES,
                         OUTCOMES, check, frac, verdict, crossings)
from report_summary import coverage, estimates, pairs, mass
from report_diagnostics import evaluate, increments


def operator_comparison(write,base,pooled):
    """Apply the policy after summing within-group endpoints, never vote on labels."""
    by_op = defaultdict(list)
    for k in base:
        by_op[k.op].append(k)
    check(set(by_op)=={k.op for k in pooled} and len(pooled)==len(by_op),'operator census')
    totals = defaultdict(list)
    methods = ['paired',*ADJ,*AGES,*MASKS]
    for k in pooled:
        items = by_op[k.op]
        check(k.T==mass(items) and k.P==sum(z.P for z in items),'operator target differs')
        for m in methods:
            L = sum(z.intervals[m][0] for z in items)
            U = sum(z.intervals[m][1] for z in items)
            a,b = k.intervals[m]
            left,right = verdict(L,U,k.T,10),k.labels[m]
            check(0<=L<=k.P<=U<=k.T and left in (k.truth,'abstain'),'false summed certificate')
            write('operator-cases',dict(operator=k.op,method=m,keys=len(items),eligible=sum(z.T>0 for z in items),
                T=k.T,P=k.P,paired=k.truth,sum_L=L,sum_U=U,pooled_L=a,pooled_U=b,
                sum_label=left,pooled_label=right,width_change=b-a-(U-L),
                sum_only=left in CLASSES and right=='abstain',
                pooled_only=right in CLASSES and left=='abstain'))
            if k.T:
                totals[m,left,right].append(k)
    n = sum(k.T>0 for k in pooled)
    T = mass(pooled)
    for m,i,j in product(methods,OUTCOMES,OUTCOMES):
        items = totals[m,i,j]
        write('operator-changes',dict(method=m,sum_label=i,pooled_label=j,
              operators=len(items),cell_T=mass(items),N=n,T=T,
              fraction=frac(len(items),n),weighted=frac(mass(items),T)))
    for m in methods:
        cells = [k for i,j in product(OUTCOMES,repeat=2) for k in totals[m,i,j]]
        check(len(cells)==n and mass(cells)==T,'operator transition partition')
        lost = [k for i in CLASSES for k in totals[m,i,'abstain']]
        gained = [k for i in CLASSES for k in totals[m,'abstain',i]]
        pooled_done = [k for k in cells if m in k.settled]
        summed = len(pooled_done)+len(lost)-len(gained)
        weight = mass(pooled_done)+mass(lost)-mass(gained)
        write('operator-summary',dict(method=m,N=n,T=T,sum_settled=summed,sum_settled_T=weight,
            pooled_settled=len(pooled_done),pooled_settled_T=mass(pooled_done),
            sum_only=len(lost),sum_only_T=mass(lost),pooled_only=len(gained),pooled_only_T=mass(gained),
            change_pp=frac(100*(len(gained)-len(lost)),n),change_weighted_pp=frac(100*(mass(gained)-mass(lost)),T)))


def relaxed_comparison(write,base,relaxed):
    old = {k.key:k for k in base}
    check(set(old)=={k.key for k in relaxed},'relaxed keys')
    for k in relaxed:
        z = old[k.key]
        check((z.op,z.T,z.P)==(k.op,k.T,k.P) and k.intervals['stock'][0]==0,'relaxed target')
        for m in ADJ:
            reference = 'stock_block' if m.endswith('_block') else 'stock'
            l,u = z.intervals[m]
            a,b = k.intervals[m]
            check(a<=l and b==u,'relaxed support must nest')
            write('relaxed',dict(key=k.key,operator=k.op,method=m,T=k.T,P=k.P,
                  reference=reference,
                  stock_gain_before=(m in z.settled and reference not in z.settled) if k.T else None,
                  stock_gain_after=(m in k.settled and reference not in k.settled) if k.T else None,
                  original=z.labels[m],relaxed=k.labels[m],original_width=u-l,relaxed_width=b-a,
                  width_change=b-a-(u-l),width_fraction_change=frac(b-a-(u-l),k.T),
                  original_M=z.r['M'],relaxed_M=k.r['M']))


def show(x):
    if x is None:
        return 'undefined'
    if type(x) is bool:
        return 'PASS' if x else 'MISS'
    if isinstance(x,float):
        return f'{x:.5f}'
    return str(x)


class Audit:
    def __init__(self,write):
        self.write = write
        self.baseline = {}
        self.results = {}
        self.tests = []
        self.details = []
        self.differences = defaultdict(list)
        self.write.start('changes',('variant','family','setting','measure','base','current','change'))

    def record(self,name,data):
        if (data.get('variant')=='base' and data.get('hours')==8 and data.get('p')==10):
            if name in ('coverage','accuracy','subsets'):
                self.details.append((name,data))
            if name=='intersections' and data['direction']=='all':
                self.details.append((name,data))
            if name=='joint' and data['keys']:
                self.details.append((name,data))
            if name=='ranks' and data['subset'] in ('all','high_overlap'):
                self.details.append((name,data))
            if name=='pairs' and data['subset'] in ('all','high_overlap') and (
                    data['B']==data['A']+'_block' or
                    data['A']=='flag' and data['B'] in ('uniform','reserved','dyadic','sqrt') or
                    data['A'] in ('flag','exact') and data['B'] in AGES):
                self.details.append((name,data))
        self.write(name,data)

    def contrast(self,row,field,index,unit):
        v = row['variant']
        if unit=='operator':
            return
        sign = (*index,field)
        new = row[field]
        if v=='base':
            check(sign not in self.baseline,'duplicated comparison')
            self.baseline[sign] = new
            if index[0]=='criterion':
                self.tests.append(field)
        else:
            old = self.baseline[sign]
            if old!=new:
                changed = ('undefined' if old is None or new is None else
                           ('ranking' if type(new) is str else ('gained' if new else 'lost')))
                self.write('changes',dict(variant=v,family=index[0],setting='|'.join(index[1:]),
                    measure=field,base=old,current=new,change=changed))
                if index[0]=='criterion':
                    self.differences[field].append(v)

    def target(self,records,variant,h,p):
        primary = (h,p)==(8,10)
        unit = 'operator' if variant=='pooled' else 'key'
        default = {'m5':5,'m30':30,'m60':60}.get(variant,15)
        meta = dict(variant=variant,hours=h,p=p,minutes=default,unit=unit)
        all_keys = [Key(r,h,p,primary,variant) for r in records]
        check(all(k.minutes==default for k in all_keys),variant+' cadence')
        check(len({k.key for k in all_keys})==len(records),variant+' duplicate key')
        keys = [k for k in all_keys if k.T]
        methods = ['paired',*ADJ]
        if primary:
            if default in (15,30):
                methods.extend(AGES)
            methods.extend(MASKS)
        expected = set(methods)
        check(all(set(k.labels)==expected for k in all_keys),'missing or extra policy')
        if not variant.startswith('without_'):
            for k in all_keys:
                k.evidence(self.write,meta,primary)
        save = self.record if variant=='base' and primary else self.write
        ref = coverage(save,meta,keys,methods)
        estimates(save,meta,keys)
        pairs(save,meta,keys,ref,primary,self.contrast,unit)
        if primary:
            self.results[variant] = evaluate(save,meta,keys,self.contrast,unit)
        return all_keys

    def ranges(self):
        loo = [r for v,r in self.results.items() if v.startswith('without_')]
        if not loo:
            return
        for field,x in self.results['base'].items():
            if field in ('minutes','p','hours') or type(x) is str:
                continue
            defined = [r for r in loo if r[field] is not None]
            minimum = min((r[field] for r in defined),default=None)
            maximum = max((r[field] for r in defined),default=None)
            def variants(value):
                return '|'.join(r['variant'] for r in defined if r[field]==value)
            self.write('operator-ranges',dict(measure=field,base=x,trials=len(loo),defined=len(defined),
                       minimum=minimum,maximum=maximum,at_min=variants(minimum),at_max=variants(maximum),
                       changes='|'.join(v for v in self.differences.get(field,[]) if v.startswith('without_'))))

    def text(self,out):
        row = self.results['base']
        def value(field):
            return show(row[field])
        with (out/'sampled-summary.txt').open('x',encoding='utf-8') as f:
            def line(message=''):
                print(message,file=f)
            line('Sampled evidence at eight hours, 10%, midnight grid, 15 minutes')
            line('The primary contrast uses base keys. Development records are descriptive only. See sampled-criteria.csv.')
            line(f"{row['N']} eligible keys across {row['operators']} operators, {row['T']} unit-ticks"
                 f" ({row['unit_h']} unit-hours). Paired accept {row['paired_accept']}, reject {row['paired_reject']}.")
            line('No false sampled certificates in checked targets. Undefined answers carry no credit.')
            for field in ('stock','flag','gain','new_accept','new_reject','demand','removed','unresolved','severe'):
                line(f"{field}  {row[field]} keys ({value(field+'_pp')}%), {row[field+'_T']} ticks "
                     f"({value(field+'_weighted_pp')}%), {row[field+'_ops']} operators")
            line(f"Lower increase {row['lower_change']} ticks, upper decrease {row['upper_change']} ticks.")
            line(f"Coverage ceilings  keys {value('ceiling')}, exposure {value('ceiling_T')}.")
            line(f"Width over T  all {value('W_fraction')}, unresolved {value('W_abstain_fraction')}.")
            line(f"Unresolved gap over all T  below {value('below_threshold_pp')} pp, "
                 f"above {value('above_threshold_pp')} pp.")
            line()
            line('Numerical tests only. Validity and practical interpretation require separate review.')
            line('Crossings relative to base include changes to or from undefined. Pooled targets are separate.')
            for field in self.tests:
                changes = ', '.join(self.differences[field]) or 'none'
                line(f'{field}  {value(field)}. Changed variants  {changes}')
            line()
            line('Scope tests on base keys. Each subset needs 30 keys, five operators and a five-point gain.')
            for name,d in self.details:
                if name=='subsets':
                    line(f"{d['subset']}  {d['gain']}/{d['N']} over {d['operators']} operators, "
                         f"{show(d['gain_pp'])} pp  {show(d['subset_screen'])}")
            line()
            line('Joint diagnostics on new decisions. Empty cells appear in sampled-joint.')
            for name,d in self.details:
                if name=='joint':
                    line(f"{d['direction']}, demand suffices {d['demand_suffices']}, "
                         f"flag block {d['flag_block']}, exact block {d['exact_block']}  "
                         f"{d['keys']} keys, {d['cell_ops']} operators, {d['cell_T']} ticks, "
                         f"width fractions {show(d['W_weighted'])} total, {show(d['local_W_weighted'])} local.")
                if name=='intersections':
                    line(f"{d['intersection']}  {d['keys']} keys, {d['cell_ops']} operators, {d['cell_T']} ticks")
            line()
            line('Decisions by method. Columns give accept, reject, abstain and exposure-weighted coverage.')
            for name,d in self.details:
                if name=='coverage':
                    line(f"{d['method']}  {d['accept']}  {d['reject']}  {d['abstain']}  {show(d['C_weighted'])}")
            line()
            line('Forced estimates. Columns give false acceptances, false rejections and mean absolute share error.')
            for name,d in self.details:
                if name=='accuracy':
                    line(f"{d['estimate']}  {d['false_accept']}  {d['false_reject']}  {show(d['mean_abs_share_error'])}")
            line()
            line('Five-point numerical margins against the strongest equal-budget rival. Small subsets stay descriptive.')
            for name,d in self.details:
                if name=='ranks':
                    line(f"{d['subset']}  {d['method']}  {show(d['lead_pp'])} pp  {show(d['clear_5pp'])}")
            line()
            line('Matched calculation margins and selected comparisons. A-only and B-only are key counts.')
            for name,d in self.details:
                if name=='pairs':
                    if d['B']==d['A']+'_block':
                        lead = frac(100*(d['A_only']-d['B_only']),d['N'])
                        line(f"{d['subset']}  {d['A']} over matched block  {show(lead)} pp  {show(d['A_leads_5pp'])}")
                    elif d['subset']=='all':
                        line(f"{d['A']} only {d['A_only']}, {d['B']} only {d['B_only']}")
            line()
            line('See sampled-joint and sampled-intersections for the same-case tests and widths.')
            line('See sampled-coverage, sampled-gains and sampled-accuracy for all decisions and point errors.')
            line('See sampled-changes and sampled-operator-ranges for sensitivities and ranking reversals.')
            line('See sampled-operator-cases, sampled-operator-changes and sampled-operator-summary for pooled targets.')
            line('See the timing, cost and source tables for transfer, pricing and validity checks.')


def emit(panel,out):
    """Do not modify the shared input rows or infer baseline weights for deleted records."""
    out = Path(out)
    check('base' in panel,'missing base')
    # The input panel is already resident. Budget for base, previous and current
    # Key objects, paired sets, buffered writers, and aggregate comparisons.
    resident = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    resident *= 1 if sys.platform=='darwin' else 1024
    projected = max(map(len,panel.values()))*128*1024 + len(panel)*16384 + (16<<20)
    check(resident+projected < 1450*1024**2,'sampled table allocation risk')
    write = Writer(out)
    try:
        # Preserve empty event lists even when no case reaches the criterion.
        names = 'variant hours p minutes unit key operator T P paired'.split()
        write.start('endpoints',names+'exact_L exact_U youngest oldest lower_pp upper_pp width width_fraction severe_8_12 witness_runs_young witness_runs_old'.split())
        write.start('attribution',names+'flag_block exact_block demand_suffices after_removal W local_W W_fraction local_W_fraction W_ge4 local_W_ge4 signed_pp distance_bin'.split()
                    +list(increments({},[])))
        audit = Audit(write)
        base = audit.target(panel['base'],'base',8,10)
        crossings(panel['base'],write)
        for h,p in product(HOURS,LEVELS):
            if (h,p)!=(8,10):
                audit.target(panel['base'],'base',h,p)
        for v,records in panel.items():
            if v=='base':
                continue
            if v.startswith('without_'):
                op = v[len('without_'):]
                check({r['key'] for r in records}=={k.key for k in base if k.op!=op}
                      and any(k.op==op for k in base),'incorrect operator removal')
            data = audit.target(records,v,8,10)
            if v=='pooled':
                operator_comparison(write,base,data)
            if v=='relaxed':
                relaxed_comparison(write,base,data)
        audit.ranges()
        check(write.counts['joint']==36*len(panel),'incomplete joint table')
        check(write.counts.get('crossings',0)==27*len(base),'incomplete menu crossings')
        audit.text(out)
    finally:
        write.close()
