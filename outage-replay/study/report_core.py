"""Audit screened records and write the per-key evidence. No archive access."""
import csv
from pathlib import Path
from statistics import median
from math import fsum

ONE = ('flag', 'balanced', 'small')
THREE = ('uniform', 'reserved', 'dyadic', 'sqrt')
FIELDS = ('stock', *ONE, *THREE, 'exact')
ADJ = (*FIELDS, *(f+'_block' for f in FIELDS))
AGES = ('age_basic', 'age_convex', 'age_tight', 'age_tail')
MASKS = ('demand_only', 'demand_removed')
HOURS = (2, 4, 8, 12, 24)
LEVELS = (5, 10, 20)
CLASSES = ('accept', 'reject')
OUTCOMES = (*CLASSES, 'abstain')
BINS = ('0_to_1', 'over_1_to_2', 'over_2_to_10', 'over_10')


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def frac(n, d):
    return n/d if d else None


def hit(n, d, points):
    return 100*n >= points*d if d else None


def verdict(L, U, T, p):
    if not T:
        return None
    return 'accept' if 100*U <= p*T else ('reject' if 100*L > p*T else 'abstain')


def group(rows):
    return len(rows), sum(k.T for k in rows), len({k.op for k in rows})


def profile(values, total, T, prefix):
    return {prefix:total if values else None,
            prefix+'_mean':frac(fsum(values),len(values)),
            prefix+'_median':median(values) if values else None,
            prefix+'_weighted':frac(total,T)}


class Writer:
    """Stream stable schemas. Split long files before the next row at 4 MiB."""
    def __init__(self, out):
        self.out = Path(out)
        self.files = {}
        self.counts = {}

    def start(self, name, keys):
        if name not in self.files:
            self._open(name,tuple(keys),1)

    def _open(self, name, keys, number):
        base = 'sampled-'+name
        if number == 1:
            path = self.out / (base+'.csv')
        else:
            folder = self.out / base
            folder.mkdir(exist_ok=True)
            if number == 2:
                (self.out/(base+'.csv')).rename(folder/'part-001.csv')
            path = folder/f'part-{number:03d}.csv'
        f = path.open('x',encoding='utf-8',newline='')
        w = csv.writer(f,lineterminator='\n')
        self.files[name] = [keys,number,f,w,w.writerow(keys)]
        self.counts.setdefault(name,0)

    def __call__(self, name, data):
        self.start(name,data)
        keys,number,f,w,size = self.files[name]
        check(tuple(data)==keys, 'inconsistent columns in '+name)
        if size >= 4*1024**2:
            f.close()
            self._open(name,keys,number+1)
            w = self.files[name][3]
        self.files[name][4] += w.writerow(data.values())
        self.counts[name] += 1

    def close(self):
        for _,_,f,_,_ in self.files.values():
            f.close()


