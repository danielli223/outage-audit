"""Check both exact identifier routes, with or without reverse ambiguity, on original segments."""
from annual import *
def checkmass(rows,index,orders):
    s,e,z,code=rows.T
    a=(s+899999)//900000;b=(e+899999)//900000
    keep=(a<b)
    zero=a.min()
    a=a-zero;b=b-zero
    n=int(b.max())
    selected=[]
    for val in np.unique(code):
        if not val:continue
        mask=(code==val)&keep
        if int(z[mask].sum())==66 and np.all(b[mask]-a[mask]==137):selected.append((val,mask))
    for val,mask in selected:
        print('example',index,'weights',z[mask].tolist(),flush=True)
        for method,view in [('original',np.ones_like(keep)),('one-order-time-weight',np.zeros_like(keep))]:
            if method!='original':
                key=np.column_stack([s,e,z,orders])
                view[np.unique(key,axis=0,return_index=True)[1]]=True
                initial=np.unique(rows,axis=0)
                final=np.unique(key,axis=0)
                print('Matching-class distinct vs actual distinct',len(initial),len(final))
                assert len(initial)==len(final)
            view&=keep
            x,r=report(a[view],b[view],z[view],n)
            L,U=bound(x,r);t=int(x.sum())
            av=int(z[mask&view].sum())
            print(method,'T',t,'L/U',L,U,'matching weight',av)
            for amount in sorted(set([1,33,av])):
                if amount>av:continue
                start=int(a[mask][0]);stop=int(b[mask][0]);xx=x.copy();rr=r.copy()
                xx[start:stop]-=amount;rr[start+1:stop]-=amount
                l,u=bound(xx,rr);fixed=amount*(stop-start-32)
                print('fixed',amount,'L/U',l+fixed,u+fixed,'result',decide(l+fixed,u+fixed,t))
def main():
    dest.mkdir(exist_ok=False)
    for i,(a,b,mo,hi) in enumerate([(2,3,7,10),(5,10,2,6)],1):
        A,B,reverse=cross(get(0,a,mo,hi))
        groups=defaultdict(list)
        for op,g,k,s,e,w in get(1,b,mo,hi):groups[g].append((op,g,k,s,e,w,1))
        out=[]
        for j,(g,rows) in enumerate(sorted(groups.items()),1):
            if j%10==0:guard(65<<20)
            s,e,w,c=np.asarray([r[3:] for r in rows],dtype='i8').T
            for mode,tag in zip(['number','occid','strict'],tags(A,B,reverse,rows)):
                test_order(i,j,s,e,w,tag,mode,out)
                if (i,j,mode)==(2,3,'number'):checkmass(np.column_stack([s,e,w,tag]),j,np.unique([r[2] for r in rows],return_inverse=True)[1])
        prev=list(csv.DictReader((here/f'restricted-01/cohort-{i}.csv').open()))
        for r in out:
            if r['view']!='number':continue
            old=prev[r['group']-1]
            for f in ('orders','T','P','L','U','all_L','all_U','unit_L','unit_U'):
                assert old[f]==str(r[f])
        save(out,f'cohort-{i}.csv')
        for mode in ['number','occid','strict']:
            subset=[r for r in out if r['view']==mode]
            print(i,mode,'eligible, visible matches, open, newly classified unit/all',len(subset),sum(r['orders'] for r in subset),sum(r['base']=='?' for r in subset),Counter((r['unit'],r['all']) for r in subset if r['base']=='?'),guard(),flush=True)
        del A,B,reverse,groups
if __name__=='__main__':main()
