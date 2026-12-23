"""Review the distributed evidence in place using Python 3.11+ with no dependencies.

This checks the consistency of anonymous outputs, not the accuracy of source records.
It does not rerun the replay or substitute for independent study review.
"""
from pathlib import Path
from collections import Counter
from hashlib import file_digest
import csv, gzip, json

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def digest(path, unpack=False):
    opener = gzip.open if unpack and path.suffix == ".gz" else open
    with opener(path, "rb") as inp:
        return file_digest(inp, "sha256").hexdigest()

def rows(table):
    with (RESULTS/"tables"/(table+".csv")).open(encoding="utf-8") as inp:
        yield from csv.DictReader(inp)

def decision(lo,hi,den,p=10):
    assert 0 <= lo <= hi <= den and den > 0
    return "accept" if 100*hi <= p*den else ("reject" if 100*lo > p*den else "abstain")

def verify():
    if not __debug__:
        raise RuntimeError("Run Python with assertions enabled.")
    inventory=read(RESULTS/"archive.json")
    assert inventory["mode"]=="study"
    hashes={}
    for raw,meta in inventory["files"].items():
        path=RESULTS/raw
        assert RESULTS in path.resolve().parents
        assert digest(path)==meta["sha256"]
        plain=raw.removesuffix(".gz")
        assert plain not in hashes
        hashes[plain]=digest(path,True)
        assert hashes[plain]==meta["original_sha256"]
    source=read(RESULTS/"run"/"environment.json")
    approved=read(ROOT/"study"/"approved-code.json")
    complete=read(RESULTS/"run"/"complete.json")
    inputs=read(RESULTS/"run"/"inputs.json")
    tables=read(RESULTS/"tables"/"checksums.json")
    assert not tables["partial_summaries"] and tables["source_run"]==hashes["run/complete.json"]
    assert source["mode"]=="study" and source["source_sha256"]==inputs["scan"]["sha256"]
    assert inputs["scan"]["metadata_rows"]==inputs["scan"]["scanned"]
    assert inputs["raw_rows"]==inputs["invalid"]["union"]["rows"]+inputs["totals"]["rows"]
    assert all(digest(ROOT/"study"/f)==h for f,h in approved.items())
    for record in (source,tables):
        assert all(approved[k]==v for k,v in record["code"].items())
    for k,m in complete["files"].items():
        assert hashes["run/"+k]==m["sha256"]
    for k,v in tables["files"].items():
        assert hashes["tables/"+k]==v
    print("Evidence and code identities",len(hashes),len(approved))
    print("Input counts",inputs["scan"]["scanned"],inputs["raw_rows"],inputs["totals"]["rows"])
    counts=Counter()
    checked=Counter()
    base=[]
    unit_totals=Counter()
    seen=set()
    with gzip.open(RESULTS/"run"/"records.jsonl.gz","rt",encoding="utf-8") as inp:
        for line in inp:
            r=json.loads(line)
            tag=r["variant"]
            key=(tag,r["key"])
            assert key not in seen
            seen.add(key)
            counts[tag]+=1
            T=r["T"]
            if tag=="base":
                base.append(r)
                for k in ("rows","T","C","E"):unit_totals[k]+=r[k]
                unit_totals["P"]+=r["P"]["8"]
            if not T:continue
            for h,truth in r["P"].items():
                low,high,_=r["bounds"]["exact"][h]
                left,right,_=r["bounds"]["stock"][h]
                assert left<=low<=truth<=high<=right
                for method,settings in r["bounds"].items():
                    l,u,b=settings[h]
                    assert 0<=b<=l and left<=l<=low<=high<=u<=right<=T
                    for p in ((5,10,20) if tag=="base" else (10,)):
                        for z in (l,b):
                            v=decision(z,u,T,p)
                            assert v in ("abstain",decision(truth,truth,T,p))
                            checked["tested"]+=1
                            checked["settled"]+=v!="abstain"
    assert counts==Counter({name:v["keys"] for name,v in complete["aggregates"].items()})
    assert sum(counts.values())==complete["rows"]
    assert all(unit_totals[k]==inputs["totals"][k] for k in unit_totals)
    print("Replays",sum(counts.values()),"including",counts["pooled"],"pooled histories")
    print("Integer field and block comparisons, including repeated tests",dict(checked))
    primary=[r for r in base if r["T"]]
    observed=Counter()
    expected={r["method"]:r for r in rows("sampled-coverage") if r["variant"]=="base" and r["hours"]=="8" and r["p"]=="10"}
    for method in ("stock","flag","exact","age_tight","age_tail","paired"):
        n=Counter()
        for r in primary:
            T=r["T"]
            if method=="paired":l=u=r["P"]["8"]
            elif method=="age_tail":l=u=r["age"]["sums"]["8"]
            elif method=="age_tight":l,u=r["age"]["tight"]
            else:l,u,_=r["bounds"][method]["8"]
            assert l<=r["P"]["8"]<=u
            v=decision(l,u,T)
            n[v]+=1
            n[v+"_T"]+=T
        for k in ("accept","reject","abstain","accept_T","reject_T","abstain_T"):
            assert n[k]==int(expected[method][k])
        print(method,"accept",n["accept"],"reject",n["reject"],"unresolved",n["abstain"])
    for r in primary:
        T=r["T"]
        s,t,_=r["bounds"]["stock"]["8"]
        a,b,_=r["bounds"]["flag"]["8"]
        l,u,_=r["bounds"]["exact"]["8"]
        q=decision(a,b,T)
        if decision(s,t,T)=="abstain" and q!="abstain":
            observed["gain"]+=1
            observed["new_"+q]+=1
            local=r["local"]
            d=decision(s+local["lower"]["demand"],t-local["upper"]["demand"],T)
            observed["demand"]+=d==q
        if decision(l,u,T)=="abstain":
            assert r["witness"]["lower"]["excess"]["8"]==l
            assert r["witness"]["upper"]["excess"]["8"]==u
            observed["unresolved"]+=1
            observed["unresolved_T"]+=T
            if l*100<=8*T and u*100>12*T:
                observed["severe"]+=1
                observed["severe_T"]+=T
    c=next(r for r in rows("sampled-criteria") if r["variant"]=="base")
    for k in ("gain","new_accept","new_reject","demand","unresolved","unresolved_T","severe","severe_T"):
        assert observed[k]==int(c[k]),k
    print("Primary checks",dict(observed))
    print("Complete. Digest checks verify file consistency. Raw-source verification requires replay.")

if __name__=="__main__":
    verify()
