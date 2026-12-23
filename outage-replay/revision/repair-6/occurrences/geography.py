"""Exploratory, undated geographic crosswalk proxy. Arguments: private keymap, sampled-decisions CSV."""
from tools_light import *
import csv,io,json,collections
url='https://dadosabertos.aneel.gov.br/dataset/db9c9f60-b3b5-4504-9dfe-2637922d53ce/resource/3f841488-80a8-42f2-a6ca-e0c593b228de/download/indqual-municipio.csv'
data=download(url,0,2182846,2182847)
print('Exploratory municipality crosswalk')
guard(40*2**20)
idx=collections.defaultdict(set)
inverse=collections.defaultdict(set)
dates=collections.Counter()
missing=0
for r in csv.DictReader(io.StringIO(data.decode('latin1')),delimiter=';'):
    dates[r['DatGeracaoConjuntoDados']]+=1
    if not r['IdeConjUnidConsumidoras'].isdigit() or not r['CodMunicipio'].isdigit() or int(r['CodMunicipio'])<=0:
        missing+=1
        continue
    g=int(r['IdeConjUnidConsumidoras']);m=int(r['CodMunicipio'])
    idx[g].add(m);inverse[m].add(g)
print('Generation dates and row counts',dict(dates),'groups',len(idx),'municipalities',len(inverse),'invalid link rows',missing)
base={k[0]:k[2] for k in json.loads(Path(sys.argv[1]).read_text())}
with open(sys.argv[2]) as f:
    b={r['key']:r for r in csv.DictReader(f) if r['variant']=='base' and int(r['T'])>0}
assert len(b)==236 and set(b)<=base.keys() and sum(int(x['T']) for x in b.values())==580078387
def report(label,keys):
    print(label,'histories',len(keys),'operators',len({b[k]['operator'] for k in keys}),'ticks',sum(int(b[k]['T']) for k in keys),'flag gains',sum(b[k]['stock']=='abstain' and b[k]['flag']!='abstain' for k in keys),'demand gains',sum(b[k]['stock']=='abstain' and b[k]['flag']!='abstain' and b[k]['demand_only']=='reject' for k in keys))
print('Distinct panel codes',len({base[k] for k in b}))
report('No link',[k for k in b if not idx[base[k]]])
report('Single municipality',[k for k in b if len(idx[base[k]])==1])
report('Multiple municipalities',[k for k in b if len(idx[base[k]])>1])
report('One-to-one nationally in crosswalk',[k for k in b if len(idx[base[k]])==1 and len(inverse[next(iter(idx[base[k]]))])==1])
local=collections.defaultdict(set)
for k in b:
    for m in idx[base[k]]:local[m].add(k)
print('Panel-linked municipality codes',len(local),'linked to multiple panel histories',sum(len(v)>1 for v in local.values()))
print(guard())
