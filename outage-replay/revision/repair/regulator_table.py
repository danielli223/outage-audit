"""Read the public Table 2 interruption counts, distinct from the two occurrence columns."""
from pathlib import Path
import hashlib,urllib.request,subprocess,json,re
u='https://agergs.rs.gov.br/upload/arquivos/202511/25112623-nota-tecnica-9-2025-degip-agergs.pdf'
b=urllib.request.urlopen(u,timeout=30).read()
h=hashlib.sha256(b).hexdigest()
assert h=='4242b5361350cacb3e601aeb382d497b024617b68064f51a42d522a8e06c0faf'
txt=subprocess.check_output(['pdftotext','-layout','-f','17','-l','17','-','-'],input=b).decode()
assert 'Tabela 2' in txt and '12541' in txt
table=[]
for row in txt.splitlines():
    t=row.split()
    if not t or not re.fullmatch(r'\d\d/09/24',t[0]):continue
    assert int(t[0][:2])==len(table)+1
    counts=list(map(int,t[1:11]))
    assert sum(counts)==int(t[11]) and sum(counts[1:])==int(t[12])
    table.append(counts)
assert len(table)==30 and table[22][3]==9 and table[22][6]==177
print(json.dumps(dict(url=u,sha256=h,locator='Table 2, page 17, September 2024. Rows in day order. Columns 0 through 8 then other.',days=table),indent=1))
