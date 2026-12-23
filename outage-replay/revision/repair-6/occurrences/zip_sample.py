"""Exploratory partial CSV read. Never emit row identifiers."""
import collections,csv,hashlib,json,os,re,resource,signal,struct,sys,time,urllib.request,zlib
assert __debug__ and os.getpriority(os.PRIO_PROCESS,0)>=15
start=time.monotonic()
signal.alarm(45)
resource.setrlimit(resource.RLIMIT_CPU,(8,9))
url='https://dadosabertos.aneel.gov.br/dataset/ced06b4c-45a5-4cae-8a7e-f576ffc3b412/resource/d6024771-f068-414a-8476-656e5fb83aea/download/ocorrencias-emergenciais-rede-distribuicao-2024.zip'
n=524288
with urllib.request.urlopen(urllib.request.Request(url,headers={'Range':f'bytes=0-{n-1}'}),timeout=20) as r:
    assert r.status==206 and r.headers['content-range'].startswith(f'bytes 0-{n-1}/')
    data=r.read(n+1)
    assert len(data)==n
    print('Exploratory',url,r.headers['content-range'],r.headers['etag'],hashlib.sha256(data).hexdigest())
assert data[:4]==b'PK\x03\x04' and data[8:10]==b'\x08\x00'
a,b=struct.unpack('<HH',data[26:30])
body=zlib.decompressobj(-15).decompress(data[30+a+b:],8*2**20)
assert len(body)<8*2**20
rows=csv.reader(body.decode('latin-1').splitlines()[:-1],delimiter=';')
fields=next(rows)
print('Fields',fields)
i=fields.index("DthInicioOcorrenciaAberta")
years=collections.Counter()
for row in rows:
    v=re.findall(r'(?:19|20)[0-9]{2}',row[i])
    years[v[0] if len(v)==1 else 'unparsed']+=1
print('Complete prefix rows by opening year',dict(years))
rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
assert rss<128*2**20
time.sleep(max(0,time.process_time()/.32-(time.monotonic()-start)))
print('CPU wall RSS',time.process_time(),time.monotonic()-start,rss)
