"""Recover anonymous public input arrays. Only Python and NumPy are needed."""
import struct
from pathlib import Path
from zipfile import ZipFile
import numpy as np

def read(data):
    n,k=struct.unpack_from('<II',data)
    assert k in (2,7) and 0<n<65536
    offset=8
    series=[]
    for j in range(k):
        z,=struct.unpack_from('<I',data,offset)
        offset+=4
        assert z<=n
        words=[]
        for size,dtype in [(2,'<u2'),(4,'<i4')]:
            b=np.frombuffer(data,dtype='u1',offset=offset,count=size*z)
            words.append(b.reshape(size,z).T.copy().view(dtype).ravel().astype(np.int64))
            offset+=size*z
        t=words[0].cumsum()
        assert np.all(t<n) and np.all(t[1:]>t[:-1])
        v=np.zeros(n,np.int64)
        v[t]=words[1]
        series.append(v if j<2 else v.cumsum())
    assert len(data)==offset
    starts,ends=series[:2]
    x=(starts-ends).cumsum()
    r=x-starts
    assert np.all((r>=0)&(starts>=0)&(ends>=0)) and r[0]==0
    assert np.all(x[:-1]-r[1:]==ends[1:])
    return x,r,dict(zip([1,3,6,12,24],series[2:]))

def histories(path,only=None):
    for file in sorted(Path(path).glob('series-*.zip')):
        with ZipFile(file) as archive:
            for name in archive.namelist():
                if only and name not in only:
                    continue
                key,minutes=name.split('_')
                yield key,int(minutes),read(archive.read(name))
