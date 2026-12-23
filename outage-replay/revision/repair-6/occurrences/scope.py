"""Upper bound on temporal reach given emergency metadata and original anonymous totals."""
import json,sys
from pathlib import Path
log=[json.loads(s) for s in Path('metadata-01.jsonl').read_text().splitlines()]
r,=[z for z in log if z.get('url','').endswith('-2024.parquet')]
a=r['fields']['DthInicioOcorrenciaAberta']
assert a['non_null']==r['rows'] and a['null']==0 and a['minimum'].startswith('2025-01-01')
d=json.loads(Path(sys.argv[1]).read_text())
t,c=d['totals'],d['clock']
assert d['year']==2024 and c['max_start_ms']<366*86400000 and c['later_end']==0
print('Exploratory time compatibility, no row join')
print('Equal start possible rows',0,'of',t['rows'])
print('Positive overlap upper limit rows',c['tail_rows'],'percent',100*c['tail_rows']/t['rows'])
print('Positive overlap upper limit continuous unit-ms',c['tail_unit_ms'],'of',t['C'],'percent',100*c['tail_unit_ms']/t['C'])
print('Original 2024 multi-end orders',d['orders']['vary_end']['clusters'],'of',d['orders']['known'],'exposure',d['orders']['vary_end']['T'],'of',t['T'])