class Key:
    """Single target at one horizon and threshold. All input masses are Python ints."""
    def __init__(self, r, h, p, primary, v):
        s = str(h)
        T,P = self.T,self.P = r['T'],r['P'][s]
        key, op = self.key, self.op = r['key'],r['op']
        self.r = r
        self.p = p
        self.h = h
        self.minutes = r['minutes']
        where = f'{v}/{key}/{h}/{p}'
        check(type(T) is int and type(P) is int and 0 <= P <= T, where+' paired')
        self.truth = verdict(P,P,T,p)
        self.delta = 100*P - p*T
        self.bin = BINS[sum(abs(self.delta)>q*T for q in (1,2,10))] if T else None
        self.delta10 = 100*P-10*T
        self.bin10 = BINS[sum(abs(self.delta10)>q*T for q in (1,2,10))] if T else None
        self.near = abs(self.delta10)<=2*T
        self.high = 2*r['overlap_T']>=T
        self.high_P = 2*r['overlap_P']>=r['P']['8'] if r['P']['8'] else None
        self.meta = dict(key=key,operator=op,T=T,P=P,paired=self.truth)
        self.intervals = bounds = {'paired':(P,P)}
        S,R,Bs = r['bounds']['stock'][s]
        X,Y,Bx = r['bounds']['exact'][s]
        self.W = Y-X
        self.severe = 100*X <= 8*T and 100*Y > 12*T
        for f in FIELDS:
            L,U,B = r['bounds'][f][s]
            check(0<=Bs<=B<=Bx and B<=L and S<=L<=X<=P<=Y<=U<=R<=T,where+' nesting '+f)
            bounds[f] = (L,U)
            bounds[f+'_block'] = (B,U)
        if primary:
            if self.minutes in (15,30):
                age = r['age']
                low,high = 0,T
                for name in ('basic','convex','tight'):
                    a,b = age[name]
                    check(low<=a<=P<=b<=high,where+' age nesting')
                    bounds['age_'+name] = (a,b)
                    low,high = a,b
                check(age['sums']['8']==P,where+' age tail')
                bounds['age_tail'] = (P,P)
            fl,fu = bounds['flag']
            lower,upper = (r['local'][x] for x in ('lower','upper'))
            for z,diff in ((lower,fl-S),(upper,R-fu)):
                check(z['total']==diff and 0<=z['demand']<=z['slack']<=diff
                      and 0<=z['both']<=diff and 0<=z['positive']<=diff
                      and 0<=z['width']<=self.W,where+' local mass')
            check(lower['positive']==0 and upper['positive']==upper['total'],where+' flag identity')
            check(0<=r['mixed_T']<=r['overlap_T']<=T and 0<=r['overlap_P']<=min(P,r['overlap_T']),
                  where+' overlap')
            bounds['demand_only'] = (S+lower['demand'],R-upper['demand'])
            bounds['demand_removed'] = (fl-lower['demand'],fu+upper['demand'])
        self.labels = labels = {}
        for name,(L,U) in bounds.items():
            check(type(L) is int and type(U) is int and 0<=L<=P<=U<=T,where+' containment '+name)
            labels[name] = verdict(L,U,T,p)
            check(labels[name] in (self.truth,'abstain'),where+' false sampled certificate '+name)
        if v=='base' and labels['exact']=='abstain':
            w = r['witness']
            check(w['lower']['excess'][s]==X and w['upper']['excess'][s]==Y,
                  where+' absent endpoint witnesses')
        self.settled = {m for m,answer in labels.items() if answer in CLASSES}
        self.new = 'stock' not in self.settled and 'flag' in self.settled
        if self.new:
            check('exact' in self.settled,where+' exact refinement')
            if self.truth=='accept':
                check({'flag_block','exact_block'}<=self.settled,where+' block acceptance')
        point = r['points'][s]
        self.points = {'mid_'+f:point['mid2'][f] for f in FIELDS}
        for f in FIELDS:
            check(self.points['mid_'+f]==sum(bounds[f]),where+' midpoint '+f)
        for name in ('net_young','net_old','exact_low','exact_high'):
            self.points[name] = 2*point[name]
        check(point['exact_low']==X and point['exact_high']==Y and
              S<=point['net_young']<=point['net_old']==R,where+' point estimates')
        check(all(type(x) is int for x in self.points.values()),where+' point integer')

    def evidence(self, write, meta, primary):
        prefix = dict(**meta,**self.meta)
        data = dict(prefix,minutes=self.minutes,unit_h=self.minutes*self.T/60,
                    paired_share=frac(self.P,self.T),distance_pp=frac(self.delta,self.T),
                    distance_bin=self.bin,distance_from_10_pp=frac(self.delta10,self.T),
                    distance_from_10_bin=self.bin10,**{m:v for m,v in self.labels.items() if m!='paired'})
        write('decisions' if primary and self.minutes in (15,30) else
              ('other-grids' if primary else 'menu'),data)
        if not self.T:
            return
        if self.labels['exact']=='abstain':
            X,Y = self.intervals['exact']
            write('endpoints',dict(prefix,exact_L=X,exact_U=Y,
                youngest=verdict(X,X,self.T,self.p),oldest=verdict(Y,Y,self.T,self.p),
                lower_pp=frac(100*X-self.p*self.T,self.T),upper_pp=frac(100*Y-self.p*self.T,self.T),
                width=self.W,width_fraction=self.W/self.T,
                severe_8_12=self.severe if primary else None,
                witness_runs_young=self.r.get('witness',{}).get('lower',{}).get('runs'),
                witness_runs_old=self.r.get('witness',{}).get('upper',{}).get('runs')))
        if primary or self.p==10:
            # Widths and point values depend on the horizon, never on the threshold.
            source = dict(variant=meta['variant'],hours=self.h,key=self.key,operator=self.op,T=self.T,P=self.P)
            widths = dict(source,W=self.W,W_fraction=self.W/self.T)
            for f in FIELDS:
                L,U = self.intervals[f]
                B = self.intervals[f+'_block'][0]
                widths[f+'_extra'] = U-L-self.W
                widths[f+'_extra_fraction'] = (U-L-self.W)/self.T
                widths[f+'_slack'] = L-B
            write('widths',widths)
            a = dict(source)
            for name,v in self.points.items():
                a[name+'_twice'] = v
                a[name+'_abs_error'] = abs(v-2*self.P)/(2*self.T)
            write('estimates',a)
        if primary:
            r = self.r
            write('overlap',dict(prefix,overlap_T=r['overlap_T'],overlap_T_share=r['overlap_T']/self.T,
                high_T=self.high,overlap_P=r['overlap_P'],overlap_P_share=frac(r['overlap_P'],self.P),
                high_P=self.high_P,mixed_T=r['mixed_T'],mixed_T_share=r['mixed_T']/self.T,
                lower_gain=r['local']['lower']['total'],upper_drop=r['local']['upper']['total'],
                new_flag=self.new))


def crossings(rows,write):
    for r in rows:
        T = r['T']
        for f in FIELDS:
            paths = [r['bounds'][f][str(h)] for h in HOURS]
            series = [[r['P'][str(h)] for h in HOURS],*zip(*paths)]
            for x in series:
                check(all(a>=b for a,b in zip(x,x[1:])),r['key']+' crossing monotonicity')
            for p in LEVELS:
                def first(x):
                    return next((h for h,z in zip(HOURS,x) if 100*z<=p*T),'none') if T else 'undefined'
                paired,possible,certain,limit = map(first,series)
                write('crossings',dict(key=r['key'],operator=r['op'],T=T,p=p,field=f,
                    paired=paired,first_feasible=possible,first_guaranteed=certain,
                    block_lower_limit=limit))
