"""Read-only streaming digests for the four public research sources."""
from pathlib import Path
import sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'revision/repair/age'))
from limits import guard,preflight
preflight()
guide=Path(sys.argv[1]).read_text()
for arg in sys.argv[2:]:
    p=Path(arg)
    dig=hashlib.sha256()
    with p.open('rb') as fp:
        while block:=fp.read(8<<20):
            dig.update(block)
            guard(16<<20)
    print(p.name,p.stat().st_size,dig.hexdigest(),flush=True)
    assert dig.hexdigest() in guide
