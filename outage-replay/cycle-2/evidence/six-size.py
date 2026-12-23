from six_witness import *
for year in (24,25):
 for r in csv.DictReader((root/f'revision/paired-repair/transfer/run{year}-01/base.csv').open()):
    if r['six']!='?':continue
    guard(40<<20)
    key=r['key'];m=int(r['m']);k=m//15;g=360//m;d=120//m
    with np.load(here/f'ticks-01/{year}/{key}.npz',allow_pickle=False) as h:s,e,w,o,c=h['data'].astype('i8')
    J=(366 if year==24 else 365)*1440//m
    e=(e+k-1)//k;s=(s+k-1)//k
    n=max(J,int(e.max()))
    raw=(s,e,w*c)
    x=profile(raw,n);V=profile(raw,n,g)
    q=np.maximum(0,np.diff(V,prepend=0));S=x-V;R=S-occupied(q,g);U=V-q
    U[:g]=0;U[J+g+1:]=0
    if J<n:U[J+1:]=np.minimum(U[J+1:],-np.diff(S[J:])-q[J+1:])
    pos=np.array([j for j in np.flatnonzero(U) if R[j-g:j].min()>0])
    print(year,m,key,len(pos),np.sum(V>0),max(map(len,np.split(pos,np.flatnonzero(np.diff(pos)>=g)+1))))
