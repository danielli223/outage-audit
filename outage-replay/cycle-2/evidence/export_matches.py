"""Convert matched restrictions to anonymous ticks. A full branch never exports raw IDs."""
from annual import *
def pack(panel,j,s,e,w,c,tags_all):
    # Numbers are arbitrary local equivalence classes. Group ordering by the study key.
    a=(s+899999)//900000;b=(e+899999)//900000
    live=a<b
    for mode,t in zip(['number','occid','strict'],tags_all):
        guard(32<<20)
        if panel=='year':
            v=live&(t>0)
        else:v=live
        area=dest/panel/mode
        area.mkdir(exist_ok=True,parents=True)
        if not v.any():continue
        rows=np.stack([a[v],b[v],w[v],c[v],t[v]],axis=1)
        assert np.all((rows>=0)&(rows<2**31))
        rows=rows[np.lexsort(rows.T[::-1])]
        np.savez_compressed(area/('K%04d.npz'%j),data=rows.T.astype('<i4'))
def main():
    os.umask(0o077)
    src=Path(sys.argv[3]);sources(src)
    dest.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        keys=partition(src,tmp)
        for k in range(64):
            guard(130<<20)
            A,B,reverse=cross(arrays(tmp,k,'e'))
            groups=defaultdict(list)
            for op,g,key,s,e,w,c,name in arrays(tmp,k,'i'):
                groups[g,name].append((op,g,key,s,e,w,c))
            for desc,rows in groups.items():
                j=keys[desc]
                guard(65<<20)
                s,e,w,c=np.asarray([r[3:] for r in rows],dtype='i8').T
                pack('year',j,s,e,w,c,tags(A,B,reverse,rows))
            del A,B,reverse,groups
    print('complete year',guard(),flush=True)
    for i,(a,b,mo,hi) in enumerate([(2,3,7,10),(5,10,2,6)],1):
        A,B,reverse=cross(get(0,a,mo,hi))
        groups=defaultdict(list)
        for op,g,k,s,e,w in get(1,b,mo,hi):groups[g].append((op,g,k,s,e,w,1))
        for j,(g,rows) in enumerate(sorted(groups.items()),1):
            guard(65<<20)
            s,e,w,c=np.asarray([r[3:] for r in rows],dtype='i8').T
            pack('slice'+str(i),j,s,e,w,c,tags(A,B,reverse,rows))
            if (i,j)==(2,3):
                distinct=np.unique([r[2] for r in rows],return_inverse=True)[1]+1
                pack('example',j,s,e,w,c,[distinct])
        del A,B,reverse,groups
        print('complete segment',i,guard(),flush=True)
if __name__=='__main__':main()
