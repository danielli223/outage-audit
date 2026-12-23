"""Export local sampled order classes, never the original identifiers."""
from paired_checks import *
def write(p,s,e,w,o,c):
    tick=lambda t:(t+899999)//900000
    _,index=np.unique(o,return_inverse=True)
    ids=index+1;ids[o==0]=0
    arr=np.column_stack([tick(s),tick(e),w,ids,c])
    assert arr.max()<2**31 and arr.min()>=0 and not p.exists()
    # Suppress original record order; same multiset of counts and empty intervals.
    arr=arr[np.lexsort((arr[:,4],arr[:,3],arr[:,2],arr[:,1],arr[:,0]))]
    np.savez_compressed(p,data=arr.astype('<i4').T)
def main():
    dest.mkdir(exist_ok=False,mode=0o700)
    for i in (24,25):(dest/str(i)).mkdir()
    p=D/'transfer-r9-2024-01'
    opnames=set()
    for key,agent,g,name in read(D/'study/private-01/keymap.json'):
        guard(70<<20)
        opnames.add(name)
        with np.load(p/(key+'.npz')) as r:write(dest/'24'/(key+'.npz'),r['s'],r['e'],r['w'],r['order'],np.ones_like(r['w']))
    rows=annual25()
    ids=[]
    for j,((code,name),pieces) in enumerate(sorted(rows.items()),1):
        guard(70<<20)
        key='K%04d'%j;s,e,w,c=np.concatenate([m for m,a in pieces]).T
        order=pa.concat_arrays([a for m,a in pieces])
        i=order.dictionary_encode().indices.to_numpy().astype('i8')+1
        i[pc.equal(order,'').to_numpy(zero_copy_only=False)]=0
        write(dest/'25'/(key+'.npz'),s,e,w,i,c)
        ids.append((key,int(name in opnames)))
    with (dest/'overlap.csv').open('x') as f:
        writer=csv.writer(f,lineterminator='\n');writer.writerow(['key','recurrent']);writer.writerows(ids)
    print('ticks panel sizes',len(list((dest/'24').glob('*.npz'))),len(rows),guard())
if __name__=='__main__':main()
